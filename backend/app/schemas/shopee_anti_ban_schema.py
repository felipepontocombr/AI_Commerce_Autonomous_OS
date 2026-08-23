from pydantic import BaseModel, Field


class ShopeeAntiBanRewriteRequest(BaseModel):
    sku: str = Field(min_length=1)
    titulo: str = Field(min_length=1)
    descricao: str = Field(min_length=1)
    categoria: str | None = None
    palavras_chave: list[str] = Field(default_factory=list)
    preco: float | None = None
    preco_medio: float | None = None
    imagem_fundo_branco: bool | None = None
    imagem_tem_texto: bool | None = None
    imagem_tem_logo: bool | None = None
    imagem_tem_marca_dagua: bool | None = None
    imagem_e_colagem: bool | None = None


class ShopeeAntiBanRewriteResponse(BaseModel):
    titulo_variacoes: list[str]
    descricao_nova: str
    alertas: list[str]
