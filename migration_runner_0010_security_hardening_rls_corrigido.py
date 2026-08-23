from __future__ import annotations

from contextlib import contextmanager
import logging
import os
from pathlib import Path
from typing import Iterator

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.engine import Engine

from app.database.connection import engine


logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI_PATH = BACKEND_ROOT / "alembic.ini"
ALEMBIC_SCRIPT_PATH = BACKEND_ROOT / "alembic"

BASELINE_REVISION = "0001_core_baseline"
CREATIVE_MEMORY_REVISION = "0002_creative_memory"
PRODUCT_PERSISTENCE_REVISION = "0003_product_persistence"
PERFORMANCE_ATTRIBUTION_REVISION = "0004_performance_attribution"
MARKETPLACE_CONNECTOR_REVISION = "0005_marketplace_connectors"
LIVE_CONNECTOR_SECURITY_REVISION = "0006_marketplace_oauth"
IDENTITY_TENANCY_REVISION = "0007_identity_tenancy"
TENANT_SCOPE_REVISION = "0008_tenant_scope_columns"
INVITATIONS_SWITCHING_REVISION = "0009_invitations_org_switching"
SECURITY_HARDENING_RLS_REVISION = "0010_security_hardening_rls"
# Safety default intentionally remains the last homologated database revision.
# 0007/0008/0009 are only applied when explicitly selected through target_revision or
# AI_COMMERCE_MIGRATION_TARGET.
HEAD_REVISION = SECURITY_HARDENING_RLS_REVISION
CODE_HEAD_REVISION = SECURITY_HARDENING_RLS_REVISION
ALEMBIC_VERSION_TABLE = "alembic_version"
POSTGRES_MIGRATION_LOCK_KEY = 2206910

CORE_TABLES = {
    "ai_decision_history",
    "publication_execution_history",
    "publication_queue",
}
CREATIVE_MEMORY_TABLE = "creative_performance_history"
PRODUCT_TABLE = "products"
WORKFLOW_EXECUTION_TABLE = "workflow_execution_history"
PERFORMANCE_INGESTION_TABLE = "performance_ingestion_history"
PERFORMANCE_EVENT_REGISTRY_TABLE = "performance_event_registry"
MARKETPLACE_CONNECTOR_ACCOUNT_TABLE = "marketplace_connector_accounts"
MARKETPLACE_SYNC_CURSOR_TABLE = "marketplace_sync_cursors"
MARKETPLACE_SYNC_RUN_TABLE = "marketplace_sync_runs"
MARKETPLACE_SYNC_DEAD_LETTER_TABLE = "marketplace_sync_dead_letters"
RUNTIME_SECRET_RECORD_TABLE = "runtime_secret_records"
MARKETPLACE_OAUTH_SESSION_TABLE = "marketplace_oauth_sessions"
MARKETPLACE_LISTING_MAPPING_TABLE = "marketplace_listing_mappings"
USER_TABLE = "users"
USER_SESSION_TABLE = "user_sessions"
ORGANIZATION_TABLE = "organizations"
ORGANIZATION_MEMBER_TABLE = "organization_members"
ORGANIZATION_INVITATION_TABLE = "organization_invitations"
SESSION_ORGANIZATION_CONTEXT_TABLE = "session_organization_contexts"

BASELINE_EXPECTED_COLUMNS = {
    "ai_decision_history": {
        "id",
        "sku",
        "decision_type",
        "source",
        "decision_data",
        "reason",
        "created_at",
    },
    "publication_execution_history": {
        "id",
        "sku",
        "marketplace",
        "status",
        "execution_time",
        "result_json",
    },
    "publication_queue": {
        "id",
        "sku",
        "title",
        "status",
        "priority",
        "queue_position",
        "delay_minutes",
        "scheduled_at",
        "metadata_json",
    },
}

CREATIVE_EXPECTED_COLUMNS = {
    CREATIVE_MEMORY_TABLE: {
        "id",
        "sku",
        "marketplace",
        "creative_type",
        "hook",
        "views",
        "clicks",
        "sales",
        "conversion_rate",
        "created_at",
    },
}

