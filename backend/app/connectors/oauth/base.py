from __future__ import annotations

from typing import Any
from typing import Protocol


class OAuthTransportError(RuntimeError):
    code = "OAUTH_TRANSPORT_ERROR"


class OAuthAuthorizationCodeError(OAuthTransportError):
    code = "OAUTH_AUTHORIZATION_CODE_INVALID"


class OAuthRefreshTokenError(OAuthTransportError):
    code = "OAUTH_REAUTH_REQUIRED"


class OAuthRefreshUncertainError(OAuthTransportError):
    code = "OAUTH_REFRESH_UNCERTAIN"


class OAuthIdentityMismatchError(OAuthTransportError):
    code = "OAUTH_IDENTITY_MISMATCH"


class OAuthTransport(Protocol):
    def build_authorization_url(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
    ) -> str:
        ...

    def exchange_code(
        self,
        *,
        code: str,
        code_verifier: str,
        redirect_uri: str,
    ) -> dict[str, Any]:
        ...

    def refresh_token(self, refresh_token: str) -> dict[str, Any]:
        ...

    def revoke_token(self, access_token: str) -> None:
        ...

    def fetch_identity(self, access_token: str) -> dict[str, Any]:
        ...
