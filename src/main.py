"""
Wi-Fi + ThingSpeak cloud logger for Raspberry Pi Pico WH Weather Station.

Hardware wiring (matches docs/wiring.md and src/sensor_test.py):
    - DHT22 (Temp/Humidity)   : DATA -> GP15, VCC -> 3V3(OUT), GND -> GND
    - AS5600 (Magnetic Angle) : SDA -> GP0, SCL -> GP1, VCC -> 3V3(OUT), GND -> GND
    - MQ-7 Flying-Fish (CO)   : AO -> 15k/15k divider -> GP26, VCC -> VBUS (5V), GND -> GND

ThingSpeak Field Mapping:
    - field1 : Temperature (C) from DHT22
    - field2 : Relative Humidity (%) from DHT22
    - field3 : Wind Direction / Angle (deg, 0.0-359.9) from AS5600
    - field4 : Reconstructed MQ-7 AO Voltage (V, 0.00-5.00)

"""

from machine import ADC, I2C, Pin
import dht
import gc
import network
import sys
import time

try:
    import urequests as requests
except ImportError:
    import requests

try:
    import secrets
except ImportError:
    print("ERROR: secrets.py not found!")
    print("Copy src/secrets.example.py to secrets.py on the Pico WH and fill in your credentials.")
    sys.exit(1)

# --- Pin & Hardware Configuration ---
DHT22_PIN = 15

I2C_ID = 0
I2C_SDA_PIN = 0
I2C_SCL_PIN = 1
I2C_FREQ = 100_000
AS5600_ADDR = 0x36

MQ7_ADC_PIN = 26
MQ7_DIVIDER_RATIO = 2.0  # Two equal 15 kOhm resistors halve the AO voltage
MQ7_SAMPLES = 8
ADC_REF_V = 3.3
ADC_MAX = 65535

# --- Network & Cloud Configuration ---
THINGSPEAK_URL = "https://api.thingspeak.com/update"
UPLOAD_INTERVAL_S = 20  # ThingSpeak free tier requires >= 15 seconds between updates
WIFI_TIMEOUT_S = 20
HTTP_TIMEOUT_S = 10

WIFI_STATUS_MESSAGES = {
    -1: "Connection failed",
    -2: "Wi-Fi network (SSID) not found",
    -3: "Wrong Wi-Fi password",
}


def init_led():
    """Initialize onboard Pico WH status LED if available."""
    try:
        led = Pin("LED", Pin.OUT)
        led.off()
        return led
    except Exception:
        return None


def blink_led(led, times=1, on_ms=80, off_ms=80):
    """Briefly blink the onboard LED for visual feedback."""
    if led is None:
        return
    for _ in range(times):
        led.on()
        time.sleep_ms(on_ms)
        led.off()
        time.sleep_ms(off_ms)


def validate_secrets():
    """Verify required credentials exist and are not left as placeholders."""
    ssid = getattr(secrets, "WIFI_SSID", "")
    password = getattr(secrets, "WIFI_PASSWORD", "")
    api_key = getattr(
        secrets,
        "THINGSPEAK_WRITE_API_KEY",
        getattr(secrets, "THINGSPEAK_API_KEY", ""),
    )

    if not ssid or ssid.lower().startswith("your_") or ssid.lower().startswith("your-"):
        raise ValueError("WIFI_SSID is missing or still set to a placeholder in secrets.py")
    if not api_key or api_key.lower().startswith("your_") or api_key.lower().startswith("your-"):
        raise ValueError(
            "THINGSPEAK_WRITE_API_KEY is missing or still set to a placeholder in secrets.py"
        )

    return ssid, password, api_key


def connect_wifi(wlan, ssid, password, led=None, timeout_s=WIFI_TIMEOUT_S):
    """Connect Pico WH to 2.4 GHz Wi-Fi with timeout and status logging."""
    wlan.active(True)
    # Disable CYW43439 power-saving mode for more reliable HTTP requests
    try:
        wlan.config(pm=0xA11140)
    except Exception:
        pass

    if wlan.isconnected():
        return True

    print(f"Wi-Fi  | Connecting to '{ssid}'...")
    try:
        wlan.disconnect()
    except Exception:
        pass

    wlan.connect(ssid, password)

    deadline = time.ticks_add(time.ticks_ms(), timeout_s * 1000)
    while time.ticks_diff(deadline, time.ticks_ms()) > 0:
        status = wlan.status()
        if wlan.isconnected() or status == 3:
            ip = wlan.ifconfig()[0]
            print(f"Wi-Fi  | Connected (IP: {ip})")
            blink_led(led, times=2, on_ms=100, off_ms=100)
            return True
        if status < 0:
            if led is not None:
                led.off()
            reason = WIFI_STATUS_MESSAGES.get(status, f"status={status}")
            print(f"Wi-Fi  | ERROR: {reason}")
            return False

        if led is not None:
            led.toggle()
        time.sleep_ms(500)

    if led is not None:
        led.off()
    print("Wi-Fi  | ERROR: Connection timed out")
    return False


def read_dht22(dht_sensor):
    """Read temperature (C) and humidity (%) from DHT22 with one retry."""
    last_err = None
    for attempt in range(2):
        try:
            dht_sensor.measure()
            temp_c = round(dht_sensor.temperature(), 1)
            hum = round(dht_sensor.humidity(), 1)
            return temp_c, hum, None
        except OSError as exc:
            last_err = exc
            if attempt == 0:
                time.sleep(2)
    return None, None, str(last_err)


