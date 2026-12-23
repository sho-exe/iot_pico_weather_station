# Breadboard Wiring Guide

Always **unplug the micro-USB cable** from the Pico WH before placing components or moving jumper wires.

This guide assumes a standard breadboard with at least **30 rows** (half-size or full-size) and male-to-female / male-to-male jumper wires. If your breadboard rows are numbered differently, keep the same pin connections and place the voltage divider on empty rows clear of the Pico WH.

---

## Complete Pin Mapping

| Component | Sensor Pin | Pico WH Pin | Breadboard Destination | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Pico WH** | `3V3(OUT)` | Pin 36 (Row 5, right) | Red `+` rail | **3.3 V rail only** |
| **Pico WH** | `GND` | Pin 38 (Row 3, right) | Blue `-` rail | Bridge left & right `-` rails if using both |
| **DHT22** | `VCC` / `+` | — | Red `+` rail (3.3 V) | Follow printed labels on your module |
| **DHT22** | `GND` / `-` | — | Blue `-` rail (GND) | Shared ground |
| **DHT22** | `DATA` / `OUT` | Pin 20 (`GP15`, Row 20, left) | Direct jumper to `GP15` | Bare 4-pin sensors need a 4.7–10 kΩ pull-up to 3.3 V |
| **AS5600** | `VCC` | — | Red `+` rail (3.3 V) | Keeps I2C lines at 3.3 V logic |
| **AS5600** | `GND` | — | Blue `-` rail (GND) | Shared ground |
| **AS5600** | `SDA` | Pin 1 (`GP0`, Row 1, left) | Direct jumper to `GP0` | I2C0 data |
| **AS5600** | `SCL` | Pin 2 (`GP1`, Row 2, left) | Direct jumper to `GP1` | I2C0 clock |
| **MQ-7 (Flying-Fish)** | `VCC` | Pin 40 (`VBUS`, Row 1, right) | Direct jumper to `VBUS` | **5 V heater supply** (do not put on the `+` rail) |
| **MQ-7 (Flying-Fish)** | `GND` | — | Blue `-` rail (GND) | Shared ground |
| **MQ-7 (Flying-Fish)** | `AO` | Pin 31 (`GP26`, Row 10, right) | Via 15 kΩ / 15 kΩ divider | **Never** wire `AO` directly to `GP26` |
| **MQ-7 (Flying-Fish)** | `DO` | — | Leave unconnected | Not used in this project |

---

## Step 1: Seat the Pico WH & Power Rails

1. Place the **Pico WH** straddling the breadboard's center trench so the **left pins sit in column `e`** and the **right pins sit in column `f`**, with the **micro-USB port at Row 1** (top edge).
   - **Left side (columns `a`–`d`):** Row 1 = `GP0` (Pin 1), Row 2 = `GP1` (Pin 2), Row 3 = `GND` (Pin 3), Row 20 = `GP15` (Pin 20).
   - **Right side (columns `g`–`j`):** Row 1 = `VBUS` (Pin 40), Row 3 = `GND` (Pin 38), Row 5 = `3V3(OUT)` (Pin 36), Row 10 = `GP26` (Pin 31).
   - *Verify:* Press gently until the headers sit flat, and confirm Row 1 is lined up with the USB end on both sides.
2. Run a jumper from **Row 5, right side (`3V3(OUT)`)** to the **right-side Red `+` rail**. This rail is strictly **3.3 V**.
3. Run a jumper from **Row 3, right side (`GND`)** to the **right-side Blue `-` rail**.
4. *(Optional, if using both sides of the breadboard):* Add a jumper linking the **left-side Blue `-` rail** to the **right-side Blue `-` rail**, and another linking **left-side Red `+`** to **right-side Red `+`**.
   - *Verify:* Note that some full-size (830-point) breadboards have a painted gap halfway down the `+` and `-` rails—keep all power/ground jumpers on the **same continuous segment** (or bridge the gap with short jumpers).

```text
   Left Rail              Pico WH (Rows 1-20)         Right Rail
   [-]   [+]                 [ micro-USB ]             [+]   [-]
    │     │   Row  1:  GP0  ──┐           ┌── VBUS      │     │
    │     │   Row  2:  GP1    │  RP2040   │             │     │
    │     │   Row  3:  GND    │           │── GND ──────┼─────┤
    │     │   Row  5:         │           │── 3V3(OUT) ─┘     │
    │     │   Row 10:         │           │── GP26 (from R1/R2)
    │     │   Row 20:  GP15 ──┘           │             │     │
    │     │                                             │     │
    │     │   Row 24:  (empty)     [MQ-7 AO]──[R1 15k]  │     │
    │     │   Row 28:  (empty)     [to GP26]──┬─[R1]    │     │
    │     │                                   └─[R2 15k]┴─────┘
```

---

## Step 2: Connect the DHT22 (Temperature & Humidity)

Use male-to-female jumpers (or seat the sensor directly on free rows below the Pico):

1. **`VCC` (or `+`)** → **Red `+` rail (3.3 V)**.
2. **`GND` (or `-`)** → **Blue `-` rail (GND)**.
3. **`DATA` (or `OUT`)** → **Row 20, left side (`GP15`, Pin 20)**.

> **3-pin module vs. bare 4-pin DHT22:** Most 3-pin breakout boards already include a pull-up resistor. If you have a **bare 4-pin DHT22**, add a **4.7 kΩ to 10 kΩ resistor** between the `DATA` row and the **3.3 V Red `+` rail**, and leave pin 3 (`NC`) unconnected. Check your sensor's printed labels before powering on, as pin order varies across boards.

