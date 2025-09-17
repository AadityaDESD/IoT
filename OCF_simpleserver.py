import asyncio
from aiocoap import *
from aiocoap.resource import Resource, Site
import json
import signal

# Global resource state
state = {
    "/binaryswitch": {"value": False},
    "/a/light": {"state": False, "power": 0, "name": "Virtual Light"},
    "/virtual1": {"value": "Virtual1 is alive"},
    "/virtual2": {"value": "Virtual2 is alive"},
    "/virtual3": {"value": "Virtual3 reporting in"},
    "/virtual4": {"value": "Virtual4 is operational"},
    "/virtual5": {"value": "Virtual5 ready and running"},
    "/hello": {"message": "Hello, CoAP!"}
}

class VirtualResource(Resource):
    def __init__(self, path):
        super().__init__()
        self.path = path

    async def render_get(self, request):
        return Message(payload=json.dumps(state[self.path]).encode('utf8'), content_format=50)

    async def render_post(self, request):
        try:
            payload = json.loads(request.payload.decode('utf8'))
            if self.path == "/binaryswitch":
                if isinstance(payload.get("value"), bool):
                    state[self.path]["value"] = payload["value"]
                else:
                    return Message(code=BAD_REQUEST, payload=b"'value' must be boolean")
            elif self.path == "/a/light":
                for k in ["state", "power", "name"]:
                    if k in payload:
                        state[self.path][k] = payload[k]
            return Message(code=CHANGED, payload=json.dumps(state[self.path]).encode('utf8'))
        except Exception as e:
            return Message(code=BAD_REQUEST, payload=str(e).encode('utf8'))

class RegisterResource(Resource):
    async def render_post(self, request):
        try:
            data = json.loads(request.payload.decode('utf8'))
            device_id = data.get("device_id")
            dev_type = data.get("type")
            if not device_id:
                return Message(code=BAD_REQUEST, payload=b"Missing device_id")
            uri = f"/virtual/{device_id}"
            state[uri] = {"type": dev_type, "status": "created"}
            root.add_resource(uri.strip("/").split("/"), VirtualResource(uri))
            return Message(code=CHANGED, payload=json.dumps({"msg": f"{uri} registered"}).encode("utf8"))
        except Exception as e:
            return Message(code=BAD_REQUEST, payload=str(e).encode('utf8'))

async def main():
    global root
    root = Site()
    for path in state:
        root.add_resource(path.strip("/").split("/"), VirtualResource(path))
    root.add_resource(["register"], RegisterResource())

    await Context.create_server_context(root)
    print("OCF Virtual Device Server running...")
    loop = asyncio.get_running_loop()

    stop_event = asyncio.Event()
    def signal_handler():
        print("\nStopping server...")
        stop_event.set()

    loop.add_signal_handler(signal.SIGINT, signal_handler)
    await stop_event.wait()

if __name__ == '__main__':
    asyncio.run(main())
