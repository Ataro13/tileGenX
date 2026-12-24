"""Static server that tells the browser not to cache, so edits show up on reload."""
import functools
import http.server
from pathlib import Path


class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


handler = functools.partial(NoCache, directory=str(Path(__file__).resolve().parent))
http.server.ThreadingHTTPServer(('0.0.0.0', 8081), handler).serve_forever()