PRODUCT_PERSISTENCE_EXPECTED_COLUMNS = {
    "ai_decision_history": BASELINE_EXPECTED_COLUMNS[
        "ai_decision_history"
    ]
    | {"workflow_run_id", "product_version"},
    "publication_execution_history": BASELINE_EXPECTED_COLUMNS[
        "publication_execution_history"
    ]
    | {"workflow_run_id", "publication_queue_id", "product_version"},
    "publication_queue": BASELINE_EXPECTED_COLUMNS["publication_queue"]
    | {"workflow_run_id", "product_version"},
    CREATIVE_MEMORY_TABLE: CREATIVE_EXPECTED_COLUMNS[CREATIVE_MEMORY_TABLE],
    PRODUCT_TABLE: {
        "id",
        "sku",
        "name",
        "category",
        "brand",
        "cost",
        "price",
        "stock",
        "margin",
        "ai_status",
        "status",
        "version",
        "created_at",
        "updated_at",
        "last_workflow_at",
    },
    WORKFLOW_EXECUTION_TABLE: {
        "id",
        "run_id",
        "idempotency_key",
        "request_hash",
        "sku",
        "product_version",
        "status",
        "current_stage",
        "request_payload",
        "result_payload",
        "error_message",
        "created_at",
        "updated_at",
        "completed_at",
    },
}

PERFORMANCE_ATTRIBUTION_EXPECTED_COLUMNS = {
    **PRODUCT_PERSISTENCE_EXPECTED_COLUMNS,
    CREATIVE_MEMORY_TABLE: PRODUCT_PERSISTENCE_EXPECTED_COLUMNS[
        CREATIVE_MEMORY_TABLE
    ]
    | {
        "workflow_run_id",
        "publication_queue_id",
        "publication_execution_id",
        "product_version",
        "ingestion_id",
        "external_event_id",
        "source",
        "metric_mode",
        "event_occurred_at",
    },
    PERFORMANCE_INGESTION_TABLE: {
        "id",
        "ingestion_id",
        "event_key",
        "payload_hash",
        "external_event_id",
        "source",
        "source_account",
        "marketplace",
        "metric_mode",
        "status",
        "sync_status",
        "retry_count",
        "sku",
        "workflow_run_id",
        "publication_queue_id",
        "publication_execution_id",
        "product_version",
        "creative_performance_id",
        "creative_type",
        "hook",
        "attribution_key",
        "attribution_method",
        "attribution_confidence",
        "attribution_warnings",
        "views",
        "clicks",
        "sales",
        "delta_views",
        "delta_clicks",
        "delta_sales",
        "conversion_rate",
        "snapshot_version",
        "collection_window_start",
        "collection_window_end",
        "event_occurred_at",
        "received_at",
        "processed_at",
        "duplicate_of_ingestion_id",
        "error_code",
        "error_message",
        "raw_payload",
        "metadata_json",
    },
    PERFORMANCE_EVENT_REGISTRY_TABLE: {
        "id",
        "event_key",
        "accepted_payload_hash",
        "source",
        "source_account",
        "marketplace",
        "external_event_id",
        "accepted_ingestion_id",
        "creative_performance_id",
        "attempt_count",
        "created_at",
        "last_seen_at",
    },
}

MARKETPLACE_CONNECTOR_EXPECTED_COLUMNS = {
    MARKETPLACE_CONNECTOR_ACCOUNT_TABLE: {
        "id",
        "account_id",
        "marketplace",
        "display_name",
        "external_account_id",
        "connector_type",
        "credential_reference",
        "settings_json",
        "status",
        "sync_enabled",
        "sync_interval_minutes",
        "rate_limit_requests",
        "rate_limit_window_seconds",
        "consecutive_failures",
        "last_error_code",
        "last_error_at",
        "last_sync_at",
        "next_sync_at",
        "created_at",
        "updated_at",
    },
    MARKETPLACE_SYNC_CURSOR_TABLE: {
        "id",
        "account_id",
        "cursor_value",
        "cursor_state",
        "last_event_at",
        "last_snapshot_version",
        "last_successful_sync_at",
        "updated_at",
    },
    MARKETPLACE_SYNC_RUN_TABLE: {
        "id",
        "sync_run_id",
        "account_id",
        "marketplace",
        "connector_type",
        "trigger_source",
        "dry_run",
        "status",
        "cursor_before",
        "cursor_after",
        "fetched_count",
        "accepted_count",
        "duplicate_count",
        "rejected_count",
        "request_count",
        "rate_limit_remaining",
        "error_code",
        "error_message",
        "details_json",
        "started_at",
        "completed_at",
    },
    MARKETPLACE_SYNC_DEAD_LETTER_TABLE: {
        "id",
        "dead_letter_id",
        "dead_letter_key",
        "account_id",
        "sync_run_id",
        "marketplace",
        "external_event_id",
        "event_payload",
        "error_code",
        "error_message",
        "retry_count",
        "status",
        "next_retry_at",
        "created_at",
        "updated_at",
        "resolved_at",
    },
}

