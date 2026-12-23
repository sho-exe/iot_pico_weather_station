"""Combined MicroPython hardware test for Raspberry Pi Pico WH.

Sensors:
    - DHT22 (Temp/Humidity)   : DATA -> GP15, VCC -> 3V3(OUT), GND -> GND
    - AS5600 (Magnetic Angle) : SDA -> GP0, SCL -> GP1, VCC -> 3V3(OUT), GND -> GND
    - MQ-7 Flying-Fish (CO)   : AO -> 15k/15k divider -> GP26, VCC -> VBUS (5V), GND -> GND
"""

from machine import ADC, I2C, Pin
import dht
import time

# --- Pin & Hardware Configuration ---
DHT22_PIN = 15

I2C_ID = 0
I2C_SDA_PIN = 0
I2C_SCL_PIN = 1
I2C_FREQ = 100_000
AS5600_ADDR = 0x36

MQ7_ADC_PIN = 26
MQ7_DIVIDER_RATIO = 2.0  # Two equal 15 kOhm resistors halve the AO voltage
ADC_REF_V = 3.3
ADC_MAX = 65535

READ_INTERVAL_S = 2  # DHT22 requires ~2 seconds between reads


def read_as5600(i2c_bus):
    """Read magnet status and 12-bit raw angle (0-4095) from AS5600."""
    # Status register (0x0B): MD (bit 5), ML (bit 4), MH (bit 3)
    status = i2c_bus.readfrom_mem(AS5600_ADDR, 0x0B, 1)[0]
    mag_detected = bool(status & 0x20)
    mag_weak = bool(status & 0x10)
    mag_strong = bool(status & 0x08)

    if not mag_detected:
        mag_state = "NO MAGNET"
    elif mag_strong:
        mag_state = "TOO STRONG"
    elif mag_weak:
        mag_state = "TOO WEAK"
    else:
        mag_state = "OK"

    # Raw angle registers: 0x0C (high byte bits 3:0), 0x0D (low byte)
    data = i2c_bus.readfrom_mem(AS5600_ADDR, 0x0C, 2)
    raw_angle = ((data[0] & 0x0F) << 8) | data[1]
    degrees = raw_angle * 360.0 / 4096.0
    return raw_angle, degrees, mag_state


def read_mq7(adc_pin):
    """Read raw ADC value, GP26 pin voltage, and reconstructed MQ-7 AO voltage."""
    raw = adc_pin.read_u16()
    v_pin = raw * (ADC_REF_V / ADC_MAX)
    v_ao = v_pin * MQ7_DIVIDER_RATIO
    return raw, v_pin, v_ao


def main():
    dht22 = dht.DHT22(Pin(DHT22_PIN))
    i2c = I2C(I2C_ID, sda=Pin(I2C_SDA_PIN), scl=Pin(I2C_SCL_PIN), freq=I2C_FREQ)
    mq7 = ADC(Pin(MQ7_ADC_PIN))

    print("=== Combined Sensor Test Starting ===")
    devices = i2c.scan()
    print("I2C devices found:", [hex(d) for d in devices])
    if AS5600_ADDR not in devices:
        print("WARNING: AS5600 (0x36) not found on GP0/GP1!")
    print("-------------------------------------")
    time.sleep(1)

    try:
        while True:
            # 1. DHT22
            try:
                dht22.measure()
                temp_c = dht22.temperature()
                hum = dht22.humidity()
                dht_line = f"DHT22  | Temp: {temp_c:.1f} C | Humidity: {hum:.1f} %"
            except OSError as exc:
                dht_line = f"DHT22  | ERROR: {exc}"

            # 2. AS5600
            try:
                raw_ang, deg, mag_state = read_as5600(i2c)
                as_line = (
                    f"AS5600 | Raw: {raw_ang:4d} | Angle: {deg:6.1f} deg | Magnet: {mag_state}"
                )
            except OSError as exc:
                as_line = f"AS5600 | ERROR: {exc}"

            # 3. MQ-7
            raw_mq, v_pin, v_ao = read_mq7(mq7)
            mq_line = f"MQ-7   | Raw: {raw_mq:5d} | GP26: {v_pin:.2f} V | AO: {v_ao:.2f} V"

            print(dht_line)
            print(as_line)
            print(mq_line)
            print("-------------------------------------")

            time.sleep(READ_INTERVAL_S)
    except KeyboardInterrupt:
        print("Test stopped.")


if __name__ == "__main__":
    main()
