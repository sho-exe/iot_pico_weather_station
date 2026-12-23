# Pico WH IoT Weather Station

An IoT weather and air-quality monitoring node built with a **Raspberry Pi Pico WH** running **MicroPython**, combining temperature/humidity, magnetic wind-direction sensing, and carbon monoxide detection.

## Hardware

- **Microcontroller:** Raspberry Pi Pico WH (RP2040, 3.3 V logic)
- **Temperature & Humidity:** DHT22
- **Angle / Wind Direction:** AS5600 12-bit magnetic rotary encoder (I2C, address `0x36`) + diametrically magnetized magnet
- **CO Gas Sensor:** MQ-7 Flying-Fish module (5 V powered)
- **Protection Circuit:** Two **15 kΩ** resistors (1:1 voltage divider on MQ-7 `AO` to keep `GP26` safely under 3.3 V)
- **Extras:** Breadboard, jumper wires, data-capable micro-USB cable

## Quick Pin Mapping

| Component | Sensor Pin | Pico WH Pin | Notes |
| :--- | :--- | :--- | :--- |
| **DHT22** | `VCC` | `3V3(OUT)` (Pin 36) | 3.3 V supply |
| **DHT22** | `GND` | `GND` (shared rail) | |
| **DHT22** | `DATA` | `GP15` (Pin 20) | Bare 4-pin sensors need a 4.7–10 kΩ pull-up to `3V3` |
| **AS5600** | `VCC` | `3V3(OUT)` (Pin 36) | Keeps `SDA`/`SCL` at 3.3 V logic |
| **AS5600** | `GND` | `GND` (shared rail) | |
| **AS5600** | `SDA` | `GP0` (Pin 1) | I2C0 SDA |
| **AS5600** | `SCL` | `GP1` (Pin 2) | I2C0 SCL |
| **MQ-7 (Flying-Fish)** | `VCC` | `VBUS` (Pin 40) | 5 V heater supply |
| **MQ-7 (Flying-Fish)** | `GND` | `GND` (shared rail) | |
| **MQ-7 (Flying-Fish)** | `AO` | `GP26` (Pin 31) via divider | Junction of two 15 kΩ resistors (`DIVIDER_RATIO = 2.0`) |
| **MQ-7 (Flying-Fish)** | `DO` | Unconnected | Not used in this test script |

> **Safety Note:** Never wire the MQ-7 Flying-Fish `AO` pin directly to `GP26`. Because the module runs on 5 V from `VBUS`, `AO` can output up to 5 V, while the RP2040 ADC pins are 3.3 V max. See [`docs/wiring.md`](docs/wiring.md) for the exact breadboard divider layout.

## Software Setup & Running the Test

1. Install **Thonny IDE** and flash the latest **MicroPython firmware for Raspberry Pi Pico W** if not already installed.
2. Connect the Pico WH via a data-capable micro-USB cable.
3. In Thonny, go to **Run → Configure interpreter...**, pick **MicroPython (Raspberry Pi Pico)**, and select the active USB port (on macOS, typically `/dev/cu.usbmodem*`).
4. Open [`src/sensor_test.py`](src/sensor_test.py) in Thonny and click **Run** (or save it onto the Pico WH if running standalone).

## Example Output

```text
=== Combined Sensor Test Starting ===
I2C devices found: ['0x36']
-------------------------------------
DHT22  | Temp: 28.4 C | Humidity: 72.1 %
AS5600 | Raw: 1024 | Angle:   90.0 deg | Magnet: OK
MQ-7   | Raw: 45755 | GP26: 2.30 V | AO: 4.61 V
-------------------------------------
```

*(Note: A cold or newly powered MQ-7 Flying-Fish sensor typically reads high on `AO` initially—around 3.5–4.8 V—and gradually drifts lower over several minutes of warm-up as the heater stabilizes. Readings here are relative voltage levels, not calibrated ppm.)*

## Troubleshooting

- **`I2C devices found: []`:** Verify AS5600 `SDA` (`GP0`), `SCL` (`GP1`), `3V3`, and `GND`; swapping `SDA` and `SCL` is the most common cause.
- **`DHT22 ERROR: [Errno 110] ETIMEDOUT`:** Check `GP15` and power; if using a bare 4-pin DHT22, add a 4.7–10 kΩ pull-up resistor between `DATA` and `3V3`.
- **`AS5600` reports `NO MAGNET` / `TOO WEAK` / `TOO STRONG`:** Center a diametrically magnetized magnet about 1–3 mm above the IC.
- **`MQ-7` reads `Raw: 65535` (`GP26: 3.30 V`):** Unplug USB immediately and confirm both 15 kΩ resistors form a voltage divider with `R2` tied to the Pico's `GND` rail (see `docs/wiring.md`).
- **Thonny cannot open `/dev/cu.usbmodem...` (`Errno 2`):** Unplug USB, inspect for any `VBUS`/`3V3` to `GND` short on the breadboard, and re-select the updated port in Thonny.

## Project Roadmap

- [x] **Phase 1:** Hardware wiring & MQ-7 15 kΩ voltage divider safety verification
- [x] **Phase 2:** Combined MicroPython sensor test script (`src/sensor_test.py`)
- [ ] **Phase 3:** Wi-Fi & ThingSpeak cloud data logging (add credentials in a gitignored `secrets.py`)
- [ ] **Phase 4:** Web monitoring frontend / dashboard
- [ ] **Phase 5:** Enclosure design & assembly (`enclosure/`)