MARKETPLACE_CONNECTOR_SCHEMA_EXPECTED_COLUMNS = {
    **PERFORMANCE_ATTRIBUTION_EXPECTED_COLUMNS,
    **MARKETPLACE_CONNECTOR_EXPECTED_COLUMNS,
}

LIVE_CONNECTOR_SECURITY_EXPECTED_COLUMNS = {
    RUNTIME_SECRET_RECORD_TABLE: {
        "id",
        "secret_reference",
        "provider",
        "ciphertext",
        "nonce",
        "key_id",
        "version",
        "status",
        "created_at",
        "updated_at",
        "rotated_at",
        "deleted_at",
    },
    MARKETPLACE_OAUTH_SESSION_TABLE: {
        "id",
        "oauth_session_id",
        "marketplace",
        "state_hash",
        "pkce_secret_reference",
        "redirect_uri_hash",
        "status",
        "expires_at",
        "used_at",
        "error_code",
        "created_at",
        "updated_at",
    },
    MARKETPLACE_LISTING_MAPPING_TABLE: {
        "id",
        "mapping_id",
        "account_id",
        "marketplace",
        "external_listing_id",
        "sku",
        "workflow_run_id",
        "publication_queue_id",
        "publication_execution_id",
        "product_version",
        "status",
        "metadata_json",
        "created_at",
        "updated_at",
    },
}

IDENTITY_TENANCY_EXPECTED_COLUMNS = {
    USER_TABLE: {
        "id", "user_id", "email", "password_hash", "full_name", "status",
        "email_verified", "created_at", "updated_at", "last_login_at",
    },
    ORGANIZATION_TABLE: {
        "id", "organization_id", "name", "slug", "status", "created_at",
        "updated_at",
    },
    ORGANIZATION_MEMBER_TABLE: {
        "id", "member_id", "organization_id", "user_id", "role", "status",
        "created_at", "updated_at",
    },
    USER_SESSION_TABLE: {
        "id", "session_id", "user_id", "refresh_token_hash", "status",
        "expires_at", "last_seen_at", "revoked_at", "created_at", "updated_at",
    },
}

HEAD_EXPECTED_COLUMNS = {
    **MARKETPLACE_CONNECTOR_SCHEMA_EXPECTED_COLUMNS,
    **LIVE_CONNECTOR_SECURITY_EXPECTED_COLUMNS,
}

IDENTITY_CODE_EXPECTED_COLUMNS = {
    **HEAD_EXPECTED_COLUMNS,
    **IDENTITY_TENANCY_EXPECTED_COLUMNS,
}

TENANT_SCOPED_TABLES = {
    PRODUCT_TABLE,
    WORKFLOW_EXECUTION_TABLE,
    "ai_decision_history",
    "publication_queue",
    "publication_execution_history",
    CREATIVE_MEMORY_TABLE,
    PERFORMANCE_INGESTION_TABLE,
    PERFORMANCE_EVENT_REGISTRY_TABLE,
    MARKETPLACE_CONNECTOR_ACCOUNT_TABLE,
    MARKETPLACE_SYNC_CURSOR_TABLE,
    MARKETPLACE_SYNC_RUN_TABLE,
    MARKETPLACE_SYNC_DEAD_LETTER_TABLE,
    MARKETPLACE_OAUTH_SESSION_TABLE,
    MARKETPLACE_LISTING_MAPPING_TABLE,
}

TENANT_SCOPE_EXPECTED_COLUMNS = {
    table_name: (columns | ({"organization_id"} if table_name in TENANT_SCOPED_TABLES else set()))
    for table_name, columns in IDENTITY_CODE_EXPECTED_COLUMNS.items()
}

