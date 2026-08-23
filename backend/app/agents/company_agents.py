from .amazon_brasil_anti_ban_agent import AmazonBrasilAntiBanAgent
from .anti_ban_agent import AntiBanMasterAgent
from .mercado_livre_anti_ban_agent import MercadoLivreAntiBanAgent
from .shopee_anti_ban_agent import ShopeeAntiBanAgent
from .tiktok_shop_anti_ban_agent import TikTokShopAntiBanAgent
from .ugc_video_orchestrator_agent import UGCVideoOrchestratorAgent
from .ugc_video_automation_agent import UGCVideoAutomationAgent
from .dropship_autopilot_agent import DropshipAutopilotAgent
from .base_agent import BaseAgent


agents = [

    BaseAgent(
        name="CEO Agent",
        role="Chief Executive Officer AI",
        department="Executive",
        objective="Coordenar estratégia empresarial"
    ),

    BaseAgent(
        name="Finance Agent",
        role="Financial Intelligence AI",
        department="Finance",
        objective="Analisar recursos financeiros"
    ),

    BaseAgent(
        name="Marketing Agent",
        role="Marketing Intelligence AI",
        department="Marketing",
        objective="Criar estratégias de mercado"
    ),

    BaseAgent(
        name="Sales Agent",
        role="Sales Intelligence AI",
        department="Sales",
        objective="Otimizar vendas e conversões"
    ),

    BaseAgent(
        name="Product Agent",
        role="Product Intelligence AI",
        department="Product",
        objective="Gerenciar criação de produtos"
    ),

    AntiBanMasterAgent(),

    MercadoLivreAntiBanAgent(),

    ShopeeAntiBanAgent(),

    AmazonBrasilAntiBanAgent(),

    TikTokShopAntiBanAgent(),

    UGCVideoOrchestratorAgent(),

    UGCVideoAutomationAgent(),

    DropshipAutopilotAgent()
]
