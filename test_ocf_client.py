# test_ocf_client.py
# ---------------------------------------------
# Simple CoAP test client for OCF virtual server
# Allows GET and POST to /binaryswitch, /a/light, /register etc.
# ---------------------------------------------

import asyncio
from aiocoap import *
import json

async def coap_get(uri):
    protocol = await Context.create_client_context()
    request = Message(code=GET, uri=uri)
    response = await protocol.request(request).response
    print(f"GET {uri} → {response.code}")
    print(response.payload.decode())

async def coap_post(uri, json_payload):
    protocol = await Context.create_client_context()
    payload = json.dumps(json_payload).encode('utf8')
    request = Message(code=POST, uri=uri, payload=payload, content_format=50)
    response = await protocol.request(request).response
    print(f"POST {uri} → {response.code}")
    print(response.payload.decode())

if __name__ == '__main__':
    print("Choose an action:")
    print("1. GET /binaryswitch")
    print("2. POST /binaryswitch {\"value\": true}")
    print("3. GET /a/light")
    print("4. POST /a/light {\"state\": true, \"power\": 50, \"name\": \"Test Lamp\"}")
    print("5. POST /register {\"device_id\": \"lamp1\", \"type\": \"oic.r.virtual\"}")

    choice = input("Enter choice (1-5): ").strip()
    
    if choice == "1":
        asyncio.run(coap_get("coap://localhost/binaryswitch"))
    elif choice == "2":
        asyncio.run(coap_post("coap://localhost/binaryswitch", {"value": True}))
    elif choice == "3":
        asyncio.run(coap_get("coap://localhost/a/light"))
    elif choice == "4":
        asyncio.run(coap_post("coap://localhost/a/light", {"state": True, "power": 50, "name": "Test Lamp"}))
    elif choice == "5":
        asyncio.run(coap_post("coap://localhost/register", {"device_id": "lamp1", "type": "oic.r.virtual"}))
    else:
        print("Invalid choice.")
