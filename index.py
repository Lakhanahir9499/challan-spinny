import json, os, re
from urllib.parse import parse_qs, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

URL = "https://api.spinny.com/v3/api/challan/pending/"


def respond(start_response, code, data):
    body = json.dumps(data).encode()
    start_response(f"{code} OK", [
        ("Content-Type", "application/json"),
        ("Access-Control-Allow-Origin", "*"),
        ("Content-Length", str(len(body))),
    ])
    return [body]


def app(environ, start_response):
    q = parse_qs(environ.get("QUERY_STRING", ""))

    key = os.environ.get("API_KEY")
    if key and q.get("key", [""])[0] != key:
        return respond(start_response, 401, {"error": "invalid key"})

    reg = q.get("reg_no", [""])[0].upper().strip()
    if not re.fullmatch(r"[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{1,4}", reg):
        return respond(start_response, 400, {"error": "invalid reg_no"})

    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Mobile Safari/537.36",
        "x-tenant": "spinny",
        "platform": "mweb_android",
        "content-type": "application/json",
        "origin": "https://www.spinny.com",
        "referer": "https://www.spinny.com/",
        "accept-language": "en-US,en;q=0.6",
        "Cookie": os.environ.get("SPINNY_COOKIE", ""),
    }

    req = Request(f"{URL}?{urlencode({'reg_no': reg})}", headers=headers)
    try:
        with urlopen(req, timeout=9) as r:
            raw, status = r.read(), r.status
    except HTTPError as e:
        if e.code in (401, 403):
            return respond(start_response, 502, {"error": "session expired, update SPINNY_COOKIE"})
        raw, status = e.read(), e.code
    except (URLError, TimeoutError) as e:
        return respond(start_response, 504, {"error": "upstream failed", "detail": str(e)})

    try:
        return respond(start_response, status, json.loads(raw))
    except ValueError:
        return respond(start_response, 502, {"error": "non-json response", "status": status})
