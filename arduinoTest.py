import serial
import requests
import time

# ── Config ──────────────────────────────────────────
COM_PORT   = "COM12"
BAUD_RATE  = 9600
URL        = "https://paver-limit-gladly.ngrok-free.dev/api/location/"
PAYLOAD    = {
    "bus_id": "86552",
    "lat":    "9.0249",
    "lon":    "38.7469",
    "speed":  "25.5"
}
INTERVAL   = 5  # seconds between requests
# ────────────────────────────────────────────────────

def fetch_bus_data():
    try:
        response = requests.post(URL, data=PAYLOAD, timeout=10)
        return response.text.strip()
    except requests.exceptions.ConnectionError:
        return '{"err":"no_internet"}'
    except requests.exceptions.Timeout:
        return '{"err":"timeout"}'
    except Exception as e:
        return f'{{"err":"{str(e)}"}}'

def main():
    print(f"Opening {COM_PORT} at {BAUD_RATE} baud...")

    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=2)
        time.sleep(2)  # wait for Arduino to reset after serial connect
        print(f"Connected to {COM_PORT}")
        print("Close Arduino Serial Monitor if open!")
        print("─" * 40)

    except serial.SerialException as e:
        print(f"ERROR: Could not open {COM_PORT} → {e}")
        print("Is Arduino IDE Serial Monitor open? Close it first.")
        return

    try:
        while True:
            # 1. Fetch from Django
            json_str = fetch_bus_data()
            print(f"Sending → {json_str}")

            # 2. Send to Arduino over serial
            ser.write((json_str + "\n").encode("utf-8"))

            # 3. Read anything Arduino sends back (optional)
            time.sleep(1)
            while ser.in_waiting:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if line:
                    print(f"Arduino → {line}")

            print(f"Waiting {INTERVAL}s...")
            print("─" * 40)
            time.sleep(INTERVAL)

    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        ser.close()
        print(f"{COM_PORT} closed.")

if __name__ == "__main__":
    main()