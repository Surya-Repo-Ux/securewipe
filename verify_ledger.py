import json
import hashlib
import os

LEDGER_FILE = "reports/blockchain_ledger.json"

def calculate_hash(block):
    """Calculates the SHA256 hash of a block, ensuring consistency."""
    # We must remove the 'hash' key from the block before hashing it
    block_copy = block.copy()
    block_copy.pop('hash', None)
    block_string = json.dumps(block_copy, sort_keys=True).encode()
    return hashlib.sha256(block_string).hexdigest()

def verify_chain():
    """
    Verifies the integrity of the blockchain ledger by checking two things:
    1. The 'previous_hash' of each block matches the 'hash' of the one before it.
    2. The 'hash' of each block is valid for its contents.
    """
    if not os.path.exists(LEDGER_FILE):
        print("Ledger file not found. Nothing to verify.")
        return True

    try:
        with open(LEDGER_FILE, "r") as f:
            chain = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error reading ledger file: {e}")
        return False

    if not chain:
        print("Ledger is empty. Verification passed.")
        return True

    # Check the first block (genesis block)
    previous_hash = "0"
    
    for i, block in enumerate(chain):
        block_index = block.get('index')
        print(f"Verifying Block {block_index}... ", end="")

        # 1. Check if the previous hash link is correct
        if block['previous_hash'] != previous_hash:
            print("FAILED!")
            print(f"  Error: Hash chain broken at Block {block_index}.")
            print(f"  Expected previous_hash: {previous_hash}")
            print(f"  Got previous_hash:      {block['previous_hash']}")
            return False

        # 2. Check if the block's own hash is valid
        recalculated_hash = calculate_hash(block)
        if block['hash'] != recalculated_hash:
            print("FAILED!")
            print(f"  Error: Block content may have been tampered with at Block {block_index}.")
            print(f"  Stored hash:     {block['hash']}")
            print(f"  Recalculated hash: {recalculated_hash}")
            return False
        
        print("OK")
        previous_hash = block['hash']

    print("\n✅ Ledger verification successful. The chain is intact and hashes are valid.")
    return True

if __name__ == "__main__":
    verify_chain()