INVITATIONS_SWITCHING_EXPECTED_COLUMNS = {
    **TENANT_SCOPE_EXPECTED_COLUMNS,
    ORGANIZATION_INVITATION_TABLE: {
        "id", "invitation_id", "organization_id", "email", "role", "token_hash",
        "status", "invited_by_user_id", "accepted_by_user_id", "expires_at",
        "accepted_at", "revoked_at", "created_at", "updated_at",
    },
    SESSION_ORGANIZATION_CONTEXT_TABLE: {
        "id", "session_id", "user_id", "organization_id", "created_at", "updated_at",
    },
}

SECURITY_HARDENING_RLS_EXPECTED_COLUMNS = {
    "products": {
        "organization_id",
    },
    "ai_decision_history": {
        "organization_id",
    },
    "creative_performance_history": {
        "organization_id",
    },
    "marketplace_connector_accounts": {
        "organization_id",
    },
    "marketplace_listing_mappings": {
        "organization_id",
    },
    "marketplace_oauth_sessions": {
        "organization_id",
    },
    "marketplace_sync_cursors": {
        "organization_id",
    },
    "marketplace_sync_runs": {
        "organization_id",
    },
    "marketplace_sync_dead_letters": {
        "organization_id",
    },
    "performance_ingestion_history": {
        "organization_id",
    },
    "performance_event_registry": {
        "organization_id",
    },
    "publication_queue": {
        "organization_id",
    },
    "publication_execution_history": {
        "organization_id",
    },
    "workflow_execution_history": {
        "organization_id",
    },
}

CODE_HEAD_EXPECTED_COLUMNS = SECURITY_HARDENING_RLS_EXPECTED_COLUMNS

MANAGED_TABLES = set(CODE_HEAD_EXPECTED_COLUMNS)


class DatabaseMigrationSafetyError(RuntimeError):
    """Raised when the current schema cannot be migrated without guessing."""


def _build_alembic_config(connection: Connection) -> Config:
    if not ALEMBIC_INI_PATH.exists():
        raise DatabaseMigrationSafetyError(
            f"Alembic configuration not found: {ALEMBIC_INI_PATH}"
        )
    if not ALEMBIC_SCRIPT_PATH.exists():
        raise DatabaseMigrationSafetyError(
            f"Alembic scripts not found: {ALEMBIC_SCRIPT_PATH}"
        )

    config = Config(str(ALEMBIC_INI_PATH))
    config.set_main_option("script_location", str(ALEMBIC_SCRIPT_PATH))
    config.set_main_option(
        "sqlalchemy.url",
        connection.engine.url.render_as_string(hide_password=False).replace(
            "%", "%%"
        ),
    )
    config.attributes["connection"] = connection
    return config


def _table_names(connection: Connection) -> set[str]:
    return set(inspect(connection).get_table_names())


def _column_names(connection: Connection, table_name: str) -> set[str]:
    return {
        column["name"]
        for column in inspect(connection).get_columns(table_name)
    }


def _validate_columns(
    connection: Connection,
    table_name: str,
    expected_columns: set[str],
) -> None:
    missing_columns = expected_columns - _column_names(connection, table_name)
    if missing_columns:
        raise DatabaseMigrationSafetyError(
            f"Safety check failed for table '{table_name}'. Missing required "
            f"columns: {', '.join(sorted(missing_columns))}. No destructive "
            "correction was attempted."
        )


def _validate_schema(
    connection: Connection,
    expected_schema: dict[str, set[str]],
) -> None:
    tables = _table_names(connection)
    missing_tables = set(expected_schema) - tables
    if missing_tables:
        raise DatabaseMigrationSafetyError(
            "Missing required tables: " + ", ".join(sorted(missing_tables))
        )
    for table_name, columns in expected_schema.items():
        _validate_columns(connection, table_name, columns)


def _current_revision(connection: Connection) -> str | None:
    if ALEMBIC_VERSION_TABLE not in _table_names(connection):
        return None
    return connection.execute(
        text("SELECT version_num FROM alembic_version LIMIT 1")
    ).scalar_one_or_none()


