import unittest

from app.agents.agent_manager import AgentManager
from app.agents.agent_roles import AgentRole
from app.agents.company_agents import agents
from app.agents.dropship_autopilot_agent import DropshipAutopilotAgent
from app.api.agents import router
from app.schemas.dropship_autopilot_schema import DropshipAutopilotResponse


class DropshipAutopilotAgentTests(unittest.TestCase):
    def setUp(self):
        self.agent = DropshipAutopilotAgent()
        self.base = dict(
            sku_trazpraca="TP-45821",
            nome_bruto="FONE BLUETOOTH P9",
            descricao_bruta="fone sem fio",
            preco_custo=45.90,
            imagens_url=["https://example.test/fone.jpg"],
            categoria="Eletronicos",
        )

    def test_agent_is_registered_in_company_catalog(self):
        names = [agent.profile()["name"] for agent in agents]
        self.assertIn("Dropship Autopilot Brain", names)

    def test_agent_manager_contains_role(self):
        manager = AgentManager()
        self.assertIn(AgentRole.DROPSHIP_AUTOPILOT, manager.get_agents())

    def test_route_is_registered(self):
        paths = {route.path for route in router.routes}
        self.assertIn("/agents/dropship-autopilot/prepare", paths)

    def test_output_contains_all_four_marketplaces(self):
        result = self.agent.prepare(**self.base)
        for key in ("ml", "shopee", "amazon", "tiktok"):
            self.assertIn(key, result)

    def test_missing_fiscal_data_is_not_fabricated(self):
        result = self.agent.prepare(**self.base)
        fiscal = result["dados_fiscais"]
        self.assertIsNone(fiscal["ncm"])
        self.assertIsNone(fiscal["peso_kg"])
        self.assertIn("NCM não informado/validado", result["pendencias"])
        self.assertEqual(result["status"], "REQUER_VALIDACAO")

    def test_model_can_be_suggested_from_product_name(self):
        result = self.agent.prepare(**self.base)
        self.assertEqual(result["dados_fiscais"]["modelo"], "P9")
        self.assertEqual(result["dados_fiscais"]["modelo_status"], "sugerido_do_nome")

    def test_verified_fiscal_logistics_can_make_core_fiscal_complete(self):
        data = dict(self.base)
        data.update(
            ncm="8518.30.00",
            peso_kg=0.25,
            altura_cm=10,
            largura_cm=8,
            profundidade_cm=5,
            marca="Marca Teste",
            garantia="90 dias",
            cor="Preto",
        )
        result = self.agent.prepare(**data)
        remaining = [item for item in result["pendencias"] if "Shopee:" not in item and "Modelo sugerido" not in item]
        self.assertFalse(any("não informado/validado" in item for item in remaining))

    def test_generates_thirteen_seo_candidates_per_marketplace(self):
        result = self.agent.prepare(**self.base)
        self.assertEqual(len(result["ml"]["tags"]), 13)
        self.assertEqual(len(result["shopee"]["tags"]), 13)
        self.assertEqual(len(result["amazon"]["tags"]), 13)
        self.assertEqual(len(result["tiktok"]["tags"]), 13)

    def test_generates_three_image_prompts(self):
        result = self.agent.prepare(**self.base)
        self.assertEqual(len(result["prompts_imagem"]), 3)
        self.assertTrue(all("4K" in prompt for prompt in result["prompts_imagem"]))

    def test_ugc_prompt_reuses_existing_orchestrator(self):
        result = self.agent.prepare(**self.base)
        self.assertEqual(result["prompts_video_ugc"]["agente_destino"], "Orquestrador de Vídeos UGC")
        self.assertEqual(len(result["prompts_video_ugc"]["beneficios"]), 3)
        self.assertFalse(result["prompts_video_ugc"]["pronto_para_executar"])

    def test_response_contract_accepts_result(self):
        result = self.agent.prepare(**self.base)
        model = DropshipAutopilotResponse.model_validate(result)
        self.assertEqual(model.sku_interno, "TP-45821")

    def test_tiktok_restricted_category_is_not_marked_ready(self):
        data = dict(self.base)
        data["categoria"] = "Armas"
        result = self.agent.prepare(**data)
        self.assertTrue(result["tiktok"]["bloqueado"])
        self.assertEqual(result["compliance"]["nivel_risco"], "VERMELHO")
        self.assertEqual(result["status"], "REQUER_VALIDACAO")


if __name__ == "__main__":
    unittest.main()
