#pragma once

#include <cstdint>
#include <array>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace eazy::fw {
constexpr std::uint64_t kMaxSequence = 9007199254740991ULL;
constexpr std::size_t kMaxEvents = 60;
constexpr std::size_t kMaxBodyBytes = 64 * 1024;

enum class SensorStatus { Valid, Warmup, Invalid, NoData };
enum class ClockStatus { RtcOk, RtcUntrusted };

// Native PZEM register units. No binary floating conversion of its energy counter.
struct Measurements {
  std::uint16_t voltage_dv = 0;
  std::uint32_t current_ma = 0;
  std::uint32_t power_dw = 0;
  std::uint32_t energy_wh = 0;
  std::uint16_t frequency_dhz = 0;
  std::uint16_t power_factor_centi = 0;
};

struct Association {
  std::string device_id;
  std::string binding_id;
  std::string energy_epoch;
  bool valid() const;
  bool operator==(const Association& other) const;
};

struct Event {
  std::uint64_t sequence = 0;
  std::uint32_t uptime_ms = 0;
  SensorStatus sensor = SensorStatus::NoData;
  ClockStatus clock = ClockStatus::RtcUntrusted;
  std::string measured_at;
  std::optional<Measurements> measurements;
  bool valid() const;
};

struct DateParts {
  unsigned year = 0, month = 0, day = 0, hour = 0, minute = 0, second = 0;
};

std::string fixed(std::uint64_t number, unsigned places);
std::string myt_timestamp(const DateParts& date, bool clock_trusted);
bool valid_myt_timestamp(std::string_view timestamp);
std::string sensor_name(SensorStatus status);
std::string clock_name(ClockStatus status);
std::string wire_event(const Event& event);
std::string wire_batch(const Association& association, const std::vector<Event>& events);

std::uint32_t crc32(std::string_view bytes);
std::uint16_t modbus_crc(const std::vector<std::uint8_t>& bytes);
std::vector<std::uint8_t> pzem_read_request(std::uint8_t address);
struct PzemResult {
  SensorStatus status = SensorStatus::NoData;
  std::optional<Measurements> measurements;
  bool alarm = false;
};
PzemResult decode_pzem(const std::vector<std::uint8_t>& response, std::uint8_t address);
class SensorAcquisition {
 public:
  PzemResult classify(const std::vector<std::uint8_t>& response, std::uint8_t address);
 private:
  unsigned warmup_remaining_ = 2;
};
// DS3231 raw registers and oscillator status. Read-only, no clock correction.
std::optional<DateParts> ds3231_date(const std::array<std::uint8_t,7>& bytes, std::uint8_t status);
bool private_ipv4(std::string_view text);
bool valid_device_credential(std::string_view token, const Association& association);

// Checksummed, bounded local journal record; not an authentication mechanism.
std::string encode_record(const Event& event);
bool decode_record(std::string_view record, Event& event);
bool parse_unsigned(std::string_view text, std::uint64_t maximum, std::uint64_t& output);
bool hex_id(std::string_view value, bool receipt = false);
}  // namespace eazy::fw
