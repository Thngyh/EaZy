#ifdef ARDUINO
#include "eazy/arduino_adapters.hpp"
namespace eazy::fw {
namespace {
bool registers(std::uint8_t start, std::uint8_t* output, unsigned size) {
  Wire.beginTransmission(0x68); Wire.write(start);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(static_cast<std::uint8_t>(0x68),static_cast<std::size_t>(size)) != size) return false;
  for (unsigned i = 0; i < size; ++i) output[i] = Wire.read();
  return true;
}
}
RtcReading Rtc::read() {
  std::array<std::uint8_t,7> bytes{}; std::uint8_t status = 0;
  if (!registers(0,bytes.data(),7) || !registers(0x0f,&status,1)) return {};
  const auto date=ds3231_date(bytes,status);
  return date ? RtcReading{*date,true} : RtcReading{};
}
void Meter::begin(int rx, int tx, std::uint8_t address) { address_ = address; Serial2.begin(9600,SERIAL_8N1,rx,tx); }
PzemResult Meter::sample() {
  while (Serial2.available()) Serial2.read();
  const auto request = pzem_read_request(address_); Serial2.write(request.data(),request.size()); Serial2.flush();
  std::vector<std::uint8_t> response; const auto started = millis();
  while (static_cast<std::uint32_t>(millis()-started) < 250 && response.size() < 26) {
    while (Serial2.available() && response.size() < 26) response.push_back(Serial2.read());
    if (response.size() == 25) break;
    delay(1);
  }
  return acquisition_.classify(response,address_);
}
// Original tiny3x5 diagnostic glyphs, deliberately simple.
void Display::command(std::uint8_t value) { Wire.beginTransmission(address_); Wire.write(static_cast<std::uint8_t>(0)); Wire.write(value); if (Wire.endTransmission() != 0) ready_ = false; }
bool Display::begin(std::uint8_t address) {
  address_ = address; ready_ = true;
  // UNVERIFIED SSD1306 128x64 module profile; physical confirmation required.
  for (std::uint8_t c : {0xae,0xd5,0x80,0xa8,0x3f,0xd3,0x00,0x40,0x8d,0x14,0x20,0x02,0xa1,0xc8,0xda,0x12,0x81,0x7f,0xd9,0xf1,0xdb,0x40,0xa4,0xa6,0xaf}) command(c);
  return ready_;
}
void Display::row(unsigned page, const std::string& text) {
  if (!ready_ || page > 7) return;
  command(0xb0+page); command(0); command(0x10);
  constexpr std::uint8_t digits[10][3] = {{31,17,31},{18,31,16},{29,21,23},{21,21,31},{7,4,31},{23,21,29},{31,21,29},{1,1,31},{31,21,31},{23,21,31}};
  const std::string alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  constexpr std::uint8_t letters[26][3] = {{30,5,30},{31,21,10},{14,17,17},{31,17,14},{31,21,17},{31,5,1},{14,17,29},{31,4,31},{17,31,17},{8,16,15},{31,4,27},{31,16,16},{31,2,31},{31,1,30},{14,17,14},{31,5,2},{14,25,30},{31,13,18},{18,21,9},{1,31,1},{15,16,15},{7,24,7},{31,8,31},{27,4,27},{3,28,3},{25,21,19}};
  for (unsigned at = 0; at < 128; at += 16) {
    Wire.beginTransmission(address_); Wire.write(0x40);
    for (unsigned x = at; x < at+16; ++x) {
      const unsigned index = x/4, col = x%4; std::uint8_t pixels = 0;
      if (index < text.size() && col < 3) {
        const char c = text[index];
        if (c >= '0' && c <= '9') pixels = digits[c-'0'][col];
        else if (c == '.') pixels = col == 1 ? 16 : 0;
        else if (c == '-') pixels = 4;
        else if (c != ' ') { const auto pos = alphabet.find(c); pixels = pos == std::string::npos ? 31 : letters[pos][col]; }
      }
      Wire.write(pixels);
    }
    if (Wire.endTransmission() != 0) ready_ = false;
  }
}
void Display::show(const Event& e, bool network, bool storage, bool halted) {
  row(0,"UNVERIFIED PILOT NO CONTROL"); row(1,sensor_name(e.sensor)+" "+clock_name(e.clock));
  row(2,"WIFI "+std::string(network?"YES":"NO")+" SD "+(storage?"YES":"NO"));
  if (e.measurements) {
    const auto& m = *e.measurements;
    row(3,"V "+fixed(m.voltage_dv,1)+" A "+fixed(m.current_ma,3)); row(4,"W "+fixed(m.power_dw,1)+" HZ "+fixed(m.frequency_dhz,1));
    row(5,"KWH "+fixed(m.energy_wh,3)+" PF "+fixed(m.power_factor_centi,2));
  } else { row(3,"V UNKNOWN A UNKNOWN"); row(4,"W UNKNOWN HZ UNKNOWN"); row(5,"KWH UNKNOWN PF UNKNOWN"); }
  row(6,halted?"FAULT CAPTURE PAUSED":"SUPPLY UNKNOWN"); row(7,e.measured_at.empty()?"TIME UNTRUSTED":e.measured_at);
}
}  // namespace eazy::fw
#endif
