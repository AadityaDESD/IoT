from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.parse
import requests

PORT = 8080
ROUTER_ID = "openwrt-korea-001"
CLOUD_URL = "http://114.110.160.71:5000/api/authenticate"

class CaptivePortalHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        html = '''
        <html><body>
        <h2>Wi-Fi Login</h2>
        <form method="POST" action="/">
          <input type="email" name="email" placeholder="Enter your email" required />
          <button type="submit">Request Wi-Fi Connection</button>
        </form>
        </body></html>
        '''
        self.wfile.write(html.encode('utf-8'))

    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = urllib.parse.parse_qs(post_data.decode('utf-8', errors='ignore'))
        email = data.get('email', [''])[0]

        client_ip = self.client_address[0]
        mac_address = self.get_mac_from_leases(client_ip)

        payload = {
            "router_id": ROUTER_ID,
            "user_email": email,
            "device_mac": mac_address
        }

        try:
            response = requests.post(CLOUD_URL, json=payload, timeout=5)
            print(f"[Cloud] Sent {email} / {mac_address} → Status: {response.status_code}")
        except Exception as e:
            print(f"[Error] Failed to contact cloud: {e}")

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        response = '''
        <html><body>
        <h2>Thank you!</h2>
        <p>Your request has been sent to the cloud. You should now have internet access.</p>
        </body></html>
        '''
        self.wfile.write(response.encode('utf-8'))

    def get_mac_from_leases(self, client_ip):
        try:
            with open("/tmp/dhcp.leases", "r") as lease_file:
                for line in lease_file:
                    parts = line.strip().split()
                    if len(parts) >= 3 and parts[2] == client_ip:
                        return parts[1]
        except Exception as e:
            print(f"[Warning] Could not read DHCP leases: {e}")
        return "AA:BB:CC:DD:EE:FF"  # fallback dummy MAC

def run():
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, CaptivePortalHandler)
    print(f"Starting captive portal on port {PORT}...")
    httpd.serve_forever()

if __name__ == '__main__':
    run()
