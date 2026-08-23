from enum import Enum


class AgentRole(str, Enum):

    CEO = "ceo"

    PRODUCT = "product"

    MARKETING = "marketing"

    SALES = "sales"

    ANALYTICS = "analytics"

    SECURITY = "security"

    COMPLIANCE = "compliance"

    MERCADO_LIVRE_COMPLIANCE = "mercado_livre_compliance"

    SHOPEE_COMPLIANCE = "shopee_compliance"

    AMAZON_BRASIL_COMPLIANCE = "amazon_brasil_compliance"

    TIKTOK_SHOP_COMPLIANCE = "tiktok_shop_compliance"

    UGC_VIDEO_ORCHESTRATOR = "ugc_video_orchestrator"

    UGC_VIDEO_AUTOMATION = "ugc_video_automation"

    DROPSHIP_AUTOPILOT = "dropship_autopilot"
