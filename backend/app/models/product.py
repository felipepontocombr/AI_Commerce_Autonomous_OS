from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import func
from sqlalchemy import text

from app.database.connection import Base


class ProductModel(Base):
    __tablename__ = "products"
    __table_args__ = (
        Index("uq_products_sku", "sku", unique=True),
        CheckConstraint("cost >= 0", name="ck_products_cost_nonnegative"),
        CheckConstraint("price > 0", name="ck_products_price_positive"),
        CheckConstraint("stock >= 0", name="ck_products_stock_nonnegative"),
        CheckConstraint("version >= 1", name="ck_products_version_positive"),
    )

    id = Column(Integer, primary_key=True)
    sku = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False, index=True)
    brand = Column(String, nullable=False)
    cost = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False)
    margin = Column(Float, nullable=False)
    ai_status = Column(String, nullable=False, default="analyzed")
    status = Column(String, nullable=False, default="active", index=True)
    version = Column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        index=True,
        server_default=func.now(),
    )
    last_workflow_at = Column(DateTime)
