#include "eazy/queue.hpp"
#include "../config/hardware_assumptions.hpp"
#include <openssl/sha.h>
#include <array>
#include <functional>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>

using namespace eazy::fw;
namespace {
void require(bool condition) { if (!condition) throw std::runtime_error("assertion failed"); }
std::string sha(std::string_view value) {
  std::array<unsigned char, SHA256_DIGEST_LENGTH> bytes{};
  SHA256(reinterpret_cast<const unsigned char*>(value.data()), value.size(), bytes.data());
  std::ostringstream out;
  for (auto b : bytes) out << std::hex << std::setw(2) << std::setfill('0') << static_cast<unsigned>(b);
  return out.str();
}
struct MemoryStore : Store {
  std::map<std::string,std::string> files;
  bool present = true, full = false, fail_atomic = false, torn_append = false, reject_append = false;
  bool available() const override { return present; }
  bool exists(const char* name) const override { return files.count(name) != 0; }
  bool read(const char* name, std::string& text, std::size_t bound) override {
    if (!present || !exists(name) || files.at(name).size() > bound) return false;
    text = files.at(name); return true;
  }
  bool atomic(const char* name, const std::string& text) override {
    if (!present || full || fail_atomic) return false;
    files[name] = text; return true;
  }
  bool append(const char* name, const std::string& text) override {
    if (!present || full || reject_append) return false;
    if (torn_append) { files[name] += text.substr(0,text.size()/2); return false; }
    files[name] += text; return true;
  }
  bool walk(const char* name, const std::function<bool(std::string_view)>& visit) override {
    if (!present || !exists(name)) return false;
    const auto& bytes = files.at(name);
    std::size_t at = 0;
    while (at < bytes.size()) {
      const auto end = bytes.find('\n',at);
      if (end == std::string::npos || end + 1 - at > 512) return false;
      if (!visit(std::string_view(bytes).substr(at,end+1-at))) return false;
      at = end+1;
    }
    return true;
  }
  bool compact(const char* name, std::uint64_t acknowledged) override {
    std::string retained;
    if (!walk(name,[&](std::string_view row) {
      Event e;
      if (!decode_record(row,e)) return false;
      if (e.sequence > acknowledged) retained += row;
      return true;
    })) return false;
    return atomic(name,retained);
  }
};
Association association() { return {std::string(32,'a'),std::string(32,'b'),std::string(32,'b')}; }
Event valid_event(std::uint32_t energy = 123) {
  return {0,5000,SensorStatus::Valid,ClockStatus::RtcOk,"2026-11-30T14:00:00+08:00",
          Measurements{2470,77,124,energy,500,65}};
}
BatchReceipt receipt(Queue& q, const std::string& projection = "SYNCED") {
  BatchReceipt r{1,q.association().binding_id,q.association().energy_epoch,projection,{}};
  for (const auto& e : q.batch()) r.acks.push_back({e.sequence,
    sha(q.association().device_id+":"+q.association().energy_epoch+":"+std::to_string(e.sequence)),
    e.sensor == SensorStatus::Valid ? "ACCEPTED" : "STATUS_RECORDED",""});
  return r;
}
std::string seal(const std::string& body) {
  std::ostringstream out; out << body << '|' << std::hex << std::setw(8) << std::setfill('0') << crc32(body) << '\n'; return out.str();
}
std::vector<std::pair<std::string,std::function<void()>>> tests;
void test(std::string name, std::function<void()> body) { tests.emplace_back(std::move(name),std::move(body)); }
void register_tests() {
 test("sha256_standard_vector",[] { require(sha("abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"); });
 test("crc32_standard_vector",[] { require(crc32("123456789")==0xcbf43926); });
 test("modbus_read_only_golden",[] { require(pzem_read_request(0xf8)==std::vector<std::uint8_t>({0xf8,4,0,0,0,10,0x64,0x64})); require(pzem_read_request(0).empty()); });
 test("pzem_exact_integer_registers",[] {
   std::vector<std::uint8_t> frame{0xf8,4,20};
   for (auto n : std::array<std::uint16_t,10>{2470,77,0,124,0,0xffff,0xffff,500,65,0xffff}) { frame.push_back(n>>8); frame.push_back(n&255); }
   auto c=modbus_crc(frame);frame.push_back(c&255);frame.push_back(c>>8);
   auto result=decode_pzem(frame,0xf8);require(result.status==SensorStatus::Valid && result.alarm);
   require(result.measurements->energy_wh==0xffffffffU); require(fixed(result.measurements->energy_wh,3)=="4294967.295");
   frame[4]^=1;require(decode_pzem(frame,0xf8).status==SensorStatus::Invalid);
   require(decode_pzem({},0xf8).status==SensorStatus::NoData);
 });
 test("fixed_decimal_precision",[] { require(fixed(0,3)=="0.000");require(fixed(77,3)=="0.077");require(fixed(9007199254740991ULL,0)=="9007199254740991"); });
 test("calendar_leap_and_clock_failure",[] {
   require(myt_timestamp({2000,2,29,23,59,59},true)=="2000-02-29T23:59:59+08:00");
   require(myt_timestamp({2100,2,29,0,0,0},true).empty());require(myt_timestamp({2026,11,30,0,0,0},false).empty());
   require(!valid_myt_timestamp("2026-11-30T14:00:00+00:00")); require(!valid_myt_timestamp("2026-11-31T14:00:00+08:00"));
 });
 test("rtc_oscillator_bcd_and_calendar_guards",[] {
   const std::array<std::uint8_t,7> raw{0x59,0x58,0x23,1,0x29,0x02,0x00};auto d=ds3231_date(raw,0);require(d.has_value());require(myt_timestamp(*d,true)=="2000-02-29T23:58:59+08:00");
   require(!ds3231_date(raw,0x80));auto bad=raw;bad[2]=0x63;require(!ds3231_date(bad,0));bad=raw;bad[6]=0x26;require(!ds3231_date(bad,0));bad=raw;bad[0]=0x5a;require(!ds3231_date(bad,0));bad=raw;bad[3]=0;require(!ds3231_date(bad,0));
 });
 test("private_endpoint_literal_only",[] {
   for(const auto ip:{"10.0.0.1","172.16.0.1","172.31.255.254","192.168.1.1"})require(private_ipv4(ip));
   for(const auto ip:{"127.0.0.1","169.254.1.1","172.32.0.1","8.8.8.8","10.01.0.1","10.0.0.256","10.0.0.1.evil","localhost","eazy.example","10.0.0.1:443","::1","https://10.0.0.1"})require(!private_ipv4(ip));
 });
 test("device_credential_exact_shape_and_association",[] {
   const auto token="eazy_dt1."+association().device_id+"."+std::string(43,'x');require(valid_device_credential(token,association()));
   require(!valid_device_credential(token+"\r\n",association()));auto a=association();a.device_id=std::string(32,'d');require(!valid_device_credential(token,a));require(!valid_device_credential("",association()));
 });
 test("sensor_warmup_and_timeout_never_fabricate_zero",[] {
   std::vector<std::uint8_t> frame{0xf8,4,20};for(auto n:std::array<std::uint16_t,10>{2470,77,0,124,0,123,0,500,65,0}){frame.push_back(n>>8);frame.push_back(n&255);}const auto c=modbus_crc(frame);frame.push_back(c&255);frame.push_back(c>>8);
   SensorAcquisition sensor;require(sensor.classify({},0xf8).status==SensorStatus::NoData);require(sensor.classify(frame,0xf8).status==SensorStatus::Warmup);require(sensor.classify(frame,0xf8).status==SensorStatus::Warmup);require(sensor.classify(frame,0xf8).status==SensorStatus::Valid);
   require(!sensor.classify({},0xf8).measurements);frame[0]=1;require(sensor.classify(frame,0xf8).status==SensorStatus::Invalid);
 });
 test("wire_null_semantics_and_invalid_enums",[] {
   Event e;require(e.valid());require(wire_event(e).find("\"measurements\":null")!=std::string::npos);
   e.clock=static_cast<ClockStatus>(42);require(!e.valid());e=valid_event();e.sensor=static_cast<SensorStatus>(42);require(!e.valid());
   e=valid_event();e.measurements.reset();require(!e.valid());e=valid_event();e.measured_at.clear();require(!e.valid());
 });
 test("journal_roundtrip_and_corruption",[] {
   auto e=valid_event(0xffffffffU);e.sequence=kMaxSequence;e.uptime_ms=0xffffffffU;Event decoded;
   const auto row=encode_record(e);require(decode_record(row,decoded));require(wire_event(e)==wire_event(decoded));
   for (std::size_t i=0;i<row.size();++i) { auto bad=row;bad[i]^=1;require(!decode_record(bad,decoded)); }
   require(!decode_record(row.substr(0,row.size()-1),decoded));require(!decode_record(std::string(513,'x'),decoded));
 });
 test("batch_bounds_and_order",[] {
   std::vector<Event> v(60,valid_event());for(std::size_t i=0;i<v.size();++i)v[i].sequence=i;
   require(!wire_batch(association(),v).empty());v.push_back(valid_event());require(wire_batch(association(),v).empty());
   v.resize(2);v[1].sequence=0;require(wire_batch(association(),v).empty());require(wire_batch(association(),{}).empty());
 });
 test("explicit_empty_initialization_only",[] { MemoryStore s;Queue q(s,sha);require(!q.open(association()));require(q.open(association(),true));require(q.next_sequence()==0); });
 test("missing_card_does_not_initialize",[] { MemoryStore s;s.present=false;Queue q(s,sha);require(!q.open(association(),true));require(s.files.empty()); });
 test("missing_state_never_resets_existing_journal",[] { MemoryStore s;s.files[Queue::kJournal]="";Queue q(s,sha);require(!q.open(association(),true));require(!s.exists(Queue::kState)); });
 test("missing_journal_preserves_state",[] { MemoryStore s;Queue q(s,sha);require(q.open(association(),true));s.files.erase(Queue::kJournal);const auto before=s.files;require(!q.open(association(),true));require(s.files==before); });
 test("reboot_preserves_original_sequence_and_capture_time",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));const auto original=q.batch();
   Queue reboot(s,sha);require(reboot.open(association()));require(wire_batch(association(),reboot.batch())==wire_batch(association(),original));require(reboot.capture(valid_event(124)));require(reboot.next_sequence()==2);
 });
 test("reserved_sequence_not_reused_after_append_failure",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));s.full=true; // Reserve save itself fails: no event append.
   require(!q.capture(valid_event()));s.full=false;Queue reboot(s,sha);require(reboot.open(association()));require(reboot.next_sequence()==0);
 });
 test("torn_append_blocks_recovery_without_truncation",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));s.torn_append=true;require(!q.capture(valid_event()));const auto before=s.files;
   Queue reboot(s,sha);require(!reboot.open(association(),true));require(s.files==before);
 });
 test("reserved_sequence_gap_after_zero_byte_append_failure",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));s.reject_append=true;require(!q.capture(valid_event()));
   require(!q.ready());s.reject_append=false;Queue reboot(s,sha);require(reboot.open(association()));require(reboot.next_sequence()==1);require(reboot.capture(valid_event()));require(reboot.batch().front().sequence==1);
 });
 test("inflight_state_save_failure_never_returns_sendable_batch",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));s.fail_atomic=true;require(q.batch().empty());require(!q.ready());
   s.fail_atomic=false;Queue reboot(s,sha);require(reboot.open(association()));require(reboot.batch().size()==1);
 });
 test("ack_state_save_failure_replays_original_after_reboot",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));auto r=receipt(q);s.fail_atomic=true;require(!q.acknowledge(r));
   s.fail_atomic=false;Queue reboot(s,sha);require(reboot.open(association()));require(!reboot.acknowledged());require(reboot.batch().size()==1);
 });
 test("compaction_failure_keeps_unacknowledged_records",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));auto r=receipt(q);require(q.capture(valid_event(124)));require(q.acknowledge(r));
   const auto journal=s.files[Queue::kJournal];s.fail_atomic=true;require(!q.compact());require(s.files[Queue::kJournal]==journal);
   s.fail_atomic=false;Queue reboot(s,sha);require(reboot.open(association()));require(reboot.batch().front().sequence==1);
 });
 test("out_of_order_valid_crc_records_fail_closed",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));require(q.capture(valid_event(124)));
   const auto cut=s.files[Queue::kJournal].find('\n')+1;s.files[Queue::kJournal]=s.files[Queue::kJournal].substr(cut)+s.files[Queue::kJournal].substr(0,cut);const auto before=s.files;
   require(!q.open(association()));require(q.error()==QueueError::Corrupt);require(s.files==before);
 });
 test("state_checksum_failure_preserves_every_byte",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));s.files[Queue::kState][2]^=1;const auto before=s.files;require(!q.open(association(),true));require(s.files==before);
 });
 test("binding_or_epoch_change_never_reassigns_old_records",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));const auto before=s.files;auto a=association();a.binding_id=a.energy_epoch=std::string(32,'c');
   require(!q.open(a,true));require(q.error()==QueueError::Association);require(s.files==before);
 });
 test("lost_http_response_replays_same_batch_after_reboot",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));const auto body=wire_batch(association(),q.batch());
   require(q.capture(valid_event(124)));Queue reboot(s,sha);require(reboot.open(association()));require(wire_batch(association(),reboot.batch())==body);
   auto r=receipt(reboot);r.acks[0].quality="DUPLICATE";r.acks[0].original_quality="ACCEPTED";require(reboot.acknowledge(r));require(reboot.batch().front().sequence==1);
 });
 for(const std::string field : {"partial","sequence","reading_id","binding","epoch","schema","quality","duplicate","original_quality","projection","order"}) {
   test("bad_ack_"+field,[field] {
     MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));require(q.capture(valid_event(124)));auto r=receipt(q);const auto before=s.files;
     if(field=="partial") r.acks.pop_back();else if(field=="sequence")r.acks[0].sequence=99;else if(field=="reading_id")r.acks[0].reading_id=std::string(64,'0');
     else if(field=="binding")r.binding_id=std::string(32,'c');else if(field=="epoch")r.energy_epoch=std::string(32,'c');else if(field=="schema")r.schema_version=2;
     else if(field=="quality")r.acks[0].quality="IGNORED";else if(field=="duplicate")r.acks[0].quality="DUPLICATE";else if(field=="original_quality")r.acks[0].original_quality="IGNORED";else if(field=="projection")r.projection_status="OK";else std::swap(r.acks[0],r.acks[1]);
     require(!q.acknowledge(r));require(!q.acknowledged());require(s.files==before);
   });
 }
 test("pending_projection_replays_until_synced",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));auto r=receipt(q,"PENDING");require(q.acknowledge(r));require(q.projection_pending());require(!q.compact());
   Queue reboot(s,sha);require(reboot.open(association()));require(reboot.batch().size()==1);r=receipt(reboot,"UNKNOWN");r.acks[0].quality="DUPLICATE";r.acks[0].original_quality="ACCEPTED";require(reboot.acknowledge(r));require(reboot.projection_pending());
   r.projection_status="SYNCED";require(reboot.acknowledge(r));require(reboot.batch().empty());require(reboot.compact());require(s.files[Queue::kJournal].empty());
 });
 test("terminal_fault_durable_before_ack_and_halts_capture",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));auto r=receipt(q);r.acks[0].quality="QUARANTINED";
   require(q.acknowledge(r));require(s.files[Queue::kFaults].find("QUARANTINED")!=std::string::npos);require(q.halted());require(!q.capture(valid_event()));Queue reboot(s,sha);require(reboot.open(association()));require(reboot.halted());
 });
 test("fault_write_failure_does_not_ack",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));auto r=receipt(q);r.acks[0].quality="REJECTED";s.full=true;require(!q.acknowledge(r));require(!q.acknowledged());s.full=false;Queue reboot(s,sha);require(reboot.open(association()));require(reboot.batch().size()==1);
 });
 test("counter_reset_retained_and_persistent_halt",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event(1000)));require(q.capture(valid_event(1)));require(q.error()==QueueError::CounterReset);require(q.batch().back().measurements->energy_wh==1);
   Queue reboot(s,sha);require(reboot.open(association()));require(reboot.halted());require(!reboot.capture(valid_event(2)));
 });
 test("sequence_exhaustion_never_wraps",[] {
   MemoryStore s;Queue q(s,sha);require(q.open(association(),true));auto a=association();s.files[Queue::kState]=seal("q1|"+a.device_id+"|"+a.binding_id+"|"+a.energy_epoch+"|"+std::to_string(kMaxSequence)+"|-|-|-|0|0|-");
   require(q.open(a));require(q.capture(valid_event()));require(q.batch()[0].sequence==kMaxSequence);require(!q.capture(valid_event()));require(q.error()==QueueError::SequenceExhausted);
 });
 test("credential_rotation_does_not_mutate_queue",[] { MemoryStore s;Queue q(s,sha);require(q.open(association(),true));require(q.capture(valid_event()));const auto before=s.files;RetrySchedule r;r.result(0,401);require(r.paused());r.credentials_rotated();require(!r.paused());require(s.files==before); });
 test("retry_after_and_auth_pause",[] { RetrySchedule r;r.result(0,429,1800);require(!r.due(1799999));require(r.due(1800000));r.result(1800000,503);require(!r.due(1800001));r.result(2000000,409);require(r.paused());require(!r.due(9999999)); });
 test("retry_bounded_and_success_rate",[] { RetrySchedule r;for(unsigned i=0;i<100;++i)r.result(0,503);require(r.next_ms()==320000);r.result(0,200);require(!r.due(4999));require(r.due(5000)); });
 test("retry_after_leading_zeros_and_overflow_never_shorten",[] {
   require(retry_after_seconds("0001800")==1800);require(retry_after_seconds("12x")==0);require(retry_after_seconds("999999999999999999999999")==0xffffffffU);
   RetrySchedule r;r.result(0,429,retry_after_seconds("999999999999999999999999"));require(!r.due(86400000));
 });
 test("physical_outputs_inactive",[] { require(!eazy::fw::assumptions::kHardwareConfirmed);require(!eazy::fw::assumptions::kPhysicalActuationAllowed);SimulatedActuator a;require(!a.physical_command(true));require(std::string(a.confirmed_supply())=="UNKNOWN"); });
}
}  // namespace
int main(int argc, char** argv) {
 if(argc==9 && (std::string(argv[1])=="--wire" || std::string(argv[1])=="--ack")) {
   const Association a{argv[2],argv[3],argv[3]};MemoryStore store;Queue q(store,sha);
   if(!q.open(a,true))return 2;
   for(unsigned i=0;i<5;++i) {
     auto e=valid_event(1000+i);e.measured_at=argv[4+i];e.uptime_ms=i*1000;
     if(i==0 || i==4){e.sensor=i==0?SensorStatus::Warmup:SensorStatus::NoData;e.measurements.reset();}
     if(!q.capture(e))return 3;
   }
   const auto body=wire_batch(a,q.batch());if(body.empty())return 4;
   if(std::string(argv[1])=="--wire"){std::cout<<body<<'\n';return 0;}
   BatchReceipt r;unsigned count=0;
   if(!(std::cin>>r.schema_version>>r.binding_id>>r.energy_epoch>>r.projection_status>>count) || count>60)return 5;
   for(unsigned i=0;i<count;++i){Ack ack;if(!(std::cin>>ack.sequence>>ack.reading_id>>ack.quality>>ack.original_quality))return 6;if(ack.original_quality=="-")ack.original_quality.clear();r.acks.push_back(ack);}
   std::string extra;if(std::cin>>extra)return 7;
   if(!q.acknowledge(r))return 8;
   std::cout<<"{\"accepted\":true,\"remaining\":"<<q.batch().size()<<",\"pending\":"<<(q.projection_pending()?"true":"false")<<",\"halted\":"<<(q.halted()?"true":"false")<<",\"next_sequence\":"<<q.next_sequence()<<"}\n";return 0;
 }
 if(argc>1) { std::vector<Event> events;for(unsigned i=0;i<60;++i) { auto e=valid_event(i);e.sequence=i;if(i%4) { e.sensor=static_cast<SensorStatus>(i%4);e.measurements.reset(); }if(i%5==0) { e.clock=ClockStatus::RtcUntrusted;e.measured_at.clear(); }events.push_back(e); } std::cout<<wire_batch(association(),events)<<'\n';return 0; }
 register_tests();unsigned failed=0;
 for(const auto& entry:tests) { try { entry.second();std::cout<<"PASS "<<entry.first<<'\n'; }catch(const std::exception& e) {++failed;std::cout<<"FAIL "<<entry.first<<": "<<e.what()<<'\n';} }
 std::cout<<"RESULT "<<tests.size()-failed<<" passed, "<<failed<<" failed\n";return failed?1:0;
}
