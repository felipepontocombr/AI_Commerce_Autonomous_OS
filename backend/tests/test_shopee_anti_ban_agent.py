import unittest

from app.agents.shopee_anti_ban_agent import ShopeeAntiBanAgent


class ShopeeAntiBanAgentTestCase(unittest.TestCase):
    def setUp(self):
        self.agent = ShopeeAntiBanAgent()

    def _rewrite(self, **overrides):
        payload = {
            "sku": "SHP-001",
            "titulo": "🔥 Promoção Grátis Presente com Desconto Organizador",
            "descricao": (
                "Organizador compacto. Chama no chat para saber mais. "
                "Veja https://example.com. Produto fácil de guardar."
            ),
            "categoria": "Casa",
            "palavras_chave": ["organizador", "casa"],
        }
        payload.update(overrides)
        return self.agent.rewrite(**payload)

    def test_output_contract(self):
        result = self._rewrite()
        self.assertEqual(set(result), {"titulo_variacoes", "descricao_nova", "alertas"})
        self.assertEqual(len(result["titulo_variacoes"]), 3)

    def test_title_removes_promotion_terms_and_emoji(self):
        result = self._rewrite()
        combined = " ".join(result["titulo_variacoes"]).lower()
        for term in ["grátis", "presente", "promoção", "desconto", "🔥"]:
            self.assertNotIn(term, combined)

    def test_description_removes_external_and_chat_cta(self):
        result = self._rewrite()
        text = result["descricao_nova"].lower()
        self.assertNotIn("chama no chat", text)
        self.assertNotIn("https://", text)
        self.assertNotIn("example.com", text)

    def test_health_beauty_rewrites_emagrece(self):
        result = self._rewrite(
            categoria="Saúde e Beleza",
            descricao="Fórmula que emagrece e é fácil de usar.",
        )
        self.assertNotIn("emagrece", result["descricao_nova"].lower())
        self.assertIn("auxilia", result["descricao_nova"].lower())

    def test_description_uses_light_check_emoji(self):
        result = self._rewrite()
        self.assertIn("✅", result["descricao_nova"])

    def test_missing_image_evidence_is_reported(self):
        result = self._rewrite()
        self.assertTrue(any("Validar imagem" in item for item in result["alertas"]))

    def test_price_below_average_is_flagged_without_invented_threshold(self):
        result = self._rewrite(preco=50.0, preco_medio=100.0)
        self.assertTrue(any("Preço abaixo" in item for item in result["alertas"]))


if __name__ == "__main__":
    unittest.main()
