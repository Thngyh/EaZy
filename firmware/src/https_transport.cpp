#ifdef ARDUINO
#include "eazy/arduino_adapters.hpp"
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <mbedtls/sha256.h>
#include <mbedtls/version.h>
#include <ctime>
namespace eazy::fw {
namespace {
class BoundedResponse : public Stream {
 public:
  std::string value;
  bool overflow = false;
  std::size_t write(std::uint8_t byte) override { return write(&byte,1); }
  std::size_t write(const std::uint8_t* bytes, std::size_t count) override {
    if (value.size()+count > 32768) { overflow = true; return 0; }
    value.append(reinterpret_cast<const char*>(bytes),count); return count;
  }
  int available() override { return 0; }
  int read() override { return -1; }
  int peek() override { return -1; }
  void flush() override {}
};
bool parse_receipt(const std::string& body, BatchReceipt& out) {
  JsonDocument document;
  if (deserializeJson(document,body,DeserializationOption::NestingLimit(8))) return false;
  if (!document["schema_version"].is<unsigned>() || document["schema_version"].as<unsigned>() != 1 ||
      !document["binding_id"].is<const char*>() || !document["energy_epoch"].is<const char*>() ||
      !document["projection_status"].is<const char*>() || !document["acks"].is<JsonArray>() || document["acks"].size() > kMaxEvents) return false;
  out = {1,document["binding_id"].as<std::string>(),document["energy_epoch"].as<std::string>(),document["projection_status"].as<std::string>(),{}};
  for (JsonObject row : document["acks"].as<JsonArray>()) {
    if (!row["sequence"].is<std::uint64_t>() || !row["reading_id"].is<const char*>() || !row["quality"].is<const char*>() ||
        (!row["original_quality"].isNull() && !row["original_quality"].is<const char*>())) return false;
    out.acks.push_back({row["sequence"].as<std::uint64_t>(),row["reading_id"].as<std::string>(),row["quality"].as<std::string>(),
      row["original_quality"].isNull()?"":row["original_quality"].as<std::string>()});
  }
  return true;
}
}
std::string device_sha256(std::string_view text) {
  unsigned char bytes[32];
#if MBEDTLS_VERSION_NUMBER >= 0x03000000
  if (mbedtls_sha256(reinterpret_cast<const unsigned char*>(text.data()),text.size(),bytes,0) != 0) return {};
#else
  if (mbedtls_sha256_ret(reinterpret_cast<const unsigned char*>(text.data()),text.size(),bytes,0) != 0) return {};
#endif
  constexpr char hex[] = "0123456789abcdef"; std::string value; value.reserve(64);
  for (auto b : bytes) { value += hex[b>>4]; value += hex[b&15]; }
  return value;
}
bool HttpsTransport::configure(const char* ip, unsigned port, const char* ca, const char* credential, const Association& a) {
  IPAddress address;
  const std::string token = credential;
  if (!private_ipv4(ip) || !address.fromString(ip) || port < 1024 || port > 65535 ||
      address.toString() != ip || std::string(ca).find("-----BEGIN CERTIFICATE-----") == std::string::npos ||
      !valid_device_credential(token,a)) return false;
  ip_ = ip; port_ = port; ca_ = ca; credential_ = token; association_ = a; return true;
}
UploadResult HttpsTransport::send(const std::vector<Event>& events) {
  UploadResult result;
  if (ip_.empty() || WiFi.status() != WL_CONNECTED || time(nullptr) < 1577836800) return result;
  auto body = wire_batch(association_,events); if (body.empty()) return result;
  WiFiClientSecure connection; connection.setCACert(ca_.c_str()); connection.setHandshakeTimeout(10);
  HTTPClient http; http.setConnectTimeout(5000); http.setTimeout(15000); http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
  if (!http.begin(connection,("https://"+ip_+":"+std::to_string(port_)+"/api/v1/device/telemetry").c_str())) return result;
  const char* headers[] = {"Retry-After"}; http.collectHeaders(headers,1);
  http.addHeader("Content-Type","application/json"); http.addHeader("Authorization",("Bearer "+credential_).c_str());
  const int status = http.POST(reinterpret_cast<std::uint8_t*>(body.data()),body.size());
  if (status > 0) result.status = status;
  const std::string retry = http.header("Retry-After").c_str();
  result.retry_after_seconds = retry_after_seconds(retry);
  if (status == 200 && http.getSize() <= 32768) {
    BoundedResponse response;
    if (http.writeToStream(&response) >= 0 && !response.overflow) result.ack_valid = parse_receipt(response.value,result.receipt);
  }
  http.end(); return result;
}
}  // namespace eazy::fw
#endif