@contextmanager
def _migration_lock(connection: Connection) -> Iterator[None]:
    if connection.dialect.name != "postgresql":
        yield
        return

    connection.execute(
        text("SELECT pg_advisory_lock(:lock_key)"),
        {"lock_key": POSTGRES_MIGRATION_LOCK_KEY},
    )
    connection.commit()
    try:
        yield
    finally:
        if connection.in_transaction():
            connection.rollback()
        connection.execute(
            text("SELECT pg_advisory_unlock(:lock_key)"),
            {"lock_key": POSTGRES_MIGRATION_LOCK_KEY},
        )
        connection.commit()


def _has_product_persistence_signals(connection: Connection) -> bool:
    tables = _table_names(connection)
    if PRODUCT_TABLE in tables or WORKFLOW_EXECUTION_TABLE in tables:
        return True

    signal_columns = {
        "ai_decision_history": {"workflow_run_id", "product_version"},
        "publication_queue": {"workflow_run_id", "product_version"},
        "publication_execution_history": {
            "workflow_run_id",
            "publication_queue_id",
            "product_version",
        },
    }
    return any(
        bool(_column_names(connection, table) & columns)
        for table, columns in signal_columns.items()
        if table in tables
    )


def _has_performance_attribution_signals(connection: Connection) -> bool:
    tables = _table_names(connection)
    if (
        PERFORMANCE_INGESTION_TABLE in tables
        or PERFORMANCE_EVENT_REGISTRY_TABLE in tables
    ):
        return True
    if CREATIVE_MEMORY_TABLE not in tables:
        return False
    attribution_columns = {
        "ingestion_id",
        "workflow_run_id",
        "publication_queue_id",
        "publication_execution_id",
    }
    return bool(
        _column_names(connection, CREATIVE_MEMORY_TABLE) & attribution_columns
    )


def _has_marketplace_connector_signals(connection: Connection) -> bool:
    tables = _table_names(connection)
    connector_tables = {
        MARKETPLACE_CONNECTOR_ACCOUNT_TABLE,
        MARKETPLACE_SYNC_CURSOR_TABLE,
        MARKETPLACE_SYNC_RUN_TABLE,
        MARKETPLACE_SYNC_DEAD_LETTER_TABLE,
    }
    return bool(tables & connector_tables)


def _has_live_connector_security_signals(connection: Connection) -> bool:
    tables = _table_names(connection)
    live_tables = {
        RUNTIME_SECRET_RECORD_TABLE,
        MARKETPLACE_OAUTH_SESSION_TABLE,
        MARKETPLACE_LISTING_MAPPING_TABLE,
    }
    return bool(tables & live_tables)


def _has_identity_tenancy_signals(connection: Connection) -> bool:
    tables = _table_names(connection)
    identity_tables = {
        USER_TABLE,
        USER_SESSION_TABLE,
        ORGANIZATION_TABLE,
        ORGANIZATION_MEMBER_TABLE,
    }
    return bool(tables & identity_tables)


def _has_tenant_scope_signals(connection: Connection) -> bool:
    tables = _table_names(connection)
    return any(
        table_name in tables and "organization_id" in _column_names(connection, table_name)
        for table_name in TENANT_SCOPED_TABLES
    )


def _has_invitations_switching_signals(connection: Connection) -> bool:
    tables = _table_names(connection)
    return bool(
        tables & {ORGANIZATION_INVITATION_TABLE, SESSION_ORGANIZATION_CONTEXT_TABLE}
    )


def _validate_target_revision(target_revision: str) -> str:
    allowed = {
        LIVE_CONNECTOR_SECURITY_REVISION,
        IDENTITY_TENANCY_REVISION,
        TENANT_SCOPE_REVISION,
        INVITATIONS_SWITCHING_REVISION,
        SECURITY_HARDENING_RLS_REVISION,
    }
    if target_revision not in allowed:
        raise DatabaseMigrationSafetyError(
            "Unsupported migration target: " + target_revision
        )
    return target_revision


def _schema_for_revision(revision: str) -> dict[str, set[str]]:
    if revision == SECURITY_HARDENING_RLS_REVISION:
        return SECURITY_HARDENING_RLS_EXPECTED_COLUMNS
    if revision == INVITATIONS_SWITCHING_REVISION:
        return INVITATIONS_SWITCHING_EXPECTED_COLUMNS
    if revision == TENANT_SCOPE_REVISION:
        return TENANT_SCOPE_EXPECTED_COLUMNS
    if revision == IDENTITY_TENANCY_REVISION:
        return IDENTITY_CODE_EXPECTED_COLUMNS
    return HEAD_EXPECTED_COLUMNS


