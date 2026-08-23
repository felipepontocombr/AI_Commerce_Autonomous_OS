import os
from typing import Protocol


class SecretTextResolver(Protocol):
    def resolve_text(self, secret_reference: str) -> str:
        ...


class CredentialReferenceResolver:
    """Resolve credentials at runtime without persisting plaintext values."""

    def __init__(self, secret_store: SecretTextResolver | None = None):
        self.secret_store = secret_store

    def resolve(self, reference: str | None) -> str:
        if not reference:
            raise ValueError("credential_reference não configurada")

        if reference.startswith("env://"):
            variable_name = reference.removeprefix("env://").strip()
            if not variable_name:
                raise ValueError("Referência env:// inválida")
            value = os.getenv(variable_name)
            if not value:
                error = RuntimeError(
                    f"Variável de credencial não configurada: {variable_name}"
                )
                error.code = "CREDENTIAL_NOT_AVAILABLE"
                raise error
            return value

        if reference.startswith("secret://"):
            store = self.secret_store
            if store is None:
                from app.services.runtime_secret_service import (
                    RuntimeSecretStore,
                )

                store = RuntimeSecretStore.from_environment()
                self.secret_store = store
            return store.resolve_text(reference)

        if reference.startswith("vault://"):
            error = RuntimeError(
                "Provider vault:// ainda não configurado"
            )
            error.code = "SECRET_PROVIDER_NOT_CONFIGURED"
            raise error

        raise ValueError("Formato de credential_reference não suportado")
