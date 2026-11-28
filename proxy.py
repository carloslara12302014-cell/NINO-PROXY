import argparse
import ipaddress
import select
import socket
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler as UpstreamProxyHandler


HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "proxy-connection",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
}


def is_private_ip(host):
    try:
        address = ipaddress.ip_address(host)
        return address.is_private or address.is_loopback or address.is_link_local
    except ValueError:
        return False


def resolve_public_destination(host, port):
    addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not addresses:
        raise OSError("Destination did not resolve")
    if any(is_private_ip(address[4][0]) for address in addresses):
        raise ValueError("Private and loopback destinations are blocked")


class ProxyHandler(BaseHTTPRequestHandler):
    server_version = "SimplePythonProxy/1.0"

    def do_CONNECT(self):
        host, port_text = self.path.rsplit(":", 1)
        port = int(port_text)
        resolve_public_destination(host, port)

        upstream = socket.create_connection((host, port), timeout=15)
        upstream.setblocking(False)
        self.connection.setblocking(False)
        self.send_response(200, "Connection established")
        self.end_headers()

        sockets = [self.connection, upstream]
        while True:
            readable, _, exceptional = select.select(sockets, [], sockets, 30)
            if exceptional:
                break
            if not readable:
                continue
            for source in readable:
                try:
                    data = source.recv(65536)
                except (BlockingIOError, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                    continue
                if not data:
                    return
                destination = upstream if source is self.connection else self.connection
                destination.sendall(data)

    def _proxy(self):
        try:
            url = urlsplit(self.path)
            if not url.scheme or not url.hostname:
                self.send_error(400, "Absolute URL required")
                return

            port = url.port or (443 if url.scheme == "https" else 80)
            resolve_public_destination(url.hostname, port)

            headers = {}
            for name, value in self.headers.items():
                if name.lower() not in HOP_BY_HOP_HEADERS:
                    headers[name] = value

            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length else None
            request = Request(self.path, data=body, headers=headers, method=self.command)
            opener = build_opener(UpstreamProxyHandler({}))
            with opener.open(request, timeout=15) as response:
                self.send_response(response.status)
                for name, value in response.headers.items():
                    if name.lower() not in HOP_BY_HOP_HEADERS:
                        self.send_header(name, value)
                self.end_headers()
                while chunk := response.read(65536):
                    self.wfile.write(chunk)
        except (OSError, ValueError) as error:
            self.send_error(502, str(error))
        finally:
            if hasattr(self, "connection"):
                self.connection.shutdown(socket.SHUT_RDWR)
                self.connection.close()

    do_GET = _proxy
    do_HEAD = _proxy
    do_POST = _proxy
    do_PUT = _proxy
    do_PATCH = _proxy
    do_DELETE = _proxy
    do_OPTIONS = _proxy

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args))


def main():
    parser = argparse.ArgumentParser(description="Small public-HTTP forward proxy")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), ProxyHandler)
    print("Proxy listening on http://%s:%d" % (args.host, args.port))
    server.serve_forever()


if __name__ == "__main__":
    main()
