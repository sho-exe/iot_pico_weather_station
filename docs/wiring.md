# Wiring & Voltage Divider Guide

Always **unplug the USB cable** from the Pico WH before adding or moving wires.

## Power Rails

- **`VBUS` (Pin 40, 5 V):** Connect **only** to `MQ-7 VCC` to power the internal heater.
- **`3V3(OUT)` (Pin 36, 3.3 V):** Connect to `DHT22 VCC` and `AS5600 VCC`.
- **`GND` (Pin 38 or Pin 33):** Tie the Pico `GND`, `DHT22 GND`, `AS5600 GND`, `MQ-7 GND`, and the bottom leg of `R2` to one continuous ground rail. (Watch out for split blue power rails halfway down full-size breadboards.)

## MQ-7 15 kΩ + 15 kΩ Voltage Divider

```text
MQ-7 AO ────[ R1: 15 kΩ ]────┬────> Pico GP26 (Pin 31)
                             │
                        [ R2: 15 kΩ ]
                             │
                            GND
```

Formula: `V_out = V_in × R2 / (R1 + R2)` → with two equal 15 kΩ resistors, `V_out = V_in × 0.5`.

### 3-Row Breadboard Layout

Pick any two empty numbered rows on the **same side** of the center trench (example: Row 10 and Row 15) plus your shared blue `GND` rail:

| Node | Breadboard Row | Connections |
| :--- | :--- | :--- |
| **`Vin`** | Row 10 | Wire from `MQ-7 AO` + one leg of `R1` (15 kΩ) |
| **`Vout`** | Row 15 | Other leg of `R1` + one leg of `R2` (15 kΩ) + wire to Pico `GP26` (Pin 31) |
| **`GND`** | Blue `GND` rail | Other leg of `R2` + `MQ-7 GND` + Pico `GND` (Pin 38 or Pin 33) |

### Divider Sanity Check

1. Temporarily move `R1`'s input wire from `MQ-7 AO` to Pico `3V3(OUT)` (Pin 36).
2. Run `src/sensor_test.py` — `GP26` should print approximately **`1.65 V`** (`Raw` around `32768`, `AO: 3.30 V`).
3. Unplug USB and move `R1`'s input wire back to `MQ-7 AO` (confirming the pin label is `AO`, not `DO`).

## Enclosure Note

If mounting the MQ-7 and DHT22 in the same enclosure (such as a Stevenson screen), separate them physically—place the DHT22 lower and as far horizontally from the warm MQ-7 heater as practical, ideally with a small baffle—so heater warmth does not skew temperature and humidity readings.
