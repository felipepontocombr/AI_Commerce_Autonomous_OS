from datetime import datetime


class CreativeExecutionEngine:

    def __init__(self):

        self.creatives = []

    def generate(
        self,
        product,
        intelligence,
        creative_intelligence,
        strategy=None,
    ):

        sku = product.get("sku")

        category = creative_intelligence.get(
            "category",
            "general",
        )

        selling_style = creative_intelligence.get(
            "selling_style",
            "benefit",
        )

        hook_style = creative_intelligence.get(
            "hook_style",
            "benefit",
        )

        strategy = strategy or {}

        creative_recommendation = strategy.get(
            "creative_recommendation",
            {},
        )

        learned_hook = creative_recommendation.get(
            "recommended_hook"
        )

        learned_creative_type = creative_recommendation.get(
            "recommended_creative_type"
        )

        creative_type = (
            learned_creative_type
            or self.resolve_creative_type(
                creative_intelligence,
                selling_style,
            )
        )

        hook = (
            learned_hook
            or self.generate_hook(
                hook_style,
                selling_style,
            )
        )

        learning_applied = bool(
            learned_hook
            or learned_creative_type
        )

        creative = {
            "sku": sku,
            "creative_source": "creative_execution_engine",
            "category": category,
            "selling_style": selling_style,
            "creative_type": creative_type,
            "hook": hook,
            "hook_source": (
                "creative_memory"
                if learned_hook
                else "creative_intelligence"
            ),
            "video_structure": self.generate_structure(
                selling_style
            ),
            "cta": "Confira agora no carrinho",
            "emotion": creative_intelligence.get(
                "emotion",
                "desire",
            ),
            "learning_applied": learning_applied,
            "learning_scope": creative_recommendation.get(
                "learning_scope"
            ),
            "repeat_recommended": creative_recommendation.get(
                "repeat_creative",
                False,
            ),
            "learning_reason": creative_recommendation.get(
                "reason"
            ),
            "created_at": datetime.utcnow().isoformat(),
        }

        self.creatives.append(creative)

        return creative

    def resolve_creative_type(
        self,
        creative_intelligence,
        selling_style,
    ):

        creative_strategy = creative_intelligence.get(
            "creative_strategy",
            [],
        )

        if creative_strategy:
            return creative_strategy[0]

        if selling_style:
            return selling_style

        return "benefit_focus"

    def generate_hook(
        self,
        hook_style,
        selling_style,
    ):

        hooks = {
            "dor_problema_solução": (
                "Eu não imaginava que esse problema poderia "
                "acontecer até encontrar isso"
            ),
            "benefit_focus": (
                "Depois que comecei a usar isso minha rotina "
                "ficou muito mais simples"
            ),
            "demonstration": (
                "Olha o que esse produto consegue fazer na prática"
            ),
            "trust": (
                "Foi isso que eu coloquei aqui em casa para ter "
                "mais segurança"
            ),
        }

        return hooks.get(
            hook_style,
            "Olha essa solução que encontrei",
        )

    def generate_structure(self, selling_style):

        if selling_style == "problem_solution":

            return [
                "Problema inicial",
                "Demonstração da solução",
                "Benefícios principais",
                "Chamada para ação",
            ]

        if selling_style == "demonstration":

            return [
                "Mostrar produto",
                "Teste prático",
                "Resultado visual",
                "CTA",
            ]

        return [
            "Apresentação",
            "Benefícios",
            "Prova",
            "CTA",
        ]

    def history(self):

        return self.creatives
