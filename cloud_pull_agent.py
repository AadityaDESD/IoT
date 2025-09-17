import requests
import json
from coapthon.client.helperclient import HelperClient

CLOUD_COMMAND_URL = "http://125.6.44.42:5001/commands/openwrt-001"
CLOUD_RESULT_URL = "http://125.6.44.42:5001/results/openwrt-001"
COAP_HOST = "127.0.0.1"
COAP_PORT = 5683

def send_coap_post(path, payload):
    try:
        client = HelperClient(server=(COAP_HOST, COAP_PORT))
        response = client.post(path.strip("/"), json.dumps(payload))
        client.stop()
        return {
            "status": str(response.code),
            "response": response.payload
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

def poll_and_execute():
    try:
        res = requests.get(CLOUD_COMMAND_URL, timeout=10)
        if res.status_code == 200 and res.text.strip() not in ["{}", "null", ""]:
            command = res.json()
            print(f"Received command: {command}")
            path = command.get("path")
            payload = command.get("payload", {})
            if path:
                result = send_coap_post(path, payload)
                print(f"Sending result: {result}")
                requests.post(CLOUD_RESULT_URL, json=result)
            else:
                print("Invalid command (no path)")
        else:
            print("No new command.")
    except Exception as e:
        print(f"Error polling or executing: {e}")

if __name__ == "__main__":
    import time
    while True:
        poll_and_execute()
        time.sleep(5)
