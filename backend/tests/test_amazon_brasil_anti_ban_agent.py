import unittest

from app.agents.amazon_brasil_anti_ban_agent import AmazonBrasilAntiBanAgent


class AmazonBrasilAntiBanAgentTestCase(unittest.TestCase):
    def setUp(self):
        self.agent = AmazonBrasilAntiBanAgent()

    def _rewrite(self, **overrides):
        payload = {
            "sku": "AMZ-001",
            "titulo": "PRODUTO AMAZON ENVIO RÁPIDO MELHOR QUE CONCORRENTE",
            "descricao": "Produto compacto para organização. Fácil de guardar. Contato teste@example.com.",
            "keywords": ["organizador", "casa"],
            "marca": "Marca Exemplo",
            "caracteristica": "Compacto",
            "cor": "Branco",
            "tamanho": "Médio",
            "quantidade": "1 unidade",
        }
        payload.update(overrides)
        return self.agent.rewrite(**payload)

    def test_output_contract_uses_requested_bullet_key(self):
        result = self._rewrite()
        self.assertEqual(set(result), {"titulo_novo", "5_bullets", "descricao_html"})
        self.assertEqual(len(result["5_bullets"]), 5)

    def test_title_does_not_exceed_200(self):
        result = self._rewrite(titulo="Produto " + ("detalhado " * 40))
        self.assertLessEqual(len(result["titulo_novo"]), 200)

    def test_forbidden_terms_are_removed(self):
        result = self._rewrite()
        combined = (result["titulo_novo"] + " " + result["descricao_html"]).lower()
        for term in ["amazon", "envio rápido", "melhor que", "teste@example.com"]:
            self.assertNotIn(term, combined)

    def test_title_avoids_caps_lock(self):
        result = self._rewrite()
        self.assertNotEqual(result["titulo_novo"], result["titulo_novo"].upper())

    def test_exactly_five_bullets_with_uppercase_prefix(self):
        result = self._rewrite()
        self.assertEqual(len(result["5_bullets"]), 5)
        for item in result["5_bullets"]:
            prefix = item.split(":", 1)[0]
            self.assertEqual(prefix, prefix.upper())

    def test_description_is_basic_html(self):
        result = self._rewrite()
        self.assertIn("<p>", result["descricao_html"])
        self.assertIn("<ul>", result["descricao_html"])
        self.assertIn("<li>", result["descricao_html"])


if __name__ == "__main__":
    unittest.main()
