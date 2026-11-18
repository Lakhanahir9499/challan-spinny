from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json, os, re, requests

URL = "https://api.spinny.com/v3/api/challan/pending/"

# Env var SPINNY_COOKIE ho to wo use hogi, warna ye default.
DEFAULT_COOKIE = "platform=mweb_android; csrftoken=jVm5nDVM9vOoTHuzOb2Y3zKScV79Oq3TC7qxWHwuOmTUCvRGAA72T4YIAX1c0HQ5; sessionid=sv4l7rfuarualycl8242sznzn52udbv1; hasDeliveredCar=false; varnishPrefixChallanNew=false"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Mobile Safari/537.36",
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "sec-ch-ua-platform": "\"Android\"",
    "x-tenant": "spinny",
    "sec-ch-ua": "\"Not;A=Brand\";v=\"8\", \"Chromium\";v=\"150\", \"Brave\";v=\"150\"",
    "content-type": "application/json",
    "sec-ch-ua-mobile": "?1",
    "platform": "mweb_android",
    "sec-gpc": "1",
    "accept-language": "en-US,en;q=0.6",
    "origin": "https://www.spinny.com",
    "sec-fetch-site": "same-site",
    "sec-fetch-mode": "cors",
    "sec-fetch-dest": "empty",
    "referer": "https://www.spinny.com/",
    "priority": "u=1, i",
}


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
            return self._send(200, {"status": "ok", "usage": "/?reg_no=GJ14X4555"})
        if not re.fullmatch(r"[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{1,4}", reg):
            return self._send(400, {"error": "invalid reg_no"})

        env_cookie = os.environ.get("SPINNY_COOKIE", "").strip()
        headers = dict(HEADERS)
        headers["Cookie"] = env_cookie or DEFAULT_COOKIE

        try:
            r = requests.get(URL, params={"reg_no": reg}, headers=headers, timeout=9)
        except requests.RequestException as e:
            return self._send(504, {"error": "upstream failed", "detail": str(e)})

        try:
            data = r.json()
        except ValueError:
            return self._send(502, {"error": "non-json response", "status": r.status_code,
                                    "preview": r.text[:200]})
        if r.status_code in (401, 403):
            data["_debug"] = {"cookie_source": "env" if env_cookie else "code"}
        return self._send(r.status_code, data)
