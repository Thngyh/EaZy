#pragma once

#include "eazy/telemetry.hpp"
#include <functional>

namespace eazy::fw {
// Adapters must bound reads, reject incomplete lines and report all I/O errors.
// atomic() must durably replace the old file; a failed append may leave a torn
// record, which recovery detects and preserves rather than truncating silently.
class Store {
 public:
  virtual ~Store() = default;
  virtual bool available() const = 0;
  virtual bool exists(const char* path) const = 0;
  virtual bool read(const char* path, std::string& value, std::size_t limit) = 0;
  virtual bool atomic(const char* path, const std::string& value) = 0;
  virtual bool append(const char* path, const std::string& value) = 0;
  virtual bool walk(const char* path, const std::function<bool(std::string_view)>& row) = 0;
  // Atomically retain records newer than acknowledged; NEVER discard a partial
  // line/corrupt input. Implementations must verify every input record first.
  virtual bool compact(const char* path, std::uint64_t acknowledged) = 0;
};

enum class QueueError { None, Storage, Corrupt, Association, InvalidEvent,
                        SequenceExhausted, CounterReset, TerminalAck, AckMismatch };
struct Ack {
  std::uint64_t sequence = 0;
  std::string reading_id, quality, original_quality;
};
struct BatchReceipt {
  unsigned schema_version = 0;
  std::string binding_id, energy_epoch, projection_status;
  std::vector<Ack> acks;
};
using Sha256 = std::function<std::string(std::string_view)>;
unsigned retry_after_seconds(std::string_view text);

class Queue {
 public:
  explicit Queue(Store& store, Sha256 sha256) : store_(store), sha256_(sha256) {}
  bool open(const Association& association, bool initialize_empty = false);
  bool capture(Event event);  // Caller cannot choose/reuse its sequence.
  std::vector<Event> batch(); // Durable single in-flight range, oldest first.
  bool acknowledge(const BatchReceipt& receipt);
  bool compact();
  QueueError error() const { return error_; }
  std::uint64_t next_sequence() const { return next_; }
  const Association& association() const { return association_; }
  bool projection_pending() const { return pending_; }
  bool halted() const { return halted_; }
  bool ready() const { return ready_; }
  std::optional<std::uint64_t> acknowledged() const { return acked_; }
  static constexpr const char* kState = "/eazy-state.v1";
  static constexpr const char* kJournal = "/eazy-events.v1";
  static constexpr const char* kFaults = "/eazy-faults.v1";
 private:
  Store& store_;
  Sha256 sha256_;
  Association association_;
  std::uint64_t next_ = 0;
  std::optional<std::uint64_t> acked_, first_, last_;
  std::optional<std::uint32_t> energy_;
  bool pending_ = false, halted_ = false, ready_ = false;
  std::size_t records_ = 0;
  QueueError error_ = QueueError::None;
  bool save();
  bool load(const std::string& state);
  bool scan(std::vector<Event>* selected = nullptr);
  bool fail(QueueError error);
};

// Transport-independent scheduling: no busy loops or immediate retries. Server
// Retry-After is a minimum, never shortened; uint64 monotonic input is explicit.
class RetrySchedule {
 public:
  bool due(std::uint64_t now_ms) const { return !paused_ && now_ms >= next_ms_; }
  void result(std::uint64_t now_ms, unsigned status, unsigned retry_after_seconds = 0);
  bool paused() const { return paused_; }
  void credentials_rotated() { paused_ = false; failures_ = 0; }
  std::uint64_t next_ms() const { return next_ms_; }
 private:
  unsigned failures_ = 0;
  std::uint64_t next_ms_ = 0;
  bool paused_ = false;
};

// No physical actuator implementation or GPIO exists. Supply stays UNKNOWN.
struct SimulatedActuator {
  bool desired_on = true;
  const char* confirmed_supply() const { return "UNKNOWN"; }
  bool physical_command(bool) const { return false; }
};
}  // namespace eazy::fw
