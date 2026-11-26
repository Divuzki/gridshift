from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from gridshift import json,simulate,week

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url=urlsplit(self.path)
        if url.path=='/':
            body=Path('index.html').read_bytes()
            mime='text/html'
        elif url.path=='/schedule':
            query=parse_qs(url.query)
            try:
                cap=int(query.get('cap',['7'])[0])
                delay=int(query.get('delay',['0'])[0])
                if not 0<=delay<=168 or not 1<=cap<=50:
                    raise ValueError
            except ValueError:
                self.send_error(400)
                return
            data=week()
            body=json.dumps(dict(jobs=data['jobs'],**simulate(data,cap,delay))).encode()
            mime='application/json'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.end_headers()
        self.wfile.write(body)
HTTPServer(('127.0.0.1',8080),Handler).serve_forever()

