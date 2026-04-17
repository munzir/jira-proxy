"""
Jira CORS Proxy — deploy to Render (free tier) or run locally.

LOCAL:   python jira_proxy.py
CLOUD:   Render auto-detects the PORT env var.

The proxy forwards requests to the Jira domain specified in the
X-Jira-Domain header. Credentials (Authorization header) pass
through without being stored.
"""

import os
import requests
from flask import Flask, request, Response
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # Allow all origins — credentials stay in the browser


@app.route("/jira/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
def proxy(path):
    domain = request.headers.get("X-Jira-Domain", "").rstrip("/")
    if not domain:
        return Response("Missing X-Jira-Domain header", status=400)

    url = f"{domain}/{path}"
    if request.query_string:
        url += f"?{request.query_string.decode()}"

    headers = {}
    if request.headers.get("Authorization"):
        headers["Authorization"] = request.headers["Authorization"]
    if request.headers.get("Content-Type"):
        headers["Content-Type"] = request.headers["Content-Type"]
    headers["Accept"] = request.headers.get("Accept", "application/json")

    try:
        resp = requests.request(
            method=request.method,
            url=url,
            headers=headers,
            data=request.get_data(),
            timeout=30,
        )
    except requests.exceptions.RequestException as e:
        return Response(f"Proxy error: {e}", status=502)

    excluded = {"content-encoding", "transfer-encoding", "connection"}
    response_headers = {
        k: v for k, v in resp.headers.items() if k.lower() not in excluded
    }

    return Response(resp.content, status=resp.status_code, headers=response_headers)


@app.route("/health")
def health():
    return "ok"


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    host = os.environ.get("HOST", "127.0.0.1")
    print(f"Jira proxy listening on {host}:{port}")
    app.run(host=host, port=port, debug=False)
