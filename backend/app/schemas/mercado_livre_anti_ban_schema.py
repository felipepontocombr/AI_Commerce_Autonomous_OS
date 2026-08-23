from pydantic import BaseModel, Field


class MercadoLivreAntiBanRewriteRequest(BaseModel):
    sku: str = Field(min_length=1)
    titulo: str = Field(min_length=1)
    descricao: str = Field(min_length=1)
    atributos: dict[str, str] = Field(default_factory=dict)
    caracteristica: str | None = None
    compatibilidade: str | None = None
    atributos_obrigatorios: list[str] | None = None


class MercadoLivreAntiBanRewriteResponse(BaseModel):
    titulo_novo: str
    descricao_nova: str
    atributos_faltantes: list[str]
