#pragma once
// UNVERIFIED SOFTWARE ASSUMPTIONS authorized 30 Nov 2026. No wiring/physical approval.
// Generic ESP32-WROOM DevKit target; CP2102 alone does not identify its exact variant.
// RX16/TX17 may conflict with PSRAM on other boards: verify before actual use.
namespace eazy::fw::assumptions {
constexpr bool kHardwareConfirmed = false;
constexpr bool kPhysicalActuationAllowed = false;
constexpr int kPzemRx = 16;
constexpr int kPzemTx = 17;
constexpr int kI2cSda = 21;
constexpr int kI2cScl = 22;
constexpr int kSdSck = 18;
constexpr int kSdMiso = 19;
constexpr int kSdMosi = 23;
constexpr int kSdCs = 13;
constexpr unsigned kOledAddress = 0x3c;  // Assumed display module, not detected.
constexpr unsigned kPzemAddress = 0xf8; // Protocol factory address assumption.
// No relay/contactor GPIO is assigned. Outputs remain simulated/UNKNOWN.
}
