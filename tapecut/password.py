"""A password chosen from the interface, kept salted and hashed in the data folder.

It replaces TAPECUT_PASSWORD; deleting the file brings that one back.
"""

import hashlib
import hmac
import secrets

from . import config

MIN_LENGTH = 8


def _path():
    return config.data_dir() / "password.json"


def _hash(password: bytes, salt: bytes) -> bytes:
    return hashlib.scrypt(password, salt=salt, n=2 ** 14, r=8, p=1)


def load():
    """The (salt, hash) saved from the interface, or None."""
    saved = config.read_json(_path(), None)
    return saved and (bytes.fromhex(saved["salt"]), bytes.fromhex(saved["hash"]))


def save(password: str):
    salt = secrets.token_bytes(16)
    digest = _hash(password.encode(), salt)
    config.write_json(_path(), {"salt": salt.hex(), "hash": digest.hex()})
    return salt, digest


def matches(given: bytes, saved) -> bool:
    salt, digest = saved
    return hmac.compare_digest(_hash(given, salt), digest)
