#pragma once
#ifdef ARDUINO
#include "eazy/queue.hpp"
#include <Arduino.h>
#include <SD.h>
#include <Wire.h>
namespace eazy::fw {
class SdStore : public Store {
 public:
  bool begin(int cs, int sck, int miso, int mosi);
  bool available() const override { return available_; }
  bool exists(const char* path) const override;
  bool read(const char* path, std::string& value, std::size_t limit) override;
  bool atomic(const char* path, const std::string& value) override;
  bool append(const char* path, const std::string& value) override;
  bool walk(const char* path, const std::function<bool(std::string_view)>& visit) override;
  bool compact(const char* path, std::uint64_t acknowledged) override;
 private:
  bool available_ = false;
  bool replace(const char* path);
};
struct RtcReading { DateParts date; bool trusted = false; };
class Rtc { public: RtcReading read(); }; // Read-only DS3231, preserve oscillator-stop evidence.
class Meter {
 public:
  void begin(int rx, int tx, std::uint8_t address);
  PzemResult sample(); // Modbus function04 only; no reset/write command.
 private:
  std::uint8_t address_ = 0xf8;
  SensorAcquisition acquisition_;
};
class Display {
 public:
  bool begin(std::uint8_t address);
  void show(const Event& event, bool network, bool storage, bool halted);
 private:
  std::uint8_t address_ = 0x3c;
  bool ready_ = false;
  void command(std::uint8_t value);
  void row(unsigned page, const std::string& text);
};
std::string device_sha256(std::string_view value);
struct UploadResult { unsigned status = 0, retry_after_seconds = 0; bool ack_valid = false; BatchReceipt receipt; };
class HttpsTransport {
 public:
  bool configure(const char* ip, unsigned port, const char* ca, const char* credential, const Association& association);
  UploadResult send(const std::vector<Event>& events);
 private:
  std::string ip_, ca_, credential_;
  unsigned port_ = 0;
  Association association_;
};
}
#endif
