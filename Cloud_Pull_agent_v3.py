import requests
import json
import sys
import time
from coapthon.client.helperclient import HelperClient

sys.path.insert(0, "/root/cloud")
import coap_ipv4_server

print("📂 Loaded from:", coap_ipv4_server.__file__)

# Configuration
CLOUD_COMMAND_URL = "http://125.6.44.42:5001/commands/openwrt-001"
CLOUD_RESULT_URL = "http://125.6.44.42:5001/results/openwrt-001"
CLOUD_STATUS_URL = "http://125.6.44.42:5001/update_status"
COAP_HOST = "127.0.0.1"
COAP_PORT = 5683
ROUTER_ID = "openwrt-001"

def send_coap_post(path, payload):
    try:
        client = HelperClient(server=(COAP_HOST, COAP_PORT))
        response = client.post(path.strip("/"), json.dumps(payload))
        client.stop()
        return {
            "status": str(response.code),
            "response": response.payload.decode() if response.payload else None
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

def push_status(router_id):
    try:
        client = HelperClient(server=(COAP_HOST, COAP_PORT))
        response = client.get("status", timeout=5)
        client.stop()

        if response is None:
            print("❌ No response from /status resource.")
            return

        state = json.loads(response.payload)
        print("📡 DEBUG — STATE keys:", list(state.keys()))
        print(f"📡 Fetched live state: {json.dumps(state, indent=2)}")

        payload = {
            "router_id": router_id,
            "resources": state
        }
        res = requests.post(CLOUD_STATUS_URL, json=payload, timeout=5)
        if res.status_code == 200:
            print("✅ Status pushed to cloud.")
        else:
            print(f"❌ Failed to push status: {res.status_code}")
    except Exception as e:
        print(f"❌ CoAP status fetch error: {e}")

def poll_and_execute():
    try:
        res = requests.get(CLOUD_COMMAND_URL, timeout=10)
        if res.status_code == 200 and res.text.strip() not in ["{}", "null", ""]:
            command = res.json()
            print(f"📥 Received command: {command}")
            path = command.get("path")
            payload = command.get("payload", {})

            if not path:
                print("⚠️ Invalid command — missing 'path'")
                return

            result = send_coap_post(path, payload)
            print(f"📤 Sending result: {result}")
            requests.post(CLOUD_RESULT_URL, json=result)

            # Push latest state
            time.sleep(0.5)
            push_status(ROUTER_ID)
        else:
            print("📭 No new command.")
    except Exception as e:
        print(f"❌ Error polling or executing: {e}")

if __name__ == "__main__":
    print("🚀 Cloud Pull Agent started.")
    while True:
        poll_and_execute()
        time.sleep(5)