def _bootstrap_or_upgrade(
    connection: Connection,
    config: Config,
    target_revision: str,
) -> str:
    tables = _table_names(connection)

    if ALEMBIC_VERSION_TABLE in tables:
        current = _current_revision(connection)
        revision_rank = {
            LIVE_CONNECTOR_SECURITY_REVISION: 6,
            IDENTITY_TENANCY_REVISION: 7,
            TENANT_SCOPE_REVISION: 8,
            INVITATIONS_SWITCHING_REVISION: 9,
            SECURITY_HARDENING_RLS_REVISION: 10,
        }
        if (
            current in revision_rank
            and target_revision in revision_rank
            and revision_rank[current] > revision_rank[target_revision]
        ):
            _validate_schema(connection, _schema_for_revision(current))
            return "database_ahead_of_safe_default"
        command.upgrade(config, target_revision)
        connection.commit()
        return "upgraded_versioned_database"

    managed_tables = tables & MANAGED_TABLES
    if not managed_tables:
        command.upgrade(config, target_revision)
        connection.commit()
        return "created_fresh_schema"

    present_core_tables = tables & CORE_TABLES
    if present_core_tables != CORE_TABLES:
        raise DatabaseMigrationSafetyError(
            "Partial AI Commerce schema detected without Alembic history. "
            f"Present managed tables: {', '.join(sorted(managed_tables)) or 'none'}. "
            f"Missing core tables: {', '.join(sorted(CORE_TABLES - present_core_tables))}."
        )

    _validate_schema(connection, BASELINE_EXPECTED_COLUMNS)
    creative_present = CREATIVE_MEMORY_TABLE in tables
    invitations_switching_signals = _has_invitations_switching_signals(connection)
    tenant_scope_signals = _has_tenant_scope_signals(connection)
    identity_signals = _has_identity_tenancy_signals(connection)
    live_security_signals = _has_live_connector_security_signals(connection)
    connector_signals = _has_marketplace_connector_signals(connection)
    performance_signals = _has_performance_attribution_signals(connection)
    persistence_signals = _has_product_persistence_signals(connection)

    if invitations_switching_signals:
        _validate_schema(connection, INVITATIONS_SWITCHING_EXPECTED_COLUMNS)
        command.stamp(config, INVITATIONS_SWITCHING_REVISION)
        connection.commit()
        return "adopted_complete_invitations_switching_schema"


    if tenant_scope_signals:
        _validate_schema(connection, TENANT_SCOPE_EXPECTED_COLUMNS)

        command.stamp(config, TENANT_SCOPE_REVISION)
        connection.commit()

        if target_revision == SECURITY_HARDENING_RLS_REVISION:
            command.upgrade(config, target_revision)
            connection.commit()
            return "adopted_tenant_scope_and_completed_rls_hardening"

        if target_revision == INVITATIONS_SWITCHING_REVISION:
            command.upgrade(config, target_revision)
            connection.commit()
            return "adopted_tenant_scope_and_added_invitations_switching"

        return "adopted_complete_tenant_scope_schema"


    if identity_signals:
        _validate_schema(connection, IDENTITY_CODE_EXPECTED_COLUMNS)
        command.stamp(config, IDENTITY_TENANCY_REVISION)
        connection.commit()
        if target_revision in {TENANT_SCOPE_REVISION, INVITATIONS_SWITCHING_REVISION, SECURITY_HARDENING_RLS_REVISION}:
            command.upgrade(config, target_revision)
            connection.commit()
            return "adopted_identity_tenancy_and_completed_target"
        return "adopted_complete_identity_tenancy_schema"

    if live_security_signals:
        _validate_schema(connection, HEAD_EXPECTED_COLUMNS)
        command.stamp(config, LIVE_CONNECTOR_SECURITY_REVISION)
        connection.commit()
        if target_revision in {IDENTITY_TENANCY_REVISION, TENANT_SCOPE_REVISION, INVITATIONS_SWITCHING_REVISION, SECURITY_HARDENING_RLS_REVISION}:
            command.upgrade(config, target_revision)
            connection.commit()
            return "adopted_live_security_and_completed_target"
        return "adopted_complete_live_connector_security_schema"

    if connector_signals:
        _validate_schema(
            connection,
            MARKETPLACE_CONNECTOR_SCHEMA_EXPECTED_COLUMNS,
        )
        command.stamp(config, MARKETPLACE_CONNECTOR_REVISION)
        connection.commit()
        command.upgrade(config, target_revision)
        connection.commit()
        return "adopted_marketplace_connectors_and_completed_target"

    if performance_signals:
        _validate_schema(
            connection, PERFORMANCE_ATTRIBUTION_EXPECTED_COLUMNS
        )
        command.stamp(config, PERFORMANCE_ATTRIBUTION_REVISION)
        connection.commit()
        command.upgrade(config, target_revision)
        connection.commit()
        return "adopted_performance_attribution_and_completed_target"

    if persistence_signals:
        if not creative_present:
            raise DatabaseMigrationSafetyError(
                "Product persistence structures were detected without the "
                "Creative Memory baseline. Migration stopped for safety."
            )
        _validate_schema(
            connection,
            PRODUCT_PERSISTENCE_EXPECTED_COLUMNS,
        )
        command.stamp(config, PRODUCT_PERSISTENCE_REVISION)
        connection.commit()
        command.upgrade(config, target_revision)
        connection.commit()
        return "adopted_product_persistence_and_completed_target"

    if creative_present:
        _validate_schema(connection, CREATIVE_EXPECTED_COLUMNS)
        command.stamp(config, CREATIVE_MEMORY_REVISION)
        connection.commit()
        command.upgrade(config, target_revision)
        connection.commit()
        return "adopted_creative_schema_and_completed_target"

    command.stamp(config, BASELINE_REVISION)
    connection.commit()
    command.upgrade(config, target_revision)
    connection.commit()
    return (
    "adopted_core_schema_and_completed_additive_upgrades"
    if target_revision in {
        LIVE_CONNECTOR_SECURITY_REVISION,
        SECURITY_HARDENING_RLS_REVISION,
    }
    else "adopted_core_schema_and_completed_target"
)


