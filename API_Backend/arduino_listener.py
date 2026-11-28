import os
import re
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
            print(f"Listening on {port} at {baud_rate} baud. Posting to {api_url}", flush=True)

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
                uid = "".join(uid.split()).upper()
                if not uid:
                    continue
                if not re.fullmatch(r"[0-9A-F]+", uid):
                    print(f"Ignoring non-UID serial message: {line!r}", flush=True)
                    continue

                try:
                    response = requests.post(
                        api_url,
                        json={"uid": uid},
                        timeout=5,
                    )
                    response.raise_for_status()
                    print(f"Recorded UID: {uid} - {response.text}", flush=True)
                except RequestException as error:
                    detail = (
                        f" Response: {error.response.text}"
                        if error.response is not None
                        else ""
                    )
                    print(
                        f"Failed to record UID {uid}: {error}.{detail}",
                        file=sys.stderr,
                        flush=True,
                    )

    except SerialException as error:
        print(f"Could not read from the Arduino serial port: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Listener stopped.", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())