import unittest

from app.agents.anti_ban_agent import AntiBanMasterAgent


class AntiBanMasterAgentTestCase(unittest.TestCase):
    def setUp(self):
        self.agent = AntiBanMasterAgent()

    def _rewrite(self, **overrides):
        payload = {
            "marketplace": "Mercado Livre",
            "categoria": "Casa e Cozinha",
            "sku_original": "SKU-001",
            "titulo": "Produto melhor original que garante resultado imediato",
            "descricao": (
                "Produto genuíno que cura problemas e garante o melhor resultado. "
                "Usar conforme a necessidade. O kit inclui 1 unidade."
            ),
            "palavras_chave": ["produto original", "uso doméstico"],
        }
        payload.update(overrides)
        return self.agent.rewrite(**payload)

    def test_output_contract_has_requested_json_fields(self):
        result = self._rewrite()
        self.assertEqual(
            set(result),
            {
                "diagnostico",
                "nivel_risco",
                "plano_acao",
                "titulo_novo",
                "descricao_nova",
                "bullet_points",
            },
        )
        self.assertEqual(len(result["plano_acao"]), 3)
        self.assertEqual(len(result["bullet_points"]), 5)

    def test_removes_risky_terms_without_authenticity_evidence(self):
        result = self._rewrite()
        combined = " ".join(
            [
                result["titulo_novo"],
                result["descricao_nova"],
                *result["bullet_points"],
            ]
        ).lower()
        for term in ["melhor", "cura", "garante", "original", "genuíno"]:
            self.assertNotIn(term, combined)
        self.assertEqual(result["nivel_risco"], "VERMELHO")

    def test_authenticity_terms_can_be_preserved_when_evidence_is_declared(self):
        result = self._rewrite(
            titulo="Produto original para uso doméstico",
            descricao="Produto original. O kit inclui 1 unidade.",
            palavras_chave=["produto original"],
            comprovante_autenticidade=True,
        )
        self.assertIn("original", result["titulo_novo"].lower())

    def test_title_never_exceeds_internal_maximum(self):
        result = self._rewrite(
            titulo="Produto " + ("muito longo " * 20),
            palavras_chave=["organizador multiuso"],
            marca="Marca Exemplo",
        )
        self.assertLessEqual(len(result["titulo_novo"]), 80)

    def test_no_invented_usage_or_box_content(self):
        result = self._rewrite(
            titulo="Organizador de bancada para acessórios",
            descricao="Organizador de bancada com divisórias.",
            palavras_chave=["organizador de bancada"],
        )
        self.assertIn(
            "Modo de uso não informado no SKU original.",
            result["descricao_nova"],
        )
        self.assertIn(
            "Conteúdo da embalagem não informado no SKU original.",
            result["descricao_nova"],
        )

    def test_warning_reason_forces_red_risk(self):
        result = self._rewrite(
            titulo="Organizador de bancada com divisórias para acessórios",
            descricao="Organizador de bancada com divisórias.",
            palavras_chave=["organizador"],
            motivo_queda_aviso="Anúncio removido para revisão",
        )
        self.assertEqual(result["nivel_risco"], "VERMELHO")


if __name__ == "__main__":
    unittest.main()
