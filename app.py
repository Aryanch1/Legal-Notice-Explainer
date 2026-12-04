#!/usr/bin/env python3
"""
Legal Notice Explainer - web API.

Run:
    pip install flask
    python app.py

Then:
    POST /explain   with JSON body {"text": "...the notice text..."}
    GET  /health    returns {"status": "ok"}

This tool explains documents in plain words only. It is not legal advice.
"""

from flask import Flask, jsonify, request

from explain_legal import explain

app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/explain")
def explain_route():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    result = explain(text)
    status = 400 if "error" in result else 200
    return jsonify(result), status


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
