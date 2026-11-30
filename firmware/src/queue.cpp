#include "eazy/queue.hpp"
#include <algorithm>
#include <cstdio>
#include <limits>

namespace eazy::fw {
namespace {
std::string sealed(const std::string& body) {
  char check[9];
  std::snprintf(check, sizeof(check), "%08x", static_cast<unsigned>(crc32(body)));
  return body + "|" + check + "\n";
}
std::string number(const std::optional<std::uint64_t>& n) {
  return n ? std::to_string(*n) : "-";
}
bool optional_number(std::string_view text, std::optional<std::uint64_t>& n,
                     std::uint64_t max = kMaxSequence) {
  if (text == "-") { n.reset(); return true; }
  std::uint64_t value = 0;
  if (!parse_unsigned(text, max, value)) return false;
  n = value;
  return true;
}
bool final_quality(const std::string& s) {
  return s == "ACCEPTED" || s == "STATUS_RECORDED" || s == "CLOCK_UNTRUSTED";
}
}  // namespace

bool Queue::fail(QueueError error) {
  error_ = error;
  if (error != QueueError::AckMismatch && error != QueueError::InvalidEvent) ready_ = false;
  return false;
}
bool Queue::save() {
  const std::string body = "q1|" + association_.device_id + "|" + association_.binding_id +
    "|" + association_.energy_epoch + "|" + std::to_string(next_) + "|" + number(acked_) +
    "|" + number(first_) + "|" + number(last_) + "|" + (pending_ ? "1" : "0") +
    "|" + (halted_ ? "1" : "0") + "|" + (energy_ ? std::to_string(*energy_) : "-");
  return store_.atomic(kState, sealed(body)) || fail(QueueError::Storage);
}
bool Queue::load(const std::string& text) {
  if (text.empty() || text.size() > 512 || text.back() != '\n') return false;
  const auto at = text.rfind('|');
  if (at == std::string::npos || sealed(text.substr(0, at)) != text) return false;
  std::vector<std::string_view> fields;
  std::size_t start = 0;
  for (std::size_t i = 0; i <= at; ++i) {
    if (text[i] == '|') { fields.emplace_back(text.data() + start, i - start); start = i + 1; }
  }
  if (fields.size() != 11 || fields[0] != "q1") return false;
  Association stored{std::string(fields[1]), std::string(fields[2]), std::string(fields[3])};
  if (!(stored == association_)) { error_ = QueueError::Association; return false; }
  std::optional<std::uint64_t> energy;
  if (!parse_unsigned(fields[4], kMaxSequence + 1, next_) ||
      !optional_number(fields[5], acked_) || !optional_number(fields[6], first_) ||
      !optional_number(fields[7], last_) ||
      !optional_number(fields[10], energy, std::numeric_limits<std::uint32_t>::max()) ||
      (fields[8] != "0" && fields[8] != "1") || (fields[9] != "0" && fields[9] != "1")) return false;
  pending_ = fields[8] == "1"; halted_ = fields[9] == "1";
  energy_ = energy ? std::optional<std::uint32_t>(static_cast<std::uint32_t>(*energy)) : std::nullopt;
  return first_.has_value() == last_.has_value() && (!first_ || (*first_ <= *last_ && *last_ < next_)) &&
    (!acked_ || *acked_ < next_) && (!pending_ || (last_ && acked_ && *last_ == *acked_)) &&
    (!first_ || !acked_ || *acked_ < *first_ || (pending_ && *acked_ == *last_));
}
bool Queue::scan(std::vector<Event>* selected) {
  std::optional<std::uint64_t> previous;
  std::size_t count = 0;
  bool corrupt = false;
  bool first_found = false, last_found = false;
  const bool ok = store_.walk(kJournal, [&](std::string_view row) {
    Event e;
    if (++count > 4096 || !decode_record(row, e) || e.sequence >= next_ ||
        (previous && e.sequence <= *previous)) { corrupt = true; return false; }
    previous = e.sequence;
    if (first_ && e.sequence == *first_) first_found = true;
    if (last_ && e.sequence == *last_) last_found = true;
    if (selected) {
      const bool take = first_ ? e.sequence >= *first_ && e.sequence <= *last_
                              : (!acked_ || e.sequence > *acked_);
      if (take && selected->size() < kMaxEvents) selected->push_back(e);
      else if (take && first_) { corrupt = true; return false; }
    }
    return true;
  });
  if (corrupt || (first_ && (!first_found || !last_found))) return fail(QueueError::Corrupt);
  if (ok) records_ = count;
  return ok || fail(QueueError::Storage);
}
bool Queue::open(const Association& a, bool initialize_empty) {
  ready_ = false; error_ = QueueError::None;
  next_ = 0; acked_.reset(); first_.reset(); last_.reset(); energy_.reset();
  pending_ = false; halted_ = false; association_ = a;
  if (!a.valid()) return fail(QueueError::Association);
  if (!store_.available()) return fail(QueueError::Storage);
  if (!store_.exists(kState)) {
    if (!initialize_empty || store_.exists(kJournal) || store_.exists(kFaults)) return fail(QueueError::Corrupt);
    if (!save() || !store_.atomic(kJournal, "")) return fail(QueueError::Storage);
  } else {
    std::string state;
    if (!store_.read(kState, state, 512)) return fail(QueueError::Storage);
    if (!load(state)) return fail(error_ == QueueError::Association ? error_ : QueueError::Corrupt);
  }
  if (!store_.exists(kJournal) || !scan()) return fail(error_ == QueueError::None ? QueueError::Corrupt : error_);
  ready_ = true;
  return true;
}
bool Queue::capture(Event e) {
  if (!ready_ || halted_) return false;
  if (records_ >= 4096) return fail(QueueError::Storage);
  if (next_ > kMaxSequence) return fail(QueueError::SequenceExhausted);
  e.sequence = next_;
  if (!e.valid()) return fail(QueueError::InvalidEvent);
  const bool reset = e.measurements && energy_ && e.measurements->energy_wh < *energy_;
  if (e.measurements) energy_ = e.measurements->energy_wh;
  ++next_;  // Persist reservation BEFORE append. Interrupted append never reuses it.
  halted_ = reset;
  if (!save()) return false;
  if (!store_.append(kJournal, encode_record(e))) return fail(QueueError::Storage);
  ++records_;
  if (reset) error_ = QueueError::CounterReset;  // Original lower reading is retained for server quarantine.
  return true;
}
std::vector<Event> Queue::batch() {
  std::vector<Event> events;
  if (!ready_ || !scan(&events)) return {};
  if (events.empty()) return events;
  if (!first_) {
    first_ = events.front().sequence; last_ = events.back().sequence;
    if (!save()) return {};
  }
  return events;
}
bool Queue::acknowledge(const BatchReceipt& receipt) {
  if (!ready_ || !first_) return fail(QueueError::AckMismatch);
  std::vector<Event> events;
  if (!scan(&events)) return false;
  if (receipt.schema_version != 1 || receipt.binding_id != association_.binding_id ||
      receipt.energy_epoch != association_.energy_epoch || receipt.acks.size() != events.size() ||
      (receipt.projection_status != "SYNCED" && receipt.projection_status != "PENDING" &&
       receipt.projection_status != "OBSOLETE" && receipt.projection_status != "UNKNOWN")) return fail(QueueError::AckMismatch);
  bool terminal = false;
  for (std::size_t i = 0; i < events.size(); ++i) {
    const auto& ack = receipt.acks[i];
    const auto expected = sha256_(association_.device_id + ":" + association_.energy_epoch + ":" + std::to_string(events[i].sequence));
    if (!hex_id(expected, true) || ack.sequence != events[i].sequence || ack.reading_id != expected ||
        (!final_quality(ack.quality) && ack.quality != "DUPLICATE" && ack.quality != "REJECTED" && ack.quality != "QUARANTINED") ||
        (!ack.original_quality.empty() && !final_quality(ack.original_quality)) ||
        (ack.quality == "DUPLICATE" && !final_quality(ack.original_quality))) return fail(QueueError::AckMismatch);
    terminal = terminal || ack.quality == "REJECTED" || ack.quality == "QUARANTINED";
  }
  if (terminal) {
    // Fault evidence durable BEFORE advancing acknowledgement. Repeated writes
    // after an interrupted state save may duplicate evidence, never lose it.
    for (std::size_t i = 0; i < events.size(); ++i) {
      const auto& ack = receipt.acks[i];
      if ((ack.quality == "REJECTED" || ack.quality == "QUARANTINED") &&
          !store_.append(kFaults, sealed(association_.binding_id + "|" + encode_record(events[i]).substr(0, encode_record(events[i]).size() - 1) + "|" + ack.quality))) return fail(QueueError::Storage);
    }
    halted_ = true;
  }
  acked_ = last_;
  pending_ = receipt.projection_status == "PENDING" ||
    (pending_ && receipt.projection_status == "UNKNOWN");
  if (!pending_) { first_.reset(); last_.reset(); }
  if (!save()) return false;
  error_ = terminal ? QueueError::TerminalAck : QueueError::None;
  return true;
}
bool Queue::compact() {
  if (!ready_ || first_ || !acked_) return false;
  if (!scan()) return false;
  if (!store_.compact(kJournal, *acked_)) return fail(QueueError::Storage);
  return scan();
}
void RetrySchedule::result(std::uint64_t now, unsigned status, unsigned retry_after) {
  if (status == 401 || status == 403 || status == 409) paused_ = true;
  if (status >= 200 && status < 300) failures_ = 0;
  else if (failures_ < 6) ++failures_;
  const std::uint64_t seconds = status >= 200 && status < 300 ? 5 : (5ULL << failures_);
  const auto delay = std::max(seconds, static_cast<std::uint64_t>(retry_after)) * 1000;
  next_ms_ = now > std::numeric_limits<std::uint64_t>::max() - delay
    ? std::numeric_limits<std::uint64_t>::max() : now + delay;
}
unsigned retry_after_seconds(std::string_view text) {
  if (text.empty()) return 0;
  unsigned value=0;
  for(const char c:text) {
    if(c<'0'||c>'9')return 0;
    const unsigned digit=static_cast<unsigned>(c-'0');
    if(value>(std::numeric_limits<unsigned>::max()-digit)/10)return std::numeric_limits<unsigned>::max();
    value=value*10+digit;
  }
  return value;
}
}  // namespace eazy::fw
