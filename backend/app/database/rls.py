from sqlalchemy import event, text
from sqlalchemy.orm import Session

from app.tenancy.scope import current_organization_id


@event.listens_for(Session, "after_begin")
def apply_rls_context(session, transaction, connection):

    organization_id = current_organization_id()

    if organization_id:
        connection.execute(
            text(
                """
                SET LOCAL app.current_organization_id = :organization_id
                """
            ),
            {
                "organization_id": organization_id
            },
        )