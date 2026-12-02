"""Optional external-key authentication for completed run artifacts."""
import hashlib
import hmac
import json
import os
import re
import struct
from pathlib import Path


_ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ARTIFACTS = ("manifest.json", "events.jsonl", "summary.json")


def read_key(env_name):
    if not isinstance(env_name, str) or not _ENV_NAME.fullmatch(env_name):
        raise ValueError("integrity_key_env must be a valid environment variable name")
    value = os.environ.get(env_name)
    if value is None or len(value.encode("utf-8")) < 32:
        raise ValueError(f"{env_name} must contain at least 32 UTF-8 bytes")
    return value.encode("utf-8")


def signature(root, key):
    """Authenticate exact bytes and names, so JSON rewrites cannot be normalized away."""
    root = Path(root)
    digest = hmac.new(key, digestmod=hashlib.sha256)
    digest.update(b"soak-run-artifacts-hmac-sha256-v1\0")
    for name in _ARTIFACTS:
        content = (root / name).read_bytes()
        encoded_name = name.encode("ascii")
        digest.update(struct.pack(">I", len(encoded_name)))
        digest.update(encoded_name)
        digest.update(struct.pack(">Q", len(content)))
        digest.update(content)
    return digest.hexdigest()


def write_signature(root, env_name):
    key = read_key(env_name)
    value = signature(root, key)
    (Path(root) / "integrity.json").write_text(
        '{"schema_version":1,"algorithm":"HMAC-SHA256",'
        f'"key_env":{json.dumps(env_name)},"signature":"{value}"}}\n',
        encoding="utf-8",
    )


def verify_signature(root, manifest, *, required=False):
    """Return whether artifacts authenticate, rejecting downgrade and key mismatch."""
    root = Path(root)
    if not isinstance(manifest, dict) or not isinstance(manifest.get("config"), dict):
        raise ValueError("run manifest must be a JSON object with a configuration")
    integrity_path = root / "integrity.json"
    configured_name = manifest.get("config", {}).get("integrity_key_env")
    if not integrity_path.exists():
        if configured_name is not None:
            raise ValueError("authenticated run is missing integrity.json")
        if required:
            raise ValueError("strict verification requires an authenticated run")
        return False

    integrity = json.loads(integrity_path.read_text(encoding="utf-8"))
    if not isinstance(integrity, dict):
        raise ValueError("run integrity signature must be a JSON object")
    key_name = integrity.get("key_env")
    if integrity.get("schema_version") != 1 or integrity.get("algorithm") != "HMAC-SHA256":
        raise ValueError("unsupported run integrity signature")
    if key_name != configured_name:
        raise ValueError("integrity key reference does not match the manifest")
    key = read_key(key_name)
    expected = signature(root, key)
    actual = integrity.get("signature")
    if not isinstance(actual, str) or not hmac.compare_digest(actual, expected):
        raise ValueError("run artifact authentication failed")
    return True
