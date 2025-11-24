from flask import Flask, jsonify, render_template_string, abort
import json
import os
import hashlib

app = Flask(__name__)
LEDGER_FILE = "reports/blockchain_ledger.json"

HTML_TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>SecureWipe Ledger Verification</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background-color: #f8f9fa; margin: 2em; color: #343a40; }
        .container { max-width: 960px; margin: auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        h1, h2 { color: #0056b3; border-bottom: 2px solid #dee2e6; padding-bottom: 10px; }
        .block { border: 1px solid #ced4da; margin-bottom: 20px; padding: 20px; border-radius: 6px; background: #fff; }
        pre { white-space: pre-wrap; word-wrap: break-word; background: #e9ecef; padding: 15px; border-radius: 4px; border: 1px solid #ced4da; }
        .hash { font-weight: bold; color: #28a745; }
        .prev-hash { color: #dc3545; }
        .status { padding: 5px 10px; border-radius: 4px; color: white; font-weight: bold; }
        .status-ok { background-color: #28a745; }
        .status-fail { background-color: #dc3545; }
    </style>
</head>
<body>
    <div class="container">
        <h1>SecureWipe - Public Blockchain Ledger</h1>
        <h2>Ledger Integrity Status: <span class="status {{ 'status-ok' if integrity_ok else 'status-fail' }}">{{ 'VALID' if integrity_ok else 'INVALID - CHAIN TAMPERED' }}</span></h2>
        <p>This page displays the immutable record of all data sanitization events. Each block's hash is cryptographically linked to the previous one.</p>
        {% for block in chain %}
        <div class="block">
            <h3>Block #{{ block.index }}</h3>
            <pre>
Timestamp:     {{ block.timestamp }}
Data:
    Device Model: {{ block.data.device_model }}
    Device Size:  {{ block.data.device_size }}
    Wipe Method:  {{ block.data.wipe_method }}
    Wipe Status:  {{ block.data.wipe_status }}
<span class="prev-hash">Previous Hash: {{ block.previous_hash }}</span>
<span class="hash">Stored Hash:   {{ block.hash }}</span>
            </pre>
        </div>
        {% endfor %}
    </div>
</body>
</html>
"""

def calculate_hash(block):
    """Calculates the SHA256 hash of a block, ensuring consistency."""
    block_copy = block.copy()
    block_copy.pop('hash', None) # Remove the existing hash to recalculate
    block_string = json.dumps(block_copy, sort_keys=True).encode()
    return hashlib.sha256(block_string).hexdigest()

def verify_chain_integrity(chain):
    """Verifies the integrity of the entire blockchain ledger."""
    previous_hash = "0"
    for block in chain:
        if block['previous_hash'] != previous_hash:
            return False # Chain is broken
        
        # Verify the hash of the current block
        if calculate_hash(block) != block['hash']:
            return False # Block has been tampered with
        
        previous_hash = block['hash']
    return True

@app.route('/')
def index():
    try:
        with open(LEDGER_FILE, 'r') as f:
            chain = json.load(f)
        
        is_valid = verify_chain_integrity(chain)
        return render_template_string(HTML_TEMPLATE, chain=chain, integrity_ok=is_valid)
    except FileNotFoundError:
        return "<h1>Ledger file not found.</h1><p>Perform a wipe to create the first block.</p>", 404
    except json.JSONDecodeError:
        return "<h1>Error: Ledger file is corrupted.</h1>", 500

if __name__ == '__main__':
    # Makes the server accessible on your local network. Use '0.0.0.0'.
    app.run(host='0.0.0.0', port=5000)
