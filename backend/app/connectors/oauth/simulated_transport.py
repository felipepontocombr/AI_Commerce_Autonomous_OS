from __future__ import annotations

from copy import deepcopy
from typing import Any
from urllib.parse import urlencode

from app.connectors.oauth.base import OAuthAuthorizationCodeError
from app.connectors.oauth.base import OAuthIdentityMismatchError
from app.connectors.oauth.base import OAuthRefreshTokenError
from app.connectors.oauth.base import OAuthRefreshUncertainError
from app.connectors.oauth.pkce import build_code_challenge


class SimulatedOAuthTransport:
    """
    In-memory OAuth transport used only for tests and homologation.
    """

    def __init__(
        self,
        *,
        client_id: str = "simulated-client",
        authorization_base_url: str = "https://oauth.invalid/authorize",
    ):
        self.client_id = client_id
        self.authorization_base_url = authorization_base_url

        self._codes: dict[str, dict[str, Any]] = {}
        self._refreshes: dict[str, dict[str, Any]] = {}
        self._identities: dict[str, dict[str, Any]] = {}
        self._revoked_access_tokens: set[str] = set()


    def register_authorization_code(
        self,
        *,
        code: str,
        code_verifier: str,
        redirect_uri: str,
        token_bundle: dict[str, Any],
        identity: dict[str, Any],
    ) -> None:

        access_token = str(
            token_bundle.get("access_token") or ""
        )

        refresh_token = str(
            token_bundle.get("refresh_token") or ""
        )

        if (
            not code
            or not code_verifier
            or not redirect_uri
            or not access_token
        ):
            raise ValueError(
                "Registro simulado OAuth incompleto"
            )

        self._codes[str(code)] = {
            "code_challenge": build_code_challenge(
                code_verifier
            ),
            "redirect_uri": str(redirect_uri),
            "token_bundle": deepcopy(token_bundle),
            "used": False,
        }

        self._identities[access_token] = deepcopy(
            identity
        )

        #
        # Correção OAuth lifecycle 6.12.3
        #
        # O refresh token entregue no callback precisa
        # existir no simulador para permitir a etapa
        # de refresh posterior.
        #
        if refresh_token:

            refreshed_access_token = (
                f"refreshed-{access_token}"
            )

            self.register_refresh_token(
                refresh_token=refresh_token,
                token_bundle={
                    "access_token": refreshed_access_token,
                    "refresh_token": refresh_token,
                    "token_type": token_bundle.get(
                        "token_type",
                        "Bearer",
                    ),
                    "expires_in": token_bundle.get(
                        "expires_in",
                        21600,
                    ),
                    "scope": token_bundle.get(
                        "scope",
                        "",
                    ),
                    "user_id": identity.get(
                        "user_id"
                    ),
                },
                identity=identity,
            )


    def register_refresh_token(
        self,
        *,
        refresh_token: str,
        token_bundle: dict[str, Any] | None = None,
        identity: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:

        normalized_error = (
            str(error or "")
            .strip()
            .lower()
            or None
        )

        if normalized_error not in {
            None,
            "invalid",
            "uncertain",
        }:
            raise ValueError(
                "Erro simulado de refresh inválido"
            )

        self._refreshes[str(refresh_token)] = {
            "token_bundle": (
                deepcopy(token_bundle)
                if token_bundle
                else None
            ),
            "identity": (
                deepcopy(identity)
                if identity
                else None
            ),
            "error": normalized_error,
            "used": False,
        }


    def build_authorization_url(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
    ) -> str:

        query = urlencode(
            {
                "response_type": "code",
                "client_id": self.client_id,
                "redirect_uri": redirect_uri,
                "state": state,
                "code_challenge": code_challenge,
                "code_challenge_method": "S256",
            }
        )

        return (
            f"{self.authorization_base_url}"
            f"?{query}"
        )


    def exchange_code(
        self,
        *,
        code: str,
        code_verifier: str,
        redirect_uri: str,
    ) -> dict[str, Any]:

        record = self._codes.get(
            str(code)
        )

        if record is None or record["used"]:
            raise OAuthAuthorizationCodeError(
                "Código de autorização inválido ou já utilizado"
            )

        if record["redirect_uri"] != str(
            redirect_uri
        ):
            raise OAuthAuthorizationCodeError(
                "Código de autorização inválido para o redirect informado"
            )

        if record["code_challenge"] != build_code_challenge(
            code_verifier
        ):
            raise OAuthAuthorizationCodeError(
                "Validação PKCE rejeitada"
            )

        record["used"] = True

        return deepcopy(
            record["token_bundle"]
        )


    def refresh_token(
        self,
        refresh_token: str,
    ) -> dict[str, Any]:

        record = self._refreshes.get(
            str(refresh_token)
        )

        if record is None or record["used"]:
            raise OAuthRefreshTokenError(
                "Refresh token inválido; nova autorização é necessária"
            )

        if record["error"] == "invalid":
            record["used"] = True
            raise OAuthRefreshTokenError(
                "Refresh token inválido; nova autorização é necessária"
            )

        if record["error"] == "uncertain":
            record["used"] = True
            raise OAuthRefreshUncertainError(
                "Resultado do refresh é incerto; não repetir automaticamente"
            )

        bundle = record["token_bundle"]

        if not bundle:
            raise OAuthRefreshTokenError(
                "Refresh token inválido; nova autorização é necessária"
            )

        record["used"] = True

        access_token = str(
            bundle.get("access_token") or ""
        )

        if (
            record.get("identity")
            and access_token
        ):
            self._identities[access_token] = deepcopy(
                record["identity"]
            )

        return deepcopy(bundle)


    def revoke_token(
        self,
        access_token: str,
    ) -> None:

        if access_token:
            self._revoked_access_tokens.add(
                str(access_token)
            )


    def fetch_identity(
        self,
        access_token: str,
    ) -> dict[str, Any]:

        token = str(
            access_token or ""
        )

        if token in self._revoked_access_tokens:
            raise OAuthIdentityMismatchError(
                "Token revogado não pode confirmar identidade"
            )

        identity = self._identities.get(
            token
        )

        if identity is None:
            raise OAuthIdentityMismatchError(
                "Não foi possível confirmar a identidade OAuth"
            )

        return deepcopy(identity)


    def was_revoked(
        self,
        access_token: str,
    ) -> bool:

        return (
            str(access_token)
            in self._revoked_access_tokens
        )