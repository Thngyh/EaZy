#ifdef ARDUINO
#include "eazy/arduino_adapters.hpp"
#include <SPI.h>
namespace eazy::fw {
namespace {
constexpr std::size_t kJournalBytes = 512 * 1024;
constexpr std::size_t kFaultBytes = 128 * 1024;
bool line(File& file, std::string& row) {
  row.clear();
  while (file.available()) {
    const int c = file.read();
    if (c < 0 || row.size() >= 512) return false;
    row.push_back(static_cast<char>(c));
    if (c == '\n') return true;
  }
  return false;
}
bool enough_space(std::size_t bytes) {
  const auto total = SD.totalBytes(), used = SD.usedBytes();
  return total >= used && total - used > bytes + 8192;
}
}
bool SdStore::begin(int cs, int sck, int miso, int mosi) {
  SPI.begin(sck,miso,mosi,cs);
  available_ = SD.begin(cs,SPI,4000000) && SD.cardType() != CARD_NONE;
  if (!available_) return false;
  // Incomplete FAT replacement requires supervised recovery. Preserve all
  // candidate files rather than guess which sequence reservation was durable.
  for (const auto path : {Queue::kState,Queue::kJournal,Queue::kFaults}) {
    if (SD.exists((std::string(path)+".new").c_str()) || SD.exists((std::string(path)+".bak").c_str())) available_ = false;
  }
  return available_;
}
bool SdStore::exists(const char* path) const { return available_ && SD.exists(path); }
bool SdStore::read(const char* path, std::string& value, std::size_t limit) {
  if (!available_) return false;
  File file = SD.open(path,FILE_READ);
  if (!file || file.size() > limit) return false;
  const auto expected = file.size(); value.clear();
  while (file.available() && value.size() < limit) {
    const auto byte = file.read(); if (byte < 0) return false;
    value.push_back(static_cast<char>(byte));
  }
  return value.size() == expected;
}
bool SdStore::replace(const char* path) {
  const auto pending = std::string(path)+".new", backup = std::string(path)+".bak";
  if (SD.exists(backup.c_str())) { available_ = false; return false; }
  if (SD.exists(path) && !SD.rename(path,backup.c_str())) { available_ = false; return false; }
  if (!SD.rename(pending.c_str(),path)) { available_ = false; return false; }
  if (SD.exists(backup.c_str()) && !SD.remove(backup.c_str())) { available_ = false; return false; }
  return true;
}
bool SdStore::atomic(const char* path, const std::string& value) {
  const auto pending = std::string(path)+".new";
  if (!available_ || SD.exists(pending.c_str()) || !enough_space(value.size())) return false;
  File file = SD.open(pending.c_str(),FILE_WRITE); if (!file) return false;
  const bool ok = file.write(reinterpret_cast<const std::uint8_t*>(value.data()),value.size()) == value.size();
  file.flush(); file.close();
  if (!ok) { available_ = false; return false; }
  return replace(path);
}
bool SdStore::append(const char* path, const std::string& value) {
  if (!available_ || !enough_space(value.size())) return false;
  File file = SD.open(path,FILE_APPEND);
  const auto limit = std::string(path) == Queue::kJournal ? kJournalBytes : kFaultBytes;
  if (!file || file.size()+value.size() > limit) return false;
  const bool ok = file.write(reinterpret_cast<const std::uint8_t*>(value.data()),value.size()) == value.size();
  file.flush(); file.close(); if (!ok) available_ = false;
  return ok;
}
bool SdStore::walk(const char* path, const std::function<bool(std::string_view)>& visit) {
  if (!available_) return false;
  File file = SD.open(path,FILE_READ); if (!file || file.size() > kJournalBytes) return false;
  std::string row; unsigned count = 0;
  while (file.available()) if (++count > 4096 || !line(file,row) || !visit(row)) return false;
  return true;
}
bool SdStore::compact(const char* path, std::uint64_t acknowledged) {
  const auto pending = std::string(path)+".new";
  if (!available_ || SD.exists(pending.c_str()) || !enough_space(kJournalBytes)) return false;
  File output = SD.open(pending.c_str(),FILE_WRITE); if (!output) return false;
  const bool ok = walk(path,[&](std::string_view row) {
    Event e; if (!decode_record(row,e)) return false;
    return e.sequence <= acknowledged || output.write(reinterpret_cast<const std::uint8_t*>(row.data()),row.size()) == row.size();
  });
  output.flush(); output.close(); if (!ok) { available_ = false; return false; }
  return replace(path);
}
}  // namespace eazy::fw
#endif