def run_database_migrations(
    bind_engine: Engine | None = None,
    target_revision: str | None = None,
) -> dict:
    target_engine = bind_engine or engine
    selected_target = _validate_target_revision(
        target_revision
        or os.getenv("AI_COMMERCE_MIGRATION_TARGET", HEAD_REVISION)
    )

    with target_engine.connect() as connection:
        with _migration_lock(connection):
            config = _build_alembic_config(connection)
            action = _bootstrap_or_upgrade(
                connection,
                config,
                selected_target,
            )
            revision = _current_revision(connection)
            if revision not in {
                LIVE_CONNECTOR_SECURITY_REVISION,
                IDENTITY_TENANCY_REVISION,
                TENANT_SCOPE_REVISION,
                INVITATIONS_SWITCHING_REVISION,
                SECURITY_HARDENING_RLS_REVISION,
            }:
                raise DatabaseMigrationSafetyError(
                    "Unexpected Alembic revision after migration: " + str(revision)
                )

            _validate_schema(connection, _schema_for_revision(revision))

            if selected_target in {IDENTITY_TENANCY_REVISION, TENANT_SCOPE_REVISION, INVITATIONS_SWITCHING_REVISION, SECURITY_HARDENING_RLS_REVISION}:
                revision_rank = {
                    LIVE_CONNECTOR_SECURITY_REVISION: 6,
                    IDENTITY_TENANCY_REVISION: 7,
                    TENANT_SCOPE_REVISION: 8,
                    INVITATIONS_SWITCHING_REVISION: 9,
                    SECURITY_HARDENING_RLS_REVISION: 10,
                }
                if revision_rank.get(revision, 0) < revision_rank[selected_target]:
                    raise DatabaseMigrationSafetyError(
                        "Requested migration target was not reached. "
                        f"Target='{selected_target}', current='{revision}'."
                    )

            result = {
                "status": "ok",
                "action": action,
                "revision": revision,
                "target_revision": selected_target,
                "code_head_revision": CODE_HEAD_REVISION,
                "managed_tables": sorted(_schema_for_revision(revision)),
            }
            logger.info("Database migration result: %s", result)
            return result

