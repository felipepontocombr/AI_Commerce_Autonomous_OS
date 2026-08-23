from dataclasses import dataclass


@dataclass(frozen=True)
class TenantContext:
    user_id: str
    organization_id: str
    role: str
    session_id: str

    @classmethod
    def from_identity(cls, identity):
        return cls(
            user_id=identity["user"]["user_id"],
            organization_id=identity["organization"]["organization_id"],
            role=identity["role"],
            session_id=identity["session_id"],
        )
