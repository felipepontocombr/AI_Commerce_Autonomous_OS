from fastapi import APIRouter, HTTPException
from app.agents.amazon_brasil_anti_ban_agent import AmazonBrasilAntiBanAgent
from app.agents.anti_ban_agent import AntiBanMasterAgent
from app.agents.mercado_livre_anti_ban_agent import MercadoLivreAntiBanAgent
from app.agents.shopee_anti_ban_agent import ShopeeAntiBanAgent
from app.agents.tiktok_shop_anti_ban_agent import TikTokShopAntiBanAgent
from app.agents.ugc_video_orchestrator_agent import UGCVideoOrchestratorAgent
from app.agents.ugc_video_automation_agent import UGCVideoAutomationAgent
from app.agents.dropship_autopilot_agent import DropshipAutopilotAgent
from app.agents.company_agents import agents
from app.schemas.amazon_brasil_anti_ban_schema import (
    AmazonBrasilAntiBanRewriteRequest,
    AmazonBrasilAntiBanRewriteResponse,
)
from app.schemas.anti_ban_schema import (
    AntiBanRewriteRequest,
    AntiBanRewriteResponse,
)
from app.schemas.mercado_livre_anti_ban_schema import (
    MercadoLivreAntiBanRewriteRequest,
    MercadoLivreAntiBanRewriteResponse,
)
from app.schemas.shopee_anti_ban_schema import (
    ShopeeAntiBanRewriteRequest,
    ShopeeAntiBanRewriteResponse,
)
from app.schemas.tiktok_shop_anti_ban_schema import (
    TikTokShopAntiBanRewriteRequest,
    TikTokShopAntiBanRewriteResponse,
)
from app.schemas.ugc_video_orchestrator_schema import (
    UGCVideoOrchestratorRequest,
    UGCVideoOrchestratorResponse,
)
from app.schemas.dropship_autopilot_schema import (
    DropshipAutopilotRequest,
    DropshipAutopilotResponse,
)
from app.schemas.ugc_video_automation_schema import (
    UGCVideoAutomationRequest,
    UGCVideoAutomationJobResponse,
    UGCVideoAutomationStatusResponse,
)
from app.services.ugc_video_queue_service import UGCVideoQueueDisabled
from app.tenancy.rbac import Permission, enforce_current_permission


router = APIRouter()
anti_ban_agent = AntiBanMasterAgent()
mercado_livre_anti_ban_agent = MercadoLivreAntiBanAgent()
shopee_anti_ban_agent = ShopeeAntiBanAgent()
amazon_brasil_anti_ban_agent = AmazonBrasilAntiBanAgent()
tiktok_shop_anti_ban_agent = TikTokShopAntiBanAgent()
ugc_video_orchestrator_agent = UGCVideoOrchestratorAgent()
ugc_video_automation_agent = UGCVideoAutomationAgent()
dropship_autopilot_agent = DropshipAutopilotAgent()


@router.get("/agents")
def list_agents():

    enforce_current_permission(Permission.AGENTS_EXECUTE)
    return {
        "total": len(agents),
        "agents": [
            agent.profile()
            for agent in agents
        ]
    }


@router.post(
    "/agents/anti-ban/rewrite",
    response_model=AntiBanRewriteResponse,
)
def rewrite_with_anti_ban(data: AntiBanRewriteRequest):
    enforce_current_permission(Permission.AGENTS_EXECUTE)
    return anti_ban_agent.rewrite(
        marketplace=data.marketplace,
        categoria=data.categoria,
        sku_original=data.sku_original,
        titulo=data.titulo,
        descricao=data.descricao,
        palavras_chave=data.palavras_chave,
        motivo_queda_aviso=data.motivo_queda_aviso,
        marca=data.marca,
        comprovante_autenticidade=data.comprovante_autenticidade,
    )


@router.post(
    "/agents/anti-ban/mercado-livre/rewrite",
    response_model=MercadoLivreAntiBanRewriteResponse,
)
def rewrite_with_mercado_livre_anti_ban(data: MercadoLivreAntiBanRewriteRequest):
    enforce_current_permission(Permission.AGENTS_EXECUTE)
    return mercado_livre_anti_ban_agent.rewrite(
        sku=data.sku,
        titulo=data.titulo,
        descricao=data.descricao,
        atributos=data.atributos,
        caracteristica=data.caracteristica,
        compatibilidade=data.compatibilidade,
        atributos_obrigatorios=data.atributos_obrigatorios,
    )


