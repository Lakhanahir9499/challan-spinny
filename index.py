import json, os, re
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from flask import Flask, request, jsonify

app = Flask(__name__)
URL = "https://api.spinny.com/v3/api/challan/pending/"


@app.route("/")
def challan():
    key = os.environ.get("API_KEY")
    if key and request.args.get("key", "") != key:
        return jsonify(error="invalid key"), 401

    reg = request.args.get("reg_no", "").upper().strip()
    if not re.fullmatch(r"[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{1,4}", reg):
        return jsonify(error="invalid reg_no"), 400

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
            return jsonify(error="session expired, update SPINNY_COOKIE"), 502
        raw, status = e.read(), e.code
    except (URLError, TimeoutError) as e:
        return jsonify(error="upstream failed", detail=str(e)), 504

    try:
        return jsonify(json.loads(raw)), status
    except ValueError:
        return jsonify(error="non-json response", status=status), 502
