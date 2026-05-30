from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from settings import get_settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Security(api_key_header)) -> None:
    expected = get_settings().api_key
    if not expected:
        return
    if not key or key != expected:
        raise HTTPException(401, "Invalid or missing API key")