@router.post(
    "/agents/anti-ban/shopee/rewrite",
    response_model=ShopeeAntiBanRewriteResponse,
)
def rewrite_with_shopee_anti_ban(data: ShopeeAntiBanRewriteRequest):
    enforce_current_permission(Permission.AGENTS_EXECUTE)
    return shopee_anti_ban_agent.rewrite(
        sku=data.sku,
        titulo=data.titulo,
        descricao=data.descricao,
        categoria=data.categoria,
        palavras_chave=data.palavras_chave,
        preco=data.preco,
        preco_medio=data.preco_medio,
        imagem_fundo_branco=data.imagem_fundo_branco,
        imagem_tem_texto=data.imagem_tem_texto,
        imagem_tem_logo=data.imagem_tem_logo,
        imagem_tem_marca_dagua=data.imagem_tem_marca_dagua,
        imagem_e_colagem=data.imagem_e_colagem,
    )


@router.post(
    "/agents/anti-ban/amazon-brasil/rewrite",
    response_model=AmazonBrasilAntiBanRewriteResponse,
)
def rewrite_with_amazon_brasil_anti_ban(data: AmazonBrasilAntiBanRewriteRequest):
    enforce_current_permission(Permission.AGENTS_EXECUTE)
    return amazon_brasil_anti_ban_agent.rewrite(
        sku=data.sku,
        titulo=data.titulo,
        descricao=data.descricao,
        keywords=data.keywords,
        marca=data.marca,
        caracteristica=data.caracteristica,
        cor=data.cor,
        tamanho=data.tamanho,
        quantidade=data.quantidade,
        bullets_origem=data.bullets_origem,
    )


@router.post(
    "/agents/anti-ban/tiktok-shop/rewrite",
    response_model=TikTokShopAntiBanRewriteResponse,
)
def rewrite_with_tiktok_shop_anti_ban(data: TikTokShopAntiBanRewriteRequest):
    enforce_current_permission(Permission.AGENTS_EXECUTE)
    return tiktok_shop_anti_ban_agent.rewrite(
        sku=data.sku,
        produto=data.produto,
        descricao=data.descricao,
        categoria=data.categoria,
        keywords=data.keywords,
        roupa_intima=data.roupa_intima,
        modelo_presente=data.modelo_presente,
        produto_saude=data.produto_saude,
        conteudo_antes_depois=data.conteudo_antes_depois,
    )


@router.post(
    "/agents/ugc-video/orchestrate",
    response_model=UGCVideoOrchestratorResponse,
)
def orchestrate_ugc_video(data: UGCVideoOrchestratorRequest):
    enforce_current_permission(Permission.UGC_GENERATE)
    return ugc_video_orchestrator_agent.orchestrate(
        produto=data.produto,
        dor_principal=data.dor_principal,
        beneficios=data.beneficios,
        publico=data.publico,
        marketplace=data.marketplace,
        preco=data.preco,
        tom=data.tom,
    )


@router.post(
    "/agents/ugc-video/auto/jobs",
    response_model=UGCVideoAutomationJobResponse,
    status_code=202,
)
def enqueue_ugc_video_job(data: UGCVideoAutomationRequest):
    enforce_current_permission(Permission.UGC_GENERATE)
    try:
        return ugc_video_automation_agent.enqueue(
            produto=data.produto,
            dor=data.dor,
            beneficios=data.beneficios,
            publico=data.publico,
        )
    except UGCVideoQueueDisabled as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get(
    "/agents/ugc-video/auto/jobs/{job_id}",
    response_model=UGCVideoAutomationStatusResponse,
)
def get_ugc_video_job(job_id: str):
    enforce_current_permission(Permission.UGC_GENERATE)
    return ugc_video_automation_agent.status(job_id)


@router.post(
    "/agents/dropship-autopilot/prepare",
    response_model=DropshipAutopilotResponse,
)
def prepare_dropship_product(data: DropshipAutopilotRequest):
    enforce_current_permission(Permission.AGENTS_EXECUTE)
    return dropship_autopilot_agent.prepare(
        sku_trazpraca=data.sku_trazpraca,
        nome_bruto=data.nome_bruto,
        descricao_bruta=data.descricao_bruta,
        preco_custo=data.preco_custo,
        imagens_url=data.imagens_url,
        categoria=data.categoria,
        ncm=data.ncm,
        cest=data.cest,
        peso_kg=data.peso_kg,
        altura_cm=data.altura_cm,
        largura_cm=data.largura_cm,
        profundidade_cm=data.profundidade_cm,
        marca=data.marca,
        modelo=data.modelo,
        garantia=data.garantia,
        cor=data.cor,
    )
