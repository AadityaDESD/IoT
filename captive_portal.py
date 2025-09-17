from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.parse

PORT = 8080

class CaptivePortalHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        # Serve simple HTML form for email input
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
        
        # Decode form data safely
        data = urllib.parse.parse_qs(post_data.decode('utf-8', errors='ignore'))
        email = data.get('email', [''])[0]

        # Log email and client IP
        print(f"Email submitted: {email} from {self.client_address[0]}")
        with open("/root/email_submissions.log", "a") as f:
            f.write(f"{self.client_address[0]} submitted email: {email}\n")

        # Respond with thank you page
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        response = '''
        <html><body>
        <h2>Thank you!</h2>
        <p>Your request has been received. You can now access the internet.</p>
        </body></html>
        '''
        self.wfile.write(response.encode('utf-8'))

def run():
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, CaptivePortalHandler)
    print(f"Starting captive portal on port {PORT}...")
    httpd.serve_forever()

if __name__ == '__main__':
    run()
