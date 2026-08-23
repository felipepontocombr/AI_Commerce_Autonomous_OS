from __future__ import annotations

import base64
import hashlib
import secrets


def generate_state() -> str:
    return secrets.token_urlsafe(32)


def generate_code_verifier() -> str:
    verifier = secrets.token_urlsafe(64)
    if len(verifier) > 128:
        verifier = verifier[:128]
    if len(verifier) < 43:
        verifier = verifier + ("A" * (43 - len(verifier)))
    return verifier


def build_code_challenge(code_verifier: str) -> str:
    verifier = str(code_verifier or "")
    if not 43 <= len(verifier) <= 128:
        raise ValueError("PKCE code_verifier deve possuir entre 43 e 128 caracteres")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
