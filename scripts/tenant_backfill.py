from __future__ import annotations

import argparse
import json

from app.services.tenant_backfill_service import TenantBackfillService


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Dry-run/apply do backfill tenant legado. Dry-run é o padrão."
    )
    parser.add_argument("--organization-id", required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    parser.add_argument("--allow-existing-other-tenants", action="store_true")
    args = parser.parse_args()

    service = TenantBackfillService()
    if not args.apply:
        print(json.dumps(service.plan(args.organization_id), indent=2, default=str))
        return 0

    result = service.apply(
        args.organization_id,
        confirmation=args.confirm,
        allow_existing_other_tenants=args.allow_existing_other_tenants,
    )
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
