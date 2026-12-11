"""Canonical inventory fingerprints shared by review and advisory reporting."""
import hashlib,json
def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
