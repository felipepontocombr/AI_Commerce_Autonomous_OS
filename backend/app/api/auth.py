from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.security import HTTPBearer

from app.repositories.identity_repository import IdentityConflictError
from app.schemas.identity_schema import InvitationAcceptExistingRequest
from app.schemas.identity_schema import InvitationAcceptNewUserRequest
from app.schemas.identity_schema import InvitationCreateRequest
from app.schemas.identity_schema import LoginRequest
from app.schemas.identity_schema import MemberUpdateRequest
from app.schemas.identity_schema import OrganizationSwitchRequest
from app.schemas.identity_schema import RefreshRequest
from app.schemas.identity_schema import RegisterRequest
from app.services.auth_service import AuthConfigurationError
from app.services.auth_service import CollaborationSchemaUnavailable
from app.services.auth_service import AuthService
from app.services.auth_service import IdentityFeatureDisabled
from app.services.auth_service import IdentitySchemaUnavailable
from app.services.auth_service import InvalidCredentialsError
from app.services.auth_service import InvalidInvitationError
from app.services.auth_service import InvalidSessionError
from app.services.auth_service import identity_runtime_status
from app.services.onboarding_service import OnboardingService
from app.tenancy.rbac import Permission
from app.tenancy.rbac import assert_role_permission


router = APIRouter(tags=["SaaS Identity"])
bearer = HTTPBearer(auto_error=False)


def _http_error(error):
    if isinstance(error, IdentityFeatureDisabled):
        return HTTPException(status_code=503, detail=str(error))
    if isinstance(error, AuthConfigurationError):
        return HTTPException(status_code=503, detail=str(error))
    if isinstance(error, IdentitySchemaUnavailable):
        return HTTPException(status_code=503, detail=str(error))
    if isinstance(error, CollaborationSchemaUnavailable):
        return HTTPException(status_code=503, detail=str(error))
    if isinstance(error, InvalidInvitationError):
        return HTTPException(status_code=400, detail=str(error))
    if isinstance(error, PermissionError):
        return HTTPException(status_code=403, detail=str(error))
    if isinstance(error, IdentityConflictError):
        return HTTPException(status_code=409, detail=str(error))
    if isinstance(error, (InvalidCredentialsError, InvalidSessionError)):
        return HTTPException(status_code=401, detail=str(error), headers={"WWW-Authenticate": "Bearer"})
    if isinstance(error, ValueError):
        return HTTPException(status_code=422, detail=str(error))
    return HTTPException(status_code=500, detail="Falha interna de autenticação.")


def get_auth_service():
    return AuthService()


