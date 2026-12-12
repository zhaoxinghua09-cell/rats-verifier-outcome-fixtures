"""Reconstruct the wire object from a case's JSON reading view.

The JSON view exists so a human can read a fixture without a CBOR tool, and so an
outsider's first contact with the bundle is legible. It uses two conventions:
integer CBOR labels appear as decimal strings, and byte strings appear as
{"__bytes_hex__": "<hex>"}. A reader who gets either convention wrong will decide
the object differently and then blame the fixture, so the conventions are tested
rather than documented (see tools/encoding_parity.py).
"""
import json


def _looks_like_bytes(v):
    return isinstance(v, dict) and "__bytes_hex__" in v and len(v) == 1


def convert(v):
    if _looks_like_bytes(v):
        return bytes.fromhex(v["__bytes_hex__"])
    if isinstance(v, dict):
        out = {k: convert(val) for k, val in v.items()}
        # numeric labels were serialised as decimal strings; fold them back to ints
        return {(int(k) if isinstance(k, str) and k.isdigit() else k): val
                for k, val in out.items()}
    if isinstance(v, list):
        return [convert(x) for x in v]
    return v


def load(path):
    doc = json.load(open(path, encoding="utf-8"))
    # Bare-label views (cases/conforming/*.json) have no payload_json_view; they are
    # already a label map, so convert them directly.
    if "payload_json_view" in doc:
        return convert(doc["payload_json_view"]), doc
    return convert(doc), doc
