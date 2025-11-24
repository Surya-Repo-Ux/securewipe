import json
import hashlib
import time
import os
import qrcode
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

LEDGER_FILE = "reports/blockchain_ledger.json"

def get_chain():
    if not os.path.exists(LEDGER_FILE):
        return []
    with open(LEDGER_FILE, "r") as f:
        return json.load(f)

def save_chain(chain):
    with open(LEDGER_FILE, "w") as f:
        json.dump(chain, f, indent=4)

def calculate_hash(block):
    block_string = json.dumps(block, sort_keys=True).encode()
    return hashlib.sha256(block_string).hexdigest()

def add_block(data):
    chain = get_chain()
    previous_hash = chain[-1]['hash'] if chain else "0"
    block = {
        'index': len(chain) + 1,
        'timestamp': time.time(),
        'data': data,
        'previous_hash': previous_hash
    }
    block['hash'] = calculate_hash(block)
    chain.append(block)
    save_chain(chain)
    return block

def generate_certificate(device, method, is_simulation):
    cert_data = {
        "device_model": device.get("model", "N/A"),
        "device_size": device.get("size", "N/A"),
        "wipe_method": method,
        "wipe_status": "Success (Simulated)" if is_simulation else "Success (Live Wipe)",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    
    block = add_block(cert_data)
    cert_id = block['hash'][:16]
    json_path = f"certs/{cert_id}.json"
    pdf_path = f"certs/{cert_id}.pdf"

    # Ensure directories exist
    os.makedirs(os.path.dirname(json_path), exist_ok=True)

    with open(json_path, "w") as f:
        json.dump(block, f, indent=4)

    qr_img = qrcode.make(json.dumps(block, indent=4))
    qr_path = f"certs/{cert_id}.png"
    qr_img.save(qr_path)

    c = canvas.Canvas(pdf_path, pagesize=letter)
    width, height = letter
    c.drawString(72, height - 72, "Secure Wipe Certificate of Sanitization")
    c.line(72, height - 80, width - 72, height - 80)
    c.drawString(72, height - 110, f"Certificate ID (Block Hash): {cert_id}")
    y = height - 150
    for key, value in cert_data.items():
        c.drawString(90, y, f"{key.replace('_', ' ').title()}: {value}")
        y -= 20
    c.drawImage(qr_path, width - 220, height - 240, width=150, height=150)
    c.save()

    print(f"Certificate generated: {pdf_path}")
    return cert_id

