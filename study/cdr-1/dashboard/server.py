"""Loopback, read-only scoreboard. No request can invoke a model or expose raw code."""
import argparse,json,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/"frozen"))
from analysis import summarize

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=self.path.partition("?")[0]
        if path=="/":
            body=(BASE/"dashboard/index.html").read_bytes()
            mime="text/html; charset=utf-8"
        elif path=="/api/status":
            out=BASE/"evidence/live.json"
            body=out.read_bytes() if out.is_file() else json.dumps(summarize([],phase="WAITING")).encode()
            mime="application/json"
        elif path=="/favicon.ico":
            self.send_response(204);self.end_headers();return
        else:
            self.send_error(404);return
        self.send_response(200)
        self.send_header("Content-Type",mime)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError): pass
    def log_message(self,*args): pass

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8941);a=p.parse_args()
    ThreadingHTTPServer(("127.0.0.1",a.port),Handler).serve_forever()
