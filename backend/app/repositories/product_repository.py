from datetime import datetime

from app.database.connection import SessionLocal
from app.models.product import ProductModel


class ProductRepository:
    BUSINESS_FIELDS = (
        "name",
        "category",
        "brand",
        "cost",
        "price",
        "stock",
    )

    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def upsert(self, product):
        db = self.session_factory()
        now = datetime.utcnow()

        try:
            record = (
                db.query(ProductModel)
                .filter(ProductModel.sku == product["sku"])
                .one_or_none()
            )

            if record is None:
                record = ProductModel(
                    sku=product["sku"],
                    name=product["name"],
                    category=product["category"],
                    brand=product["brand"],
                    cost=product["cost"],
                    price=product["price"],
                    stock=product["stock"],
                    margin=product["margin"],
                    ai_status=product.get("ai_status", "analyzed"),
                    status=product.get("status", "active"),
                    version=1,
                    created_at=now,
                    updated_at=now,
                    last_workflow_at=now,
                )
                db.add(record)
                action = "created"
                changed_fields = list(self.BUSINESS_FIELDS)
            else:
                changed_fields = [
                    field
                    for field in self.BUSINESS_FIELDS
                    if getattr(record, field) != product[field]
                ]

                if changed_fields:
                    for field in self.BUSINESS_FIELDS:
                        setattr(record, field, product[field])
                    record.margin = product["margin"]
                    record.ai_status = product.get(
                        "ai_status",
                        record.ai_status or "analyzed",
                    )
                    record.status = product.get(
                        "status",
                        record.status or "active",
                    )
                    record.version = int(record.version or 1) + 1
                    action = "updated"
                else:
                    action = "unchanged"

                record.updated_at = now
                record.last_workflow_at = now

            db.commit()
            db.refresh(record)

            return {
                "product": self.to_dict(record),
                "action": action,
                "changed_fields": changed_fields,
            }
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_by_sku(self, sku):
        db = self.session_factory()
        try:
            record = (
                db.query(ProductModel)
                .filter(ProductModel.sku == sku)
                .one_or_none()
            )
            return self.to_dict(record) if record else None
        finally:
            db.close()

    def list(self, limit=1000):
        db = self.session_factory()
        try:
            records = (
                db.query(ProductModel)
                .order_by(ProductModel.updated_at.desc(), ProductModel.id.desc())
                .limit(limit)
                .all()
            )
            return [self.to_dict(record) for record in records]
        finally:
            db.close()

    @staticmethod
    def to_dict(record):
        return {
            "id": record.id,
            "sku": record.sku,
            "name": record.name,
            "category": record.category,
            "brand": record.brand,
            "cost": float(record.cost),
            "price": float(record.price),
            "stock": record.stock,
            "margin": round(float(record.margin), 2),
            "ai_status": record.ai_status,
            "status": record.status,
            "version": record.version,
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
            "last_workflow_at": (
                record.last_workflow_at.isoformat()
                if record.last_workflow_at
                else None
            ),
        }