def get_current_identity(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    service: AuthService = Depends(get_auth_service),
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Token Bearer obrigatório.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return service.authenticate_access(credentials.credentials)
    except Exception as error:
        raise _http_error(error) from error


@router.get("/auth/status")
def auth_status():
    return identity_runtime_status()


@router.post("/auth/register")
def register(data: RegisterRequest, service: AuthService = Depends(get_auth_service)):
    try:
        return service.register(
            email=str(data.email),
            password=data.password,
            full_name=data.full_name,
            organization_name=data.organization_name,
        )
    except Exception as error:
        raise _http_error(error) from error


@router.post("/auth/login")
def login(data: LoginRequest, service: AuthService = Depends(get_auth_service)):
    try:
        return service.login(email=str(data.email), password=data.password)
    except Exception as error:
        raise _http_error(error) from error


@router.post("/auth/refresh")
def refresh(data: RefreshRequest, service: AuthService = Depends(get_auth_service)):
    try:
        return service.refresh(data.refresh_token)
    except Exception as error:
        raise _http_error(error) from error


@router.post("/auth/logout")
def logout(
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    try:
        return service.logout(identity["session_id"])
    except Exception as error:
        raise _http_error(error) from error


@router.get("/auth/me")
def me(identity=Depends(get_current_identity)):
    return identity


@router.get("/organizations")
def list_organizations(
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    try:
        organizations = service.list_organizations(identity["user"]["user_id"])
        return {"total": len(organizations), "organizations": organizations}
    except Exception as error:
        raise _http_error(error) from error


@router.post("/organizations/switch")
def switch_organization(
    data: OrganizationSwitchRequest,
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    try:
        return service.switch_organization(
            user_id=identity["user"]["user_id"],
            session_id=identity["session_id"],
            organization_id=data.organization_id,
        )
    except Exception as error:
        raise _http_error(error) from error


@router.get("/auth/invitations/{token}")
def preview_invitation(
    token: str,
    service: AuthService = Depends(get_auth_service),
):
    try:
        return service.preview_invitation(token)
    except Exception as error:
        raise _http_error(error) from error


@router.post("/auth/invitations/accept-new-user")
def accept_invitation_new_user(
    data: InvitationAcceptNewUserRequest,
    service: AuthService = Depends(get_auth_service),
):
    try:
        return service.accept_invitation_new_user(
            token=data.token,
            full_name=data.full_name,
            password=data.password,
        )
    except Exception as error:
        raise _http_error(error) from error


@router.post("/auth/invitations/accept-existing")
def accept_invitation_existing(
    data: InvitationAcceptExistingRequest,
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    try:
        return service.accept_invitation_existing_user(
            token=data.token,
            user_id=identity["user"]["user_id"],
            session_id=identity["session_id"],
        )
    except Exception as error:
        raise _http_error(error) from error


@router.get("/onboarding/status")
def onboarding_status(identity=Depends(get_current_identity)):
    service = OnboardingService()
    return service.snapshot(identity["organization"]["organization_id"] )


@router.get("/organizations/current")
def current_organization(identity=Depends(get_current_identity)):
    return {
        "organization": identity["organization"],
        "role": identity["role"],
    }


@router.get("/organizations/current/members")
def current_organization_members(
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    assert_role_permission(identity["role"], Permission.MEMBERS_READ)
    try:
        members = service.list_current_members(
            identity["organization"]["organization_id"]
        )
        return {"total": len(members), "members": members}
    except Exception as error:
        raise _http_error(error) from error


@router.post("/organizations/current/invitations")
def create_current_invitation(
    data: InvitationCreateRequest,
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    assert_role_permission(identity["role"], Permission.INVITATIONS_MANAGE)
    try:
        return {
            "invitation": service.create_invitation(
                organization_id=identity["organization"]["organization_id"],
                invited_by_user_id=identity["user"]["user_id"],
                actor_role=identity["role"],
                email=str(data.email),
                role=data.role,
            )
        }
    except Exception as error:
        raise _http_error(error) from error


@router.get("/organizations/current/invitations")
def list_current_invitations(
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    assert_role_permission(identity["role"], Permission.INVITATIONS_MANAGE)
    try:
        invitations = service.list_invitations(
            identity["organization"]["organization_id"]
        )
        return {"total": len(invitations), "invitations": invitations}
    except Exception as error:
        raise _http_error(error) from error


@router.delete("/organizations/current/invitations/{invitation_id}")
def revoke_current_invitation(
    invitation_id: str,
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    assert_role_permission(identity["role"], Permission.INVITATIONS_MANAGE)
    try:
        return {
            "invitation": service.revoke_invitation(
                identity["organization"]["organization_id"],
                invitation_id,
            )
        }
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error).strip("'")) from error
    except Exception as error:
        raise _http_error(error) from error


@router.patch("/organizations/current/members/{member_id}")
def update_current_organization_member(
    member_id: str,
    data: MemberUpdateRequest,
    identity=Depends(get_current_identity),
    service: AuthService = Depends(get_auth_service),
):
    assert_role_permission(identity["role"], Permission.MEMBERS_MANAGE)
    try:
        return {
            "member": service.update_current_member(
                organization_id=identity["organization"]["organization_id"],
                member_id=member_id,
                role=data.role,
                status=data.status,
            )
        }
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error).strip("'")) from error
    except Exception as error:
        raise _http_error(error) from error