- *Verify:* Confirm DHT22 power is on the **3.3 V `+` rail** (not `VBUS`) and the data wire lands on **Row 20 (`GP15`)**.

---

## Step 3: Connect the AS5600 (Magnetic Angle Sensor)

1. **`VCC`** → **Red `+` rail (3.3 V)** (check your board's markings if it has a `3V3`/`5V` jumper or pad; keeping it at 3.3 V keeps the I2C lines safe for the Pico WH).
2. **`GND`** → **Blue `-` rail (GND)**.
3. **`SDA`** → **Row 1, left side (`GP0`, Pin 1)**.
4. **`SCL`** → **Row 2, left side (`GP1`, Pin 2)**.
5. Leave **`OUT`** and **`GPO`** unconnected. **`DIR`** can be left unconnected for basic testing (or tied to `GND`/`3V3` if you need to reverse clockwise vs. counter-clockwise counting).

- *Verify:* `SDA` is on Row 1 (`GP0`) and `SCL` is on Row 2 (`GP1`)—swapping those two is the most common reason `i2c.scan()` returns `[]`. Place your **diametrically magnetized magnet** centered about **1–3 mm** above the AS5600 chip when testing.

---

## Step 4: Connect the MQ-7 Flying-Fish & Voltage Divider

Because the Flying-Fish module runs at **5 V**, its `AO` pin can output up to **5 V**—which exceeds the Pico WH's **3.3 V** ADC limit. Two equal **15 kΩ** resistors divide `AO` in half (`V_out = V_in × R2 / (R1 + R2) = V_in × 0.5`), keeping `GP26` at **≤ 2.5 V** (or roughly 2.5–2.6 V if USB runs slightly above 5 V).

```text
MQ-7 AO ────[ R1: 15 kΩ ]────┬────> Pico GP26 (Row 10, Pin 31)
                             │
                        [ R2: 15 kΩ ]
                             │
                        Blue [-] GND rail
```

### Power & Ground

1. **`MQ-7 VCC`** → **Row 1, right side (`VBUS`, Pin 40)** directly with a single jumper wire. Do **not** connect `VBUS` to the breadboard `+` rail.
2. **`MQ-7 GND`** → **Blue `-` rail (GND)** (same continuous rail as the Pico `GND`).
3. Leave **`MQ-7 DO`** unconnected.

### Divider Placement (Right Side, Columns `f`–`j`, Clear of Pico)

Use **Row 24** and **Row 28** on the **right side of the center trench**:

| Node | Breadboard Location | Exact Connections |
| :--- | :--- | :--- |
| **`Vin`** | **Row 24** (right side) | Wire from **`MQ-7 AO`** + **one leg of `R1` (15 kΩ)** |
| **`Vout`** | **Row 28** (right side) | **Other leg of `R1`** + **one leg of `R2` (15 kΩ)** + wire to **Pico `GP26` (Row 10, right)** |
| **`GND`** | **Right Blue `-` rail** | **Other leg of `R2`** (shared with `MQ-7 GND` and Pico `GND`) |

- Make sure `R1` and `R2` do **not** have both legs in the same numbered row (that shorts the resistor).
- Confirm **no wire runs directly from `MQ-7 AO` to `GP26`** or straight across from `AO` to `GND`—`GP26` connects only to the middle junction (**Row 28**).
- *Verify:* Row 24 holds **2 items** (`AO` wire + `R1`), Row 28 holds **3 items** (`R1` + `R2` + `GP26` wire), and the Blue `-` rail connects `R2`, `MQ-7 GND`, `DHT22 GND`, `AS5600 GND`, and Pico `GND`.

---

## Step 5: Pre-Power Checklist & Divider Sanity Check

Before plugging in USB, double-check:

- Only **`MQ-7 VCC`** goes to **`VBUS` (Row 1, right, 5 V)**.
- **`DHT22`** and **`AS5600`** are both on the **3.3 V Red `+` rail** (from `3V3(OUT)`, Row 5, right).
- No bare jumper or resistor leg bridges the Red `+` and Blue `-` rails.
- **`MQ-7 AO`** enters Row 24 (`R1`), **never** `GP26` directly.

### Optional Voltage Divider Sanity Check (Recommended First Time)

1. Before connecting `MQ-7 AO`, temporarily run a jumper from **Row 5 (`3V3(OUT)`)** into **Row 24** (`R1` input).
2. Plug in USB and run `src/sensor_test.py` in Thonny (`MQ7_DIVIDER_RATIO = 2.0`).
   - *Verify:* Output should show approximately **`GP26: 1.65 V`** (`Raw` around `32,768`, `AO: 3.30 V`). If it shows **`Raw: 65535` (`3.30 V`)**, unplug USB and re-check Row 24, Row 28, and the `R2` connection to `GND`.
3. Unplug USB, remove the test jumper from `3V3(OUT)`, and plug **`MQ-7 AO`** into **Row 24**. Plug USB back in and allow **1–3 minutes** for the MQ-7 heater to warm up (readings typically start high and drift downward).

---

## Enclosure Note

If mounting the MQ-7 and DHT22 inside the same weather enclosure (such as a Stevenson screen), separate them physically—place the **DHT22 near the bottom** and as far horizontally from the warm **MQ-7** as practical, ideally with a small baffle between them—so heater warmth does not skew temperature and humidity readings.
