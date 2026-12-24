import functools, http.server, os
class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()
    def log_message(self, *args): pass
root = os.path.dirname(os.path.abspath(__file__))
http.server.ThreadingHTTPServer(('0.0.0.0', 8083), functools.partial(Handler, directory=root)).serve_forever()
