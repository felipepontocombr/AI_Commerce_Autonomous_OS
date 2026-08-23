import re
import unittest

from app.agents.tiktok_shop_anti_ban_agent import TikTokShopAntiBanAgent


class TikTokShopAntiBanAgentTestCase(unittest.TestCase):
    def setUp(self):
        self.agent = TikTokShopAntiBanAgent()

    def _rewrite(self, **overrides):
        payload = {
            "sku": "TT-001",
            "produto": "Organizador melhor nº1 para bancada",
            "descricao": "Organizador compacto para acessórios. Fácil de guardar.",
            "categoria": "Casa",
            "keywords": ["achadinhos", "organização", "casa"],
        }
        payload.update(overrides)
        return self.agent.rewrite(**payload)

    def test_output_contract(self):
        result = self._rewrite()
        self.assertEqual(
            set(result),
            {"bloqueado", "motivo_bloqueio", "titulo_viral", "descricao_nova", "roteiro_15s"},
        )

    def test_title_max_34_and_forbidden_terms_removed(self):
        result = self._rewrite()
        self.assertLessEqual(len(result["titulo_viral"]), 34)
        self.assertNotIn("melhor", result["titulo_viral"].lower())
        self.assertNotIn("nº1", result["titulo_viral"].lower())

    def test_description_contains_exactly_three_hashtags_and_live_cta(self):
        result = self._rewrite()
        hashtags = re.findall(r"#[\wÀ-ÿ]+", result["descricao_nova"])
        self.assertEqual(len(hashtags), 3)
        self.assertIn("live", result["descricao_nova"].lower())

    def test_script_mentions_15_second_segments(self):
        result = self._rewrite()
        self.assertIn("0-3s", result["roteiro_15s"])
        self.assertIn("3-10s", result["roteiro_15s"])
        self.assertIn("10-15s", result["roteiro_15s"])

    def test_blocked_category_stops_copy_generation(self):
        result = self._rewrite(categoria="Armas")
        self.assertTrue(result["bloqueado"])
        self.assertEqual(result["titulo_viral"], "")

    def test_lingerie_without_model_is_flagged(self):
        result = self._rewrite(roupa_intima=True, modelo_presente=False)
        self.assertTrue(result["bloqueado"])

    def test_health_before_after_is_flagged(self):
        result = self._rewrite(produto_saude=True, conteudo_antes_depois=True)
        self.assertTrue(result["bloqueado"])


if __name__ == "__main__":
    unittest.main()
