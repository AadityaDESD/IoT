from coapthon.server.coap import CoAP
from coapthon.resources.resource import Resource
import json
import os
import uuid

STATE = {}  # Global state if needed
def get_status_state():
    return STATE

class OCFVirtualResource(Resource):
    def __init__(self, name, initial_state):
        super(OCFVirtualResource, self).__init__(name)
        self.payload = json.dumps(initial_state)
        self.name = "/" + name if not name.startswith("/") else name
        STATE[self.name] = initial_state

    def render_GET(self, request):
        return self

    def render_POST(self, request):
        try:
            incoming = json.loads(str(request.payload))
            current = json.loads(self.payload)
            current.update(incoming)
            self.payload = json.dumps(current)
            STATE[self.name] = current
            self.content_type = "application/json"
            self.max_age = 60
            return self
        except Exception as e:
            self.payload = json.dumps({"error": str(e)})
            return self

class AddDeviceResource(Resource):
    def __init__(self, server):
        super(AddDeviceResource, self).__init__('add')
        self.server = server

    def render_POST(self, request):
        print("📥 AddDeviceResource received a POST")
        try:
            data = json.loads(str(request.payload))
            dev_type = data.get("type")
            quantity = int(data.get("quantity", 1))
            if not dev_type or quantity < 1:
                return self._error("Invalid type or quantity")

            template_path = f"./templates/{dev_type}.json"
            if not os.path.exists(template_path):
                return self._error(f"Template not found: {template_path}")

            with open(template_path, "r") as f:
                template = json.load(f)

            base_path = template["base_path"]
            for i in range(1, quantity + 1):
                path = f"{base_path}/{i}"
                resource_name = path.strip("/")  # normalize path

                # Generate unique device ID (di) and name
                device_di = str(uuid.uuid4())
                device_name = f"{dev_type.capitalize()} {i}"

                # Start with core OCF metadata
                resource_properties = {
                    "di": device_di,
                    "name": device_name,
                    "rt": template["properties"].get("rt", [f"oic.r.{dev_type}"]),
                    "if": template["properties"].get("if", ["oic.if.a"]),
                    "owned": False,
                    "accountId": None
                }

                # Merge additional fields from template
                for k, v in template["properties"].items():
                    if k not in resource_properties:
                        resource_properties[k] = v

                # Register resource
                resource = OCFVirtualResource(resource_name, resource_properties)
                self.server.add_resource(resource_name + "/", resource)
                STATE["/" + resource_name] = resource_properties
                print(f"✅ Registered resource: /{resource_name}")

            self.payload = json.dumps({"status": "success", "created": quantity})
            return self

        except Exception as e:
            return self._error(str(e))

    def _error(self, msg):
        self.payload = json.dumps({"error": msg})
        return self

class ClaimDeviceResource(Resource):
    def __init__(self):
        super(ClaimDeviceResource, self).__init__('claim')

    def render_POST(self, request):
        try:
            data = json.loads(str(request.payload))
            path = data.get("path")
            account_id = data.get("accountId")

            if not path or not account_id:
                return self._error("Missing 'path' or 'accountId'")

            if path not in STATE:
                return self._error(f"Device '{path}' not found")

            if STATE[path].get("owned"):
                return self._error(f"Device '{path}' is already owned")

            STATE[path]["owned"] = True
            STATE[path]["accountId"] = account_id

            self.payload = json.dumps({
                "status": "claimed",
                "path": path,
                "accountId": account_id
            })
            self.content_type = "application/json"
            print(f"🔐 Claimed device: {path} for account: {account_id}")
            return self

        except Exception as e:
            return self._error(str(e))

    def _error(self, msg):
        self.payload = json.dumps({"error": msg})
        self.content_type = "application/json"
        return self

class StatusResource(Resource):
    def __init__(self):
        super(StatusResource, self).__init__('status')

    def render_GET(self, request):
        try:
            return self.init_response(get_status_state())
        except Exception as e:
            return self.init_response({"error": str(e)})

    def init_response(self, payload):
        return self.init_payload(json.dumps(payload))

    def init_payload(self, payload_str):
        response = Resource("status")
        response.payload = payload_str
        return response

class CoAPServer(CoAP):
    def __init__(self, host, port):
        super(CoAPServer, self).__init__((host, port))

        # Static example devices
        self.add_resource('light/1/', OCFVirtualResource("light/1", {
            "rt": ["oic.r.light"], "if": ["oic.if.a"], "value": False, "brightness": 0
        }))
        self.add_resource('switch/1/', OCFVirtualResource("switch/1", {
            "rt": ["oic.r.switch.binary"], "if": ["oic.if.a"], "value": False
        }))
        self.add_resource('fan/1/', OCFVirtualResource("fan/1", {
            "rt": ["oic.r.fan"], "if": ["oic.if.a"], "value": False, "speed": 0
        }))

        # Dynamic handlers
        self.add_resource('add/', AddDeviceResource(self))
        self.add_resource('claim/', ClaimDeviceResource())
        self.add_resource('status/', StatusResource())

if __name__ == '__main__':
    print("Starting CoAP IPv4-only server on 0.0.0.0:5683")
    server = CoAPServer("0.0.0.0", 5683)
    try:
        server.listen(10)
    except KeyboardInterrupt:
        print("Server Shutdown")
        server.close()
