from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import json, os, re

URL = "https://api.spinny.com/v3/api/challan/pending/"


class handler(BaseHTTPRequestHandler):
    def _send(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)

        api_key = os.environ.get("API_KEY")
        if api_key and q.get("key", [""])[0] != api_key:
            return self._send(401, {"error": "invalid key"})

        reg = q.get("reg_no", [""])[0].upper().strip()
        if not reg:
            return self._send(200, {"status": "ok", "usage": "/?reg_no=GJ14X4555&key=SECRET"})
        if not re.fullmatch(r"[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{1,4}", reg):
            return self._send(400, {"error": "invalid reg_no"})

        headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Mobile Safari/537.36",
            "x-tenant": "spinny",
            "platform": "mweb_android",
            "content-type": "application/json",
            "origin": "https://www.spinny.com",
            "referer": "https://www.spinny.com/",
            "accept-language": "en-US,en;q=0.6",
        }
        cookie = os.environ.get("SPINNY_COOKIE", "")
        if cookie:
            headers["Cookie"] = cookie

        req = Request(f"{URL}?{urlencode({'reg_no': reg})}", headers=headers)
        try:
            with urlopen(req, timeout=9) as r:
                raw, status = r.read(), r.status
        except HTTPError as e:
            raw, status = e.read(), e.code
        except (URLError, TimeoutError) as e:
            return self._send(504, {"error": "upstream failed", "detail": str(e)})

        try:
            data = json.loads(raw)
        except ValueError:
            return self._send(502, {"error": "non-json response", "status": status,
                                    "preview": raw[:200].decode(errors="ignore")})
        if status in (401, 403):
            return self._send(502, {"error": "spinny rejected request, update SPINNY_COOKIE", "upstream": data})
        return self._send(status, data)