def read_as5600(i2c_bus):
    """Read magnet status and 12-bit angle (0.0-359.9 deg) from AS5600."""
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
    degrees = round(raw_angle * 360.0 / 4096.0, 1)
    return raw_angle, degrees, mag_state


def read_mq7(adc_pin, samples=MQ7_SAMPLES):
    """Read averaged raw ADC value, GP26 voltage, and reconstructed MQ-7 AO voltage."""
    total = 0
    for _ in range(samples):
        total += adc_pin.read_u16()
        time.sleep_ms(10)

    raw_avg = total // samples
    v_pin = raw_avg * (ADC_REF_V / ADC_MAX)
    v_ao = v_pin * MQ7_DIVIDER_RATIO
    return raw_avg, round(v_pin, 2), round(v_ao, 2)


def post_to_thingspeak(api_key, fields, status_text):
    """Upload sensor fields to ThingSpeak and validate the returned entry ID."""
    payload = {"api_key": api_key}
    for key, value in fields.items():
        if value is not None:
            payload[key] = value
    if status_text:
        payload["status"] = status_text

    resp = None
    try:
        try:
            resp = requests.post(THINGSPEAK_URL, json=payload, timeout=HTTP_TIMEOUT_S)
        except TypeError:
            # Older MicroPython urequests builds do not accept a timeout argument
            resp = requests.post(THINGSPEAK_URL, json=payload)

        code = resp.status_code
        body = resp.text.strip()
        if code == 200 and body.isdigit() and int(body) > 0:
            print(f"Cloud  | ThingSpeak upload OK (Entry ID: {body})")
            return True

        print(f"Cloud  | ThingSpeak rejected update (HTTP {code}, body='{body}')")
        return False
    except Exception as exc:
        print(f"Cloud  | Upload error: {exc}")
        return False
    finally:
        if resp is not None:
            try:
                resp.close()
            except Exception:
                pass


def main():
    ssid, password, api_key = validate_secrets()

    led = init_led()
    dht22 = dht.DHT22(Pin(DHT22_PIN))
    i2c = I2C(I2C_ID, sda=Pin(I2C_SDA_PIN), scl=Pin(I2C_SCL_PIN), freq=I2C_FREQ)
    mq7 = ADC(Pin(MQ7_ADC_PIN))
    wlan = network.WLAN(network.STA_IF)

    print("=== Pico WH Weather Station Starting ===")
    devices = i2c.scan()
    print("I2C    | Devices found:", [hex(d) for d in devices])
    if AS5600_ADDR not in devices:
        print("I2C    | WARNING: AS5600 (0x36) not found on GP0/GP1!")

    connect_wifi(wlan, ssid, password, led=led)
    print(f"Loop   | Logging to ThingSpeak every {UPLOAD_INTERVAL_S} s")
    print("----------------------------------------")
    time.sleep(1)

    try:
        while True:
            cycle_start = time.ticks_ms()
            fields = {}
            issues = []

            # 1. DHT22 (Temperature & Humidity)
            temp_c, hum, dht_err = read_dht22(dht22)
            if dht_err is None:
                fields["field1"] = temp_c
                fields["field2"] = hum
                print(f"DHT22  | Temp: {temp_c:.1f} C | Humidity: {hum:.1f} %")
            else:
                issues.append("DHT22_ERR")
                print(f"DHT22  | ERROR: {dht_err}")

            # 2. AS5600 (Wind Direction / Magnetic Angle)
            try:
                raw_ang, deg, mag_state = read_as5600(i2c)
                if mag_state != "NO MAGNET":
                    fields["field3"] = deg
                if mag_state != "OK":
                    issues.append(f"MAG:{mag_state}")
                print(f"AS5600 | Raw: {raw_ang:4d} | Angle: {deg:6.1f} deg | Magnet: {mag_state}")
            except OSError as exc:
                issues.append("AS5600_ERR")
                print(f"AS5600 | ERROR: {exc}")

            # 3. MQ-7 (Carbon Monoxide Analog Voltage via 15k/15k Divider)
            try:
                raw_mq, v_pin, v_ao = read_mq7(mq7)
                fields["field4"] = v_ao
                fields["field5"] = raw_mq
                print(f"MQ-7   | Raw: {raw_mq:5d} | GP26: {v_pin:.2f} V | AO: {v_ao:.2f} V")
            except Exception as exc:
                issues.append("MQ7_ERR")
                print(f"MQ-7   | ERROR: {exc}")

            status_text = "; ".join(issues) if issues else "OK"

            # 4. Ensure Wi-Fi & Upload to ThingSpeak
            if fields:
                if not wlan.isconnected():
                    connect_wifi(wlan, ssid, password, led=led)
                if wlan.isconnected():
                    if post_to_thingspeak(api_key, fields, status_text):
                        blink_led(led, times=1, on_ms=60, off_ms=60)
                else:
                    print("Cloud  | Skipping upload (Wi-Fi offline)")
            else:
                print("Cloud  | Skipping upload (no valid sensor readings)")

            gc.collect()
            print("----------------------------------------")

            elapsed_ms = time.ticks_diff(time.ticks_ms(), cycle_start)
            remaining_ms = max(2000, UPLOAD_INTERVAL_S * 1000 - elapsed_ms)
            time.sleep_ms(remaining_ms)
    except KeyboardInterrupt:
        if led is not None:
            led.off()
        print("Weather station stopped.")


if __name__ == "__main__":
    main()
