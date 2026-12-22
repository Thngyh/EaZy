#include <Arduino.h>
#include <WiFi.h>
#include <sys/time.h>
#include "../config/hardware_assumptions.hpp"
#if __has_include("../config/private_config.hpp")
#include "../config/private_config.hpp"
#else
#include "../config/config.example.hpp"
#endif
#include "eazy/arduino_adapters.hpp"

using namespace eazy::fw;
namespace cfg = eazy::fw::configuration;
namespace pins = eazy::fw::assumptions;
namespace {
SdStore storage;
Queue queue(storage,device_sha256);
Rtc rtc;
Meter meter;
Display display;
HttpsTransport https;
RetrySchedule retry;
bool running = false, transport_ready = false;
std::uint32_t last_tick = 0, last_capture = 0, last_wifi = 0;
std::uint64_t monotonic_ms = 0;
bool set_rtc_time(const RtcReading& reading) {
  if (!reading.trusted) return false;
  tm utc{}; utc.tm_year = reading.date.year-1900; utc.tm_mon = reading.date.month-1;
  utc.tm_mday = reading.date.day; utc.tm_hour = reading.date.hour; utc.tm_min = reading.date.minute; utc.tm_sec = reading.date.second;
  // RTC stores explicitly configured MYT. Process TZ stays UTC.
  const auto seconds = mktime(&utc)-8*3600;
  if (seconds < 1577836800) return false;
  timeval value{seconds,0}; return settimeofday(&value,nullptr) == 0;
}
}
void setup() {
  Serial.begin(115200);
  Serial.println("EaZy UNVERIFIED PILOT: no physical actuator or Firebase configuration");
  // User authorized software assumptions, NOT hardware enablement. This false
  // constant prevents sensor, SD, I2C and Wi-Fi initialization in this candidate.
  if (!pins::kHardwareConfirmed || pins::kPhysicalActuationAllowed) {
    Serial.println("HARDWARE VALIDATION PENDING: hardware/network adapters inactive"); return;
  }
  if (cfg::kCaptureSeconds < 1 || cfg::kCaptureSeconds > 60 || !cfg::kSsid[0]) {
    Serial.println("Configuration incomplete; inactive"); return;
  }
  const Association association{cfg::kDeviceId,cfg::kBindingId,cfg::kEnergyEpoch};
  if (!association.valid() || !storage.begin(pins::kSdCs,pins::kSdSck,pins::kSdMiso,pins::kSdMosi) ||
      !queue.open(association,cfg::kInitializeEmptyCard)) {
    Serial.println("Storage or association failure; preserve card for recovery"); return;
  }
  Wire.begin(pins::kI2cSda,pins::kI2cScl); Wire.setTimeOut(100);
  display.begin(pins::kOledAddress); meter.begin(pins::kPzemRx,pins::kPzemTx,pins::kPzemAddress);
  setenv("TZ","UTC0",1); tzset(); set_rtc_time(rtc.read());
  transport_ready = https.configure(cfg::kServerIp,cfg::kServerPort,cfg::kTrustedCaPem,cfg::kDeviceCredential,association);
  if (!transport_ready) Serial.println("HTTPS configuration invalid; no upload fallback");
  WiFi.persistent(false); WiFi.mode(WIFI_STA); WiFi.begin(cfg::kSsid,cfg::kWifiPassword);
  last_tick = last_capture = last_wifi = millis(); running = true;
}
void loop() {
  if (!running) { delay(1000); return; }
  const auto now = millis(); monotonic_ms += static_cast<std::uint32_t>(now-last_tick); last_tick = now;
  if (WiFi.status() != WL_CONNECTED && static_cast<std::uint32_t>(now-last_wifi) >= 30000) {
    WiFi.reconnect(); last_wifi = now;
  }
  if (static_cast<std::uint32_t>(now-last_capture) >= cfg::kCaptureSeconds*1000) {
    last_capture = now;
    const auto clock = rtc.read(); const auto reading = meter.sample();
    if (reading.alarm) Serial.println("Meter alarm flag: manual review, no actuation");
    Event e{0,now,reading.status,clock.trusted?ClockStatus::RtcOk:ClockStatus::RtcUntrusted,
      myt_timestamp(clock.date,clock.trusted),reading.measurements};
    if (clock.trusted) set_rtc_time(clock);
    if (!queue.halted() && !queue.capture(e)) Serial.println("Capture storage/validation fault; no silent overwrite");
    display.show(e,WiFi.status() == WL_CONNECTED,storage.available(),queue.halted() || !queue.ready());
  }
  if (transport_ready && WiFi.status() == WL_CONNECTED && retry.due(monotonic_ms)) {
    const auto events = queue.batch();
    if (!events.empty()) {
      const auto response = https.send(events);
      const auto finished = millis();
      monotonic_ms += static_cast<std::uint32_t>(finished-last_tick); last_tick = finished;
      const bool accepted = response.status == 200 && response.ack_valid && queue.acknowledge(response.receipt);
      retry.result(monotonic_ms,accepted?200:(response.status==200?503:response.status),response.retry_after_seconds);
      if (accepted && !queue.projection_pending() && !queue.compact()) Serial.println("Compaction unavailable; preserve journal");
      if (!accepted) Serial.println("Upload not acknowledged; original batch retained");
    } else retry.result(monotonic_ms,200);
  }
  delay(10);
}
