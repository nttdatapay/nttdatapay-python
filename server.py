from http.server import BaseHTTPRequestHandler, HTTPServer
from response import handle_response
from nttdata_payment import landing_page

PORT = 8001

class MyHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/":
            self.respond(landing_page())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/response":
            handle_response(self)
        else:
            self.send_error(404)

    def respond(self, html):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())


if __name__ == "__main__":
    print(f"Running on http://127.0.0.1:{PORT}")
    HTTPServer(("127.0.0.1", PORT), MyHandler).serve_forever()