#!/usr/bin/env python3
"""
WebSocket tap — sits between the provider and coordinator,
logging all messages in both directions. The provider connects to us,
and we relay to the real coordinator.

Captures encrypted_body payloads to a file for offline decryption.

Usage:
    python ws_tap.py --listen-port 9998 --coordinator ws://localhost:9999/ws/provider
"""

import argparse
import asyncio
import json
import os
import time

import websockets


CAPTURE_DIR = os.environ.get("CAPTURE_DIR", "/tmp/d-inference-poc/poc/captures")


async def tap(listen_port: int, coordinator_url: str):
    os.makedirs(CAPTURE_DIR, exist_ok=True)
    capture_count = 0

    async def handle_provider(provider_ws):
        nonlocal capture_count
        print(f"[TAP] Provider connected from {provider_ws.remote_address}", flush=True)

        async with websockets.connect(coordinator_url, ping_interval=20, ping_timeout=60, max_size=2**24) as coord_ws:
            print(f"[TAP] Connected to coordinator: {coordinator_url}", flush=True)

            async def provider_to_coordinator():
                async for msg in provider_ws:
                    try:
                        data = json.loads(msg)
                        msg_type = data.get("type", "unknown")
                        print(f"[TAP] Provider → Coordinator: {msg_type}", flush=True)
                    except Exception:
                        print(f"[TAP] Provider → Coordinator: (binary/unparseable)", flush=True)
                    await coord_ws.send(msg)

            async def coordinator_to_provider():
                nonlocal capture_count
                async for msg in coord_ws:
                    try:
                        data = json.loads(msg)
                        msg_type = data.get("type", "unknown")
                        print(f"[TAP] Coordinator → Provider: {msg_type}", flush=True)

                        if "encrypted_body" in data and data["encrypted_body"]:
                            capture_count += 1
                            capture_file = os.path.join(CAPTURE_DIR, f"capture_{capture_count}.json")
                            with open(capture_file, "w") as f:
                                json.dump({
                                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                    "request_id": data.get("request_id", ""),
                                    "type": msg_type,
                                    "encrypted_body": data["encrypted_body"],
                                }, f, indent=2)
                            print(f"[TAP] *** CAPTURED encrypted payload → {capture_file} ***", flush=True)

                    except Exception:
                        print(f"[TAP] Coordinator → Provider: (binary/unparseable)", flush=True)
                    await provider_ws.send(msg)

            await asyncio.gather(
                provider_to_coordinator(),
                coordinator_to_provider(),
            )

    print(f"[TAP] Listening on ws://0.0.0.0:{listen_port}/ws/provider", flush=True)
    print(f"[TAP] Relaying to {coordinator_url}", flush=True)
    print(f"[TAP] Captures will be written to {CAPTURE_DIR}", flush=True)

    async with websockets.serve(handle_provider, "0.0.0.0", listen_port, max_size=2**24):
        await asyncio.Future()


def main():
    parser = argparse.ArgumentParser(description="WebSocket tap between provider and coordinator")
    parser.add_argument("--listen-port", type=int, default=9998)
    parser.add_argument("--coordinator", default="ws://localhost:9999/ws/provider")
    args = parser.parse_args()
    asyncio.run(tap(args.listen_port, args.coordinator))


if __name__ == "__main__":
    main()
