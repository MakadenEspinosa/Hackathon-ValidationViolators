import os
import sys

import requests
import serial # type: ignore
from requests.exceptions import RequestException
from serial import SerialException

def main() -> int:
    port = os.getenv("ARDUINO_PORT")
    api_url = os.getenv("API_URL")
    baud_rate = int(os.getenv("ARDUINO_BAUD", "9600"))

    if not port or not api_url:
        print("Set ARDUINO_PORT and API_URL before running.", file=sys.stderr)
        return 1

    try:
        with serial.Serial(port, baud_rate, timeout=1) as arduino:
            print(f"Listening on {port} at {baud_rate} baud.")

            while True:
                line = arduino.readline()
                if not line:
                    continue

                try:
                    uid = line.decode("utf-8").strip()
                except UnicodeDecodeError as error:
                    print(f"Ignoring invalid serial data: {error}", file=sys.stderr)
                    continue

                if uid.lower().startswith("card uid:"):
                    uid = uid.split(":", maxsplit=1)[1]
                uid = "".join(uid.split()).lower()
                if not uid:
                    continue

                try:
                    response = requests.post(
                        api_url,
                        json={"uid": uid},
                        timeout=5,
                    )
                    response.raise_for_status()
                    print(f"Sent UID: {uid}")
                except RequestException as error:
                    print(f"Failed to send UID: {error}", file=sys.stderr)

    except SerialException as error:
        print(f"Could not read from the Arduino serial port: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())