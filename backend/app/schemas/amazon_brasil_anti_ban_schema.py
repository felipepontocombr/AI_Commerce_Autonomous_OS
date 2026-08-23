from pydantic import BaseModel, ConfigDict, Field


class AmazonBrasilAntiBanRewriteRequest(BaseModel):
    sku: str = Field(min_length=1)
    titulo: str = Field(min_length=1)
    descricao: str = Field(min_length=1)
    keywords: list[str] = Field(default_factory=list)
    marca: str | None = None
    caracteristica: str | None = None
    cor: str | None = None
    tamanho: str | None = None
    quantidade: str | None = None
    bullets_origem: list[str] = Field(default_factory=list)


class AmazonBrasilAntiBanRewriteResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    titulo_novo: str
    cinco_bullets: list[str] = Field(alias="5_bullets")
    descricao_html: str
