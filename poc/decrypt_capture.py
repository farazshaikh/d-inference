#!/usr/bin/env python3
"""
Decrypts a captured E2E-encrypted inference request using the stolen
X25519 private key.

Usage:
    python decrypt_capture.py <stolen_key.json> <captured_payload.json>

The captured_payload.json should have:
    {"ephemeral_public_key": "...", "ciphertext": "..."}

This is the exact format the coordinator sends in the encrypted_body
field of inference_request WebSocket messages.
"""

import base64
import json
import sys

from nacl.public import PrivateKey, PublicKey, Box


def main():
    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <stolen_key.json> <captured_payload.json>")
        sys.exit(1)

    with open(sys.argv[1]) as f:
        key_data = json.load(f)
    with open(sys.argv[2]) as f:
        payload = json.load(f)

    private_key_bytes = base64.b64decode(key_data["private_key"])
    ephemeral_pub_bytes = base64.b64decode(payload["ephemeral_public_key"])
    ciphertext = base64.b64decode(payload["ciphertext"])

    provider_key = PrivateKey(private_key_bytes)
    ephemeral_pub = PublicKey(ephemeral_pub_bytes)
    box = Box(provider_key, ephemeral_pub)

    plaintext = box.decrypt(ciphertext)
    body = json.loads(plaintext)

    print(json.dumps(body, indent=2))


if __name__ == "__main__":
    main()
