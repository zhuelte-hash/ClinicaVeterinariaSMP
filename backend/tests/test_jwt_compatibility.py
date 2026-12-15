"""Compatibilidad HS256 y separación de tokens al sustituir python-jose."""
import base64
import hashlib
import hmac
import json
import time

import pytest
from fastapi import HTTPException

from app import security


def legacy_token(payload):
    def encode(value):
        return base64.urlsafe_b64encode(json.dumps(value, separators=(",", ":")).encode()).rstrip(b"=")
    body = encode({"alg": "HS256", "typ": "JWT"}) + b"." + encode(payload)
    signature = hmac.new(security.settings.secret_key.encode(), body, hashlib.sha256).digest()
    return (body + b"." + base64.urlsafe_b64encode(signature).rstrip(b"=")).decode()


def test_existing_standard_hs256_sessions_remain_valid():
    for version in (None, 3):
        payload = {"sub": "17", "exp": int(time.time()) + 120}
        if version is not None:
            payload["version"] = version
        result = security.decode_access_token(legacy_token(payload))
        assert result.user_id == 17 and result.version == (version or 0)


@pytest.mark.parametrize("changes", [{"exp": 1}, {"aud": "clinical-file"}, {"sub": "not-a-user"}])
def test_invalid_or_document_tokens_cannot_be_used_as_sessions(changes):
    token = legacy_token({"sub": "17", "exp": int(time.time()) + 120, **changes})
    with pytest.raises(HTTPException) as error:
        security.decode_access_token(token)
    assert error.value.status_code == 401
