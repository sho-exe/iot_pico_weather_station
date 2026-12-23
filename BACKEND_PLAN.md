# Phase 3 Backend Plan: Wi-Fi & ThingSpeak Cloud Logging

This plan covers adding Wi-Fi connectivity and periodic cloud data logging to **ThingSpeak** on the **Raspberry Pi Pico WH** (MicroPython), building directly on the verified hardware setup in [`docs/wiring.md`](docs/wiring.md) and [`src/sensor_test.py`](src/sensor_test.py).

---

## 1. Architecture Overview

```text
[DHT22 (GP15)]      ─┐
[AS5600 (GP0/GP1)]  ─┼─► Pico WH (src/main.py) ──► Wi-Fi (2.4 GHz) ──► ThingSpeak API
[MQ-7 (GP26/Div)]   ─┘        ▲                                        (https://api.thingspeak.com/update)
                              │
                     secrets.py (gitignored)
```

- **Local hardware test preserved:** The standalone sensor test script lives in `src/sensor_test.py` for offline wiring checks.
- **Production firmware:** `src/main.py` connects to Wi-Fi, reads all three sensors, and posts readings to ThingSpeak every **20 seconds** (safely above ThingSpeak's 15-second free-tier rate limit).
- **Credential isolation:** Wi-Fi credentials and the ThingSpeak Write API key are stored in a gitignored `secrets.py` file on the Pico WH, with a committed template at `src/secrets.example.py`.

---

## 2. ThingSpeak Channel & Field Mapping

Create a ThingSpeak channel with the following fields:

| ThingSpeak Field | Metric | Sensor | Units / Range | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Field 1** | Temperature | DHT22 (`GP15`) | `°C` | Rounded to 1 decimal place |
| **Field 2** | Humidity | DHT22 (`GP15`) | `% RH` | Rounded to 1 decimal place |
| **Field 3** | Wind Direction | AS5600 (`GP0`/`GP1`, `0x36`) | `deg` (`0.0–359.9`) | Sent when magnet is detected |
| **Field 4** | CO Sensor Voltage (`AO`) | MQ-7 (`GP26` via 15k/15k divider) | `V` (`0.00–5.00`) | Reconstructed `AO = V_GP26 × 2.0`, 8-sample average |
| **Field 5** | MQ-7 Raw ADC | MQ-7 (`GP26`) | `0–65535` | 16-bit averaged raw ADC value for calibration |
| **`status`** *(built-in)* | Node Health Summary | All sensors | Text | e.g. `OK`, `MAG:NO MAGNET`, or `DHT22_ERR` |

---

## 3. Secrets Management

1. Update `.gitignore` to ignore:
   - `secrets.py`
   - `src/secrets.py`
   - Common Python / OS artifacts (`__pycache__/`, `*.pyc`, `.DS_Store`, etc.)
2. Provide `src/secrets.example.py` with placeholder keys:
   - `WIFI_SSID`
   - `WIFI_PASSWORD`
   - `THINGSPEAK_WRITE_API_KEY` (Channel Write API Key)
   - `THINGSPEAK_CHANNEL_ID` (optional metadata for Phase 4 frontend)
3. On the Pico WH (via Thonny), save your real copy as `secrets.py` alongside `main.py` in the device root (`/`).

---

## 4. Firmware Design (`src/main.py`)

### Hardware Constants (Matching `src/sensor_test.py`)
- `DHT22_PIN = 15`
- `I2C_ID = 0`, `I2C_SDA_PIN = 0`, `I2C_SCL_PIN = 1`, `I2C_FREQ = 100_000`, `AS5600_ADDR = 0x36`
- `MQ7_ADC_PIN = 26`, `MQ7_DIVIDER_RATIO = 2.0`, `ADC_REF_V = 3.3`, `ADC_MAX = 65535`
- `UPLOAD_INTERVAL_S = 20` (minimum 15 s for ThingSpeak free tier)

### Reliability & Error Handling
- **Wi-Fi auto-reconnect:** Connect on startup with a 20-second timeout; before every upload, verify `wlan.isconnected()` and reconnect automatically if dropped.
- **Sensor fault isolation:** Each sensor is read inside its own `try/except`. A transient DHT22 timeout retries once after 2 seconds; if a sensor still fails, the remaining valid fields are still uploaded and the issue is noted in ThingSpeak's `status` field.
- **Memory safety (RP2040):**
  - Always close HTTP responses (`resp.close()`) in a `finally:` block to prevent socket/memory leaks.
  - Run `gc.collect()` after each upload cycle.
  - Use a fallback if `urequests` does not accept the `timeout` keyword on older firmware builds.
- **Response validation:** ThingSpeak returns HTTP `200` with body `"0"` when rate-limited or given an invalid API key; treat only HTTP `200` with a positive numeric entry ID as a successful upload.
- **LED status indicator:** Uses `Pin("LED", Pin.OUT)` to blink while connecting and flash briefly on successful upload.

---

## 5. Deployment & Verification Steps

1. Create a free channel on [ThingSpeak](https://thingspeak.com/) and enable Fields 1–5 matching the table above.
2. Copy `src/secrets.example.py` to `src/secrets.py` (gitignored) and fill in your 2.4 GHz Wi-Fi SSID, password, and ThingSpeak **Write API Key**.
3. Open Thonny connected to the Pico WH and upload both `src/secrets.py` (saved as `/secrets.py`) and `src/main.py` (saved as `/main.py`).
4. Run `main.py` in Thonny and verify:
   - Wi-Fi connects and prints the assigned IP address.
   - Sensor readings print cleanly every 20 seconds.
   - ThingSpeak responds with incrementing entry IDs (`Entry ID: 1`, `2`, ...) and live charts populate in the ThingSpeak dashboard.
