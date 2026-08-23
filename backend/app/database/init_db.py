from app.database.migration_runner import run_database_migrations


def create_tables() -> dict:
    """Compatibility entry point for the application startup.

    The historical function name is preserved so existing imports continue to
    work. Database creation and upgrades are now controlled by Alembic through
    the safe migration runner.
    """

    return run_database_migrations()
