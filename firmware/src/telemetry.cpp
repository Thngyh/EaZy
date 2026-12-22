#include "eazy/telemetry.hpp"

#include <array>
#include <cstdio>
#include <limits>

namespace eazy::fw {
namespace {
bool plausible(const Measurements& m) {
  return m.voltage_dv >= 800 && m.voltage_dv <= 2600 && m.current_ma <= 100000 &&
         m.power_dw <= 230000 && m.frequency_dhz >= 450 && m.frequency_dhz <= 650 &&
         m.power_factor_centi <= 100;
}
bool valid_date(const DateParts& d) {
  if (d.year < 1970 || d.year > 9998 || d.month < 1 || d.month > 12 ||
      d.hour > 23 || d.minute > 59 || d.second > 59 || d.day < 1) return false;
  constexpr std::array<unsigned, 12> days{31,28,31,30,31,30,31,31,30,31,30,31};
  unsigned last = days[d.month - 1];
  if (d.month == 2 && d.year % 4 == 0 && (d.year % 100 != 0 || d.year % 400 == 0)) ++last;
  return d.day <= last;
}
std::vector<std::string_view> split(std::string_view text, char delimiter) {
  std::vector<std::string_view> values;
  std::size_t start = 0;
  for (std::size_t at = 0; at <= text.size(); ++at) {
    if (at == text.size() || text[at] == delimiter) {
      values.push_back(text.substr(start, at - start));
      start = at + 1;
    }
  }
  return values;
}
std::string checksum(std::string_view text) {
  char value[9];
  std::snprintf(value, sizeof(value), "%08x", static_cast<unsigned>(crc32(text)));
  return value;
}
}  // namespace

bool hex_id(std::string_view text, bool receipt) {
  if (receipt ? text.size() != 64 : (text.size() != 32 && text.size() != 64)) return false;
  for (const char c : text) if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return false;
  return true;
}
bool Association::valid() const {
  return hex_id(device_id) && hex_id(binding_id) && energy_epoch == binding_id;
}
bool Association::operator==(const Association& o) const {
  return device_id == o.device_id && binding_id == o.binding_id && energy_epoch == o.energy_epoch;
}
bool Event::valid() const {
  return !sensor_name(sensor).empty() &&
         (clock == ClockStatus::RtcOk || clock == ClockStatus::RtcUntrusted) &&
         sequence <= kMaxSequence && (sensor == SensorStatus::Valid) == measurements.has_value() &&
         (clock == ClockStatus::RtcOk ? valid_myt_timestamp(measured_at) : measured_at.empty()) &&
         (!measurements || plausible(*measurements));
}
std::string fixed(std::uint64_t number, unsigned places) {
  if (places > 9) return {};
  std::string text = std::to_string(number);
  if (places == 0) return text;
  if (text.size() <= places) text.insert(0, places + 1 - text.size(), '0');
  text.insert(text.size() - places, 1, '.');
  return text;
}
std::string myt_timestamp(const DateParts& d, bool trusted) {
  if (!trusted || !valid_date(d)) return {};
  char text[26];
  std::snprintf(text, sizeof(text), "%04u-%02u-%02uT%02u:%02u:%02u+08:00",
                d.year, d.month, d.day, d.hour, d.minute, d.second);
  return text;
}
bool parse_unsigned(std::string_view text, std::uint64_t maximum, std::uint64_t& output) {
  if (text.empty() || text.size() > 20 || (text.size() > 1 && text.front() == '0')) return false;
  std::uint64_t value = 0;
  for (char c : text) {
    if (c < '0' || c > '9') return false;
    const auto digit = static_cast<std::uint64_t>(c - '0');
    if (digit > maximum || value > (maximum - digit) / 10) return false;
    value = value * 10 + digit;
  }
  output = value;
  return true;
}
bool valid_myt_timestamp(std::string_view text) {
  if (text.size() != 25 || text.substr(19) != "+08:00" || text[4] != '-' || text[7] != '-' ||
      text[10] != 'T' || text[13] != ':' || text[16] != ':') return false;
  const std::array<std::pair<unsigned, unsigned>, 6> offsets{{{0,4},{5,2},{8,2},{11,2},{14,2},{17,2}}};
  std::array<unsigned,6> values{};
  for (std::size_t i = 0; i < offsets.size(); ++i) {
    unsigned number = 0;
    for (unsigned j = 0; j < offsets[i].second; ++j) {
      char c = text[offsets[i].first + j];
      if (c < '0' || c > '9') return false;
      number = number * 10 + static_cast<unsigned>(c - '0');
    }
    values[i] = number;
  }
  return valid_date({values[0],values[1],values[2],values[3],values[4],values[5]});
}
std::string sensor_name(SensorStatus s) {
  switch (s) {
    case SensorStatus::Valid: return "VALID";
    case SensorStatus::Warmup: return "WARMUP";
    case SensorStatus::Invalid: return "INVALID";
    case SensorStatus::NoData: return "NO_DATA";
  }
  return {};
}
std::string clock_name(ClockStatus s) {
  if (s == ClockStatus::RtcOk) return "RTC_OK";
  if (s == ClockStatus::RtcUntrusted) return "RTC_UNTRUSTED";
  return {};
}
std::string wire_event(const Event& e) {
  if (!e.valid() || sensor_name(e.sensor).empty()) return {};
  std::string json = "{\"sequence\":" + std::to_string(e.sequence) +
      ",\"measured_at\":" + (e.clock == ClockStatus::RtcOk ? "\"" + e.measured_at + "\"" : "null") +
      ",\"clock_status\":\"" + clock_name(e.clock) + "\",\"uptime_ms\":" + std::to_string(e.uptime_ms) +
      ",\"sensor_status\":\"" + sensor_name(e.sensor) + "\",\"measurements\":";
  if (!e.measurements) return json + "null}";
  const auto& m = *e.measurements;
  return json + "{\"voltage_v\":\"" + fixed(m.voltage_dv,1) + "\",\"current_a\":\"" +
      fixed(m.current_ma,3) + "\",\"power_w\":\"" + fixed(m.power_dw,1) +
      "\",\"cumulative_kwh\":\"" + fixed(m.energy_wh,3) + "\",\"frequency_hz\":\"" +
      fixed(m.frequency_dhz,1) + "\",\"power_factor\":\"" + fixed(m.power_factor_centi,2) + "\"}}";
}
std::string wire_batch(const Association& a, const std::vector<Event>& events) {
  if (!a.valid() || events.empty() || events.size() > kMaxEvents) return {};
  std::string json = "{\"schema_version\":1,\"binding_id\":\"" + a.binding_id +
      "\",\"energy_epoch\":\"" + a.energy_epoch + "\",\"events\":[";
  for (std::size_t i = 0; i < events.size(); ++i) {
    if (i && events[i].sequence <= events[i - 1].sequence) return {};
    const auto row = wire_event(events[i]);
    if (row.empty()) return {};
    if (i) json += ',';
    json += row;
    if (json.size() + 2 > kMaxBodyBytes) return {};
  }
  return json + "]}";
}
std::uint32_t crc32(std::string_view bytes) {
  std::uint32_t crc = 0xffffffffU;
  for (unsigned char byte : bytes) {
    crc ^= byte;
    for (unsigned i = 0; i < 8; ++i) crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320U : 0U);
  }
  return crc ^ 0xffffffffU;
}
std::uint16_t modbus_crc(const std::vector<std::uint8_t>& bytes) {
  std::uint16_t crc = 0xffffU;
  for (const auto byte : bytes) {
    crc ^= byte;
    for (unsigned i = 0; i < 8; ++i) crc = static_cast<std::uint16_t>((crc >> 1) ^ ((crc & 1) ? 0xa001U : 0U));
  }
  return crc;
}
std::vector<std::uint8_t> pzem_read_request(std::uint8_t address) {
  if (address == 0 || address > 0xf8) return {};
  std::vector<std::uint8_t> result{address,0x04,0x00,0x00,0x00,0x0a};
  const auto crc = modbus_crc(result);
  result.push_back(crc & 0xff); result.push_back(crc >> 8);
  return result;
}
PzemResult decode_pzem(const std::vector<std::uint8_t>& r, std::uint8_t address) {
  if (r.empty()) return {};
  if (r.size() != 25 || r[0] != address || r[1] != 4 || r[2] != 20) return {SensorStatus::Invalid,{},false};
  const std::vector<std::uint8_t> body(r.begin(), r.end() - 2);
  const auto crc = modbus_crc(body);
  if (r[23] != (crc & 0xff) || r[24] != (crc >> 8)) return {SensorStatus::Invalid,{},false};
  const auto word = [&r](unsigned n) -> std::uint16_t { return static_cast<std::uint16_t>((r[3 + n * 2] << 8) | r[4 + n * 2]); };
  const auto wide = [&word](unsigned low) -> std::uint32_t { return static_cast<std::uint32_t>(word(low)) | (static_cast<std::uint32_t>(word(low + 1)) << 16); };
  Measurements m{word(0),wide(1),wide(3),wide(5),word(7),word(8)};
  return plausible(m) ? PzemResult{SensorStatus::Valid,m,word(9) != 0} : PzemResult{SensorStatus::Invalid,{},word(9) != 0};
}
PzemResult SensorAcquisition::classify(const std::vector<std::uint8_t>& response, std::uint8_t address) {
  auto result = decode_pzem(response,address);
  if (result.status == SensorStatus::Valid && warmup_remaining_) {
    --warmup_remaining_;
    return {SensorStatus::Warmup,{},result.alarm};
  }
  return result;
}
std::optional<DateParts> ds3231_date(const std::array<std::uint8_t,7>& b, std::uint8_t status) {
  if ((status&0x80) || (b[0]&0x80) || (b[1]&0x80) || (b[2]&0xc0) ||
      (b[3]<1 || b[3]>7) || (b[4]&0xc0) || (b[5]&0x60)) return {};
  const auto bcd = [](std::uint8_t byte) -> unsigned { return 10*(byte>>4)+(byte&15); };
  for (unsigned i : {0U,1U,2U,4U,6U}) if ((b[i]&15)>9 || (b[i]>>4)>9) return {};
  if ((b[5]&15)>9 || ((b[5]&0x1f)>>4)>1) return {};
  DateParts d{2000+bcd(b[6])+((b[5]&0x80)?100U:0U),bcd(b[5]&0x1f),bcd(b[4]),bcd(b[2]),bcd(b[1]),bcd(b[0])};
  return valid_date(d) ? std::optional<DateParts>(d) : std::nullopt;
}
bool private_ipv4(std::string_view text) {
  const auto parts=split(text,'.'); if (parts.size()!=4) return false;
  std::array<std::uint64_t,4> bytes{};
  for(unsigned i=0;i<4;++i) if(!parse_unsigned(parts[i],255,bytes[i])) return false;
  return bytes[0]==10 || (bytes[0]==172 && bytes[1]>=16 && bytes[1]<=31) || (bytes[0]==192 && bytes[1]==168);
}
bool valid_device_credential(std::string_view token, const Association& a) {
  const auto prefix="eazy_dt1."+a.device_id+".";
  if (!a.valid() || token.size()!=prefix.size()+43 || token.substr(0,prefix.size())!=prefix) return false;
  for (const char c : token.substr(prefix.size())) if (!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='-')) return false;
  return true;
}
std::string encode_record(const Event& e) {
  if (!e.valid() || sensor_name(e.sensor).empty()) return {};
  std::string row = "v1|" + std::to_string(e.sequence) + "|" + sensor_name(e.sensor) + "|" +
      clock_name(e.clock) + "|" + std::to_string(e.uptime_ms) + "|" + e.measured_at;
  if (e.measurements) {
    const auto& m = *e.measurements;
    row += "|" + std::to_string(m.voltage_dv) + "|" + std::to_string(m.current_ma) + "|" +
        std::to_string(m.power_dw) + "|" + std::to_string(m.energy_wh) + "|" +
        std::to_string(m.frequency_dhz) + "|" + std::to_string(m.power_factor_centi);
  } else row += "||||||";
  return row + "|" + checksum(row) + "\n";
}
bool decode_record(std::string_view row, Event& output) {
  if (row.size() > 512 || row.empty() || row.back() != '\n') return false;
  row.remove_suffix(1);
  const auto fields = split(row,'|');
  if (fields.size() != 13 || fields[0] != "v1") return false;
  const auto checksum_at = row.rfind('|');
  if (fields[12] != checksum(row.substr(0,checksum_at))) return false;
  Event e;
  std::uint64_t value;
  if (!parse_unsigned(fields[1],kMaxSequence,value)) return false;
  e.sequence = value;
  if (fields[2] == "VALID") e.sensor = SensorStatus::Valid;
  else if (fields[2] == "WARMUP") e.sensor = SensorStatus::Warmup;
  else if (fields[2] == "INVALID") e.sensor = SensorStatus::Invalid;
  else if (fields[2] == "NO_DATA") e.sensor = SensorStatus::NoData;
  else return false;
  if (fields[3] == "RTC_OK") e.clock = ClockStatus::RtcOk;
  else if (fields[3] == "RTC_UNTRUSTED") e.clock = ClockStatus::RtcUntrusted;
  else return false;
  if (!parse_unsigned(fields[4],std::numeric_limits<std::uint32_t>::max(),value)) return false;
  e.uptime_ms = static_cast<std::uint32_t>(value); e.measured_at = std::string(fields[5]);
  if (e.sensor == SensorStatus::Valid) {
    std::array<std::uint64_t,6> m{};
    for (unsigned i = 0; i < 6; ++i) {
      if (!parse_unsigned(fields[6 + i], i == 0 || i >= 4 ? 65535U : 0xffffffffU, m[i])) return false;
    }
    e.measurements = Measurements{static_cast<std::uint16_t>(m[0]),static_cast<std::uint32_t>(m[1]),
      static_cast<std::uint32_t>(m[2]),static_cast<std::uint32_t>(m[3]),static_cast<std::uint16_t>(m[4]),static_cast<std::uint16_t>(m[5])};
  } else for (unsigned i = 6; i < 12; ++i) if (!fields[i].empty()) return false;
  if (!e.valid()) return false;
  output = e; return true;
}
}  // namespace eazy::fw
