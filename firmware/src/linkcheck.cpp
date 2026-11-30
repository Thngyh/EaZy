// Compile/link validation only. This function is retained by the linkcheck
// profile and NEVER called by setup/loop, a test or an external command channel.
// It roots adapter symbols that the inactive default image may dead-strip.
#if defined(ARDUINO) && defined(EAZY_ADAPTER_LINKCHECK)
#include "eazy/arduino_adapters.hpp"
extern "C" void eazy_firmware_linkcheck(bool requested) {
  if (!requested) return;
  using namespace eazy::fw;
  SdStore store;
  store.begin(13,18,19,23);
  Queue queue(store,device_sha256);
  Association association;
  queue.open(association);
  queue.capture(Event{});
  const auto events = queue.batch();
  queue.acknowledge(BatchReceipt{});
  queue.compact();
  Meter meter; meter.begin(16,17,0xf8); const auto reading = meter.sample();
  Rtc rtc; const auto clock = rtc.read();
  Display display; display.begin(0x3c);
  display.show(Event{0,0,reading.status,clock.trusted?ClockStatus::RtcOk:ClockStatus::RtcUntrusted,
    myt_timestamp(clock.date,clock.trusted),reading.measurements},false,store.available(),true);
  HttpsTransport transport;
  transport.configure("",18443,"","",association);
  transport.send(events);
}
#endif
