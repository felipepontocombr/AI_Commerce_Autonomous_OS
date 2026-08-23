import unittest

from app.agents.mercado_livre_anti_ban_agent import MercadoLivreAntiBanAgent


class MercadoLivreAntiBanAgentTestCase(unittest.TestCase):
    def setUp(self):
        self.agent = MercadoLivreAntiBanAgent()

    def _rewrite(self, **overrides):
        payload = {
            "sku": "MLB-SKU-001",
            "titulo": "Promoção Cabo Original Apple Melhor Preço Urgente",
            "descricao": (
                "Cabo para conexão de dispositivos. Fácil de guardar. "
                "Uso simples no dia a dia. Construção compacta. "
                "Pode ser levado na bolsa. WhatsApp 11999999999 "
                "Instagram @loja_exemplo https://example.com"
            ),
            "atributos": {
                "Marca": "Marca Exemplo",
                "Modelo": "MX-1",
                "Cor": "Branco",
            },
        }
        payload.update(overrides)
        return self.agent.rewrite(**payload)

    def test_output_contract(self):
        result = self._rewrite()
        self.assertEqual(
            set(result),
            {"titulo_novo", "descricao_nova", "atributos_faltantes"},
        )

    def test_forbidden_title_terms_are_removed(self):
        result = self._rewrite()
        title = result["titulo_novo"].lower()
        for term in ["original", "promoção", "urgente", "melhor preço", "oferta"]:
            self.assertNotIn(term, title)

    def test_explicit_compatibility_can_replace_original_claim(self):
        result = self._rewrite(compatibilidade="Apple")
        self.assertIn("compatível com apple", result["titulo_novo"].lower())

    def test_title_never_exceeds_60_characters(self):
        result = self._rewrite(
            titulo="Produto " + ("muito detalhado " * 12),
            caracteristica="Compacto",
        )
        self.assertLessEqual(len(result["titulo_novo"]), 60)

    def test_description_starts_with_exactly_five_bullets_before_spec_sheet(self):
        result = self._rewrite()
        before_specs = result["descricao_nova"].split("\n\nFICHA TÉCNICA\n", 1)[0]
        bullets = [line for line in before_specs.splitlines() if line.startswith("• ")]
        self.assertEqual(len(bullets), 5)

    def test_external_contact_references_are_removed(self):
        result = self._rewrite()
        description = result["descricao_nova"].lower()
        for term in ["whatsapp", "instagram", "@loja_exemplo", "https://", "example.com"]:
            self.assertNotIn(term, description)

    def test_requested_attribute_checklist_is_reported_without_invention(self):
        result = self._rewrite()
        self.assertEqual(result["atributos_faltantes"], ["NCM", "Garantia"])

    def test_dynamic_required_attributes_override_internal_checklist(self):
        result = self._rewrite(
            atributos_obrigatorios=["Marca", "Modelo", "GTIN"],
        )
        self.assertEqual(result["atributos_faltantes"], ["GTIN"])

    def test_color_is_not_forced_into_title(self):
        result = self._rewrite(
            titulo="Cabo USB para carregamento",
            atributos={
                "Marca": "Marca Exemplo",
                "Modelo": "MX-1",
                "NCM": "0000.00.00",
                "Garantia": "90 dias",
                "Cor": "Branco",
            },
        )
        self.assertNotIn("Branco", result["titulo_novo"])


if __name__ == "__main__":
    unittest.main()
