from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import re

UPSTREAM = "http://slither.io"


class Server(SimpleHTTPRequestHandler):
    def do_HEAD(self):
        if self.path.startswith("/slither-proxy"):
            self.do_GET()
            return
        super().do_HEAD()

    def do_GET(self):
        if not self.path.startswith("/slither-proxy"):
            super().do_GET()
            return

        split = urlsplit(self.path)
        upstream_path = split.path.removeprefix("/slither-proxy") or "/"
        upstream_url = UPSTREAM + upstream_path
        if split.query:
            upstream_url += "?" + split.query

        try:
            request = Request(upstream_url, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(request, timeout=12) as response:
                data = response.read()
                content_type = response.headers.get("Content-Type", "application/octet-stream")

            if "text/html" in content_type:
                data = data.replace(b"http://slither.io", b"/slither-proxy")
                data = data.replace(b"https://slither.io", b"/slither-proxy")
                data = re.sub(
                    rb"([\"'])/(?!slither-proxy/)",
                    rb"\1/slither-proxy/",
                    data,
                )

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except Exception as error:
            message = ("Unable to load Slither.io: " + str(error)).encode()
            self.send_response(502)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(message)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 3000), Server).serve_forever()
