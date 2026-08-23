from pydantic import BaseModel, Field


class AntiBanRewriteRequest(BaseModel):
    marketplace: str = Field(min_length=1)
    categoria: str = Field(min_length=1)
    sku_original: str = Field(min_length=1)
    titulo: str = Field(min_length=1)
    descricao: str = Field(min_length=1)
    palavras_chave: list[str] = Field(default_factory=list)
    motivo_queda_aviso: str | None = None
    marca: str | None = None
    comprovante_autenticidade: bool = False


class AntiBanRewriteResponse(BaseModel):
    diagnostico: str
    nivel_risco: str
    plano_acao: list[str]
    titulo_novo: str
    descricao_nova: str
    bullet_points: list[str]
