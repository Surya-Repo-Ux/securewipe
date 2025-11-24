# verify_server.py
from flask import Flask, jsonify, render_template_string
import json
import os

app = Flask(__name__)
LEDGER_FILE = "reports/blockchain_ledger.json"

HTML_TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>SecureWipe Ledger Verification</title>
    <style>
        body { font-family: sans-serif; background: #f4f4f9; margin: 2em; }
        .container { max-width: 900px; margin: auto; background: white; padding: 20px; border-radius: 8px; }
        h1 { color: #333; }
        .block { border: 1px solid #ddd; margin-bottom: 20px; padding: 15px; background: #fafafa; }
        pre { white-space: pre-wrap; word-wrap: break-word; background: #e9ecef; padding: 10px; border-radius: 4px; }
        .hash { font-weight: bold; color: #28a745; }
    </style>
</head>
<body>
    <div class="container">
        <h1>SecureWipe - Blockchain Ledger</h1>
        <p>This page displays the immutable record of all data sanitization events.</p>
        {% for block in chain %}
        <div class="block">
            <h3>Block #{{ block.index }}</h3>
            <pre>{{ block | tojson(indent=4) }}</pre>
        </div>
        {% endfor %}
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    try:
        with open(LEDGER_FILE, 'r') as f:
            chain = json.load(f)
        return render_template_string(HTML_TEMPLATE, chain=chain)
    except FileNotFoundError:
        return "<h1>Ledger file not found.</h1><p>Perform a wipe to create it.</p>", 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
