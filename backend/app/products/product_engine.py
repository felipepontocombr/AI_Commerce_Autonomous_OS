from app.repositories.product_repository import ProductRepository


class ProductEngine:
    def __init__(self, repository=None):
        self.repository = repository or ProductRepository()

    def create_product(
        self,
        sku,
        name,
        category,
        brand,
        cost,
        price,
        stock,
    ):
        product = self.normalize_product(
            sku=sku,
            name=name,
            category=category,
            brand=brand,
            cost=cost,
            price=price,
            stock=stock,
        )
        persistence = self.repository.upsert(product)
        result = persistence["product"]
        result["persistence_action"] = persistence["action"]
        result["changed_fields"] = persistence["changed_fields"]
        return result

    def get_product(self, sku):
        normalized_sku = self._required_text(sku, "sku")
        return self.repository.get_by_sku(normalized_sku)

    def list_products(self, limit=1000):
        return self.repository.list(limit=limit)

    @classmethod
    def normalize_product(
        cls,
        sku,
        name,
        category,
        brand,
        cost,
        price,
        stock,
    ):
        sku = cls._required_text(sku, "sku")
        name = cls._required_text(name, "name")
        category = cls._required_text(category, "category")
        brand = cls._required_text(brand or "Generic", "brand")

        try:
            cost = float(cost)
            price = float(price)
            stock = int(stock)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "cost e price devem ser numéricos; stock deve ser inteiro"
            ) from error

        if cost < 0:
            raise ValueError("cost não pode ser negativo")
        if price <= 0:
            raise ValueError("price deve ser maior que zero")
        if stock < 0:
            raise ValueError("stock não pode ser negativo")

        margin = ((price - cost) / price) * 100

        return {
            "sku": sku,
            "name": name,
            "category": category,
            "brand": brand,
            "cost": cost,
            "price": price,
            "stock": stock,
            "margin": round(margin, 2),
            "ai_status": "analyzed",
            "status": "active",
        }

    @staticmethod
    def _required_text(value, field_name):
        normalized = str(value or "").strip()
        if not normalized:
            raise ValueError(f"{field_name} é obrigatório")
        return normalized
