from functools import lru_cache
from uuid import UUID

import jwt


@lru_cache(maxsize=4)
def signing_keys(issuer: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{issuer}/.well-known/jwks.json", timeout=5)


def verified_user(token: str, issuer: str) -> UUID:
    key = signing_keys(issuer).get_signing_key_from_jwt(token)
    claims = jwt.decode(
        token, key, algorithms=["ES256", "RS256"],
        issuer=issuer, audience="authenticated",
        options={"require": ["exp", "iss", "aud", "sub"]},
    )
    if claims.get("role") != "authenticated" or claims.get("is_anonymous"):
        raise jwt.InvalidTokenError("Expected a signed-in user")
    return UUID(claims["sub"])
