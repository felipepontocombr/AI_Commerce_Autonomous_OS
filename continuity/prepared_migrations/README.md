# Prepared migrations

This directory contains migration work that is intentionally NOT part of the active Alembic chain.

`0010_security_hardening_rls.py` is preserved here as PREPARED pending formal reconciliation into a valid Alembic revision.

Do not apply it to PostgreSQL and do not move it into `backend/alembic/versions/` without an explicit migration design/review.
