from pydantic import BaseModel, Field


class TikTokShopAntiBanRewriteRequest(BaseModel):
    sku: str = Field(min_length=1)
    produto: str = Field(min_length=1)
    descricao: str = Field(min_length=1)
    categoria: str | None = None
    keywords: list[str] = Field(default_factory=list)
    roupa_intima: bool = False
    modelo_presente: bool | None = None
    produto_saude: bool = False
    conteudo_antes_depois: bool | None = None


class TikTokShopAntiBanRewriteResponse(BaseModel):
    bloqueado: bool
    motivo_bloqueio: str | None = None
    titulo_viral: str
    descricao_nova: str
    roteiro_15s: str
