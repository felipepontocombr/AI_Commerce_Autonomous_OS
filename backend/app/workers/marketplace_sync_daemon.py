import logging
import os
import signal
import time

from app.services.marketplace_connector_service import MarketplaceSyncService


logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)
stop_requested = False


def _request_stop(_signum, _frame):
    global stop_requested
    stop_requested = True


def _enabled() -> bool:
    return os.getenv("MARKETPLACE_CONNECTOR_WORKER_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def run():
    global stop_requested
    signal.signal(signal.SIGTERM, _request_stop)
    signal.signal(signal.SIGINT, _request_stop)

    if not _enabled():
        logger.warning(
            "Marketplace connector worker disabled by MARKETPLACE_CONNECTOR_WORKER_ENABLED=false"
        )
        return

    poll_seconds = max(5, int(os.getenv("MARKETPLACE_SYNC_POLL_SECONDS", "60")))
    service = MarketplaceSyncService()
    logger.info(
        "Marketplace connector worker started; poll_seconds=%s tenant_isolation=%s",
        poll_seconds,
        os.getenv("SAAS_TENANT_ISOLATION_ENABLED", "false"),
    )

    while not stop_requested:
        try:
            result = service.sync_due(
                dry_run=False,
                limit_per_account=int(os.getenv("MARKETPLACE_SYNC_BATCH_LIMIT", "100")),
                max_accounts=int(os.getenv("MARKETPLACE_SYNC_MAX_ACCOUNTS", "50")),
                trigger_source="scheduler",
            )
            logger.info(
                "Marketplace connector cycle: due=%s processed=%s skipped_unowned=%s",
                result["due_accounts"],
                result["processed_accounts"],
                len(result.get("skipped_unowned_accounts", [])),
            )
        except Exception:
            logger.exception("Marketplace connector cycle failed")

        for _ in range(poll_seconds):
            if stop_requested:
                break
            time.sleep(1)

    logger.info("Marketplace connector worker stopped")


if __name__ == "__main__":
    run()
