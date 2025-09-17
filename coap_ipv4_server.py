from coapthon.server.coap import CoAP
from coapthon.resources.resource import Resource
import json

class OCFVirtualResource(Resource):
    def __init__(self, name, initial_state):
        super(OCFVirtualResource, self).__init__(name)
        self.payload = json.dumps(initial_state)

    def render_GET(self, request):
        return self

    def render_POST(self, request):
        try:
            incoming = json.loads(str(request.payload))
            current = json.loads(self.payload)
            current.update(incoming)
            self.payload = json.dumps(current)
            return self
        except Exception as e:
            self.payload = json.dumps({"error": str(e)})
            return self

class CoAPServer(CoAP):
    def __init__(self, host, port):
        super(CoAPServer, self).__init__((host, port))

        self.add_resource('light/1/', OCFVirtualResource("light/1", {
            "rt": ["oic.r.light"],
            "if": ["oic.if.a"],
            "value": False,
            "brightness": 0
        }))

        self.add_resource('switch/1/', OCFVirtualResource("switch/1", {
            "rt": ["oic.r.switch.binary"],
            "if": ["oic.if.a"],
            "value": False
        }))

        self.add_resource('fan/1/', OCFVirtualResource("fan/1", {
            "rt": ["oic.r.fan"],
            "if": ["oic.if.a"],
            "value": False,
            "speed": 0
        }))

if __name__ == '__main__':
    print("Starting CoAP IPv4-only server on 0.0.0.0:5683")
    server = CoAPServer("0.0.0.0", 5683)
    try:
        server.listen(10)
    except KeyboardInterrupt:
        print("Server Shutdown")
        server.close()
