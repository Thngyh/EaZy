#pragma once
// Copy locally to private_config.hpp; never commit populated values.
// Empty defaults enable nothing. No Firebase configuration or private keys.
namespace eazy::fw::configuration {
inline constexpr const char* kSsid = "";
inline constexpr const char* kWifiPassword = "";
inline constexpr const char* kDeviceId = "";
inline constexpr const char* kBindingId = "";
inline constexpr const char* kEnergyEpoch = "";
inline constexpr const char* kDeviceCredential = "";
inline constexpr const char* kServerIp = "";  // Exact private IPv4, no DNS fallback.
inline constexpr unsigned kServerPort = 18443;
inline constexpr const char* kTrustedCaPem = "";  // Public CA certificate only.
inline constexpr bool kInitializeEmptyCard = false;
inline constexpr unsigned kCaptureSeconds = 10;
}
