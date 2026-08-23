from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class DropshipAutopilotRequest(BaseModel):
    sku_trazpraca: str = Field(min_length=1, max_length=255)
    nome_bruto: str = Field(min_length=1, max_length=500)
    descricao_bruta: str = Field(min_length=1)
    preco_custo: float = Field(ge=0)
    imagens_url: list[str] = Field(default_factory=list)
    categoria: str = Field(min_length=1, max_length=255)

    # Optional verified facts. They are intentionally optional because the
    # TrazPraCa spreadsheet may not contain them. The orchestrator never
    # fabricates fiscal/logistics values when they are absent.
    ncm: str | None = None
    cest: str | None = None
    peso_kg: float | None = Field(default=None, gt=0)
    altura_cm: float | None = Field(default=None, gt=0)
    largura_cm: float | None = Field(default=None, gt=0)
    profundidade_cm: float | None = Field(default=None, gt=0)
    marca: str | None = None
    modelo: str | None = None
    garantia: str | None = None
    cor: str | None = None


class DropshipAutopilotResponse(BaseModel):
    sku_interno: str
    dados_fiscais: dict[str, Any]
    ml: dict[str, Any]
    shopee: dict[str, Any]
    amazon: dict[str, Any]
    tiktok: dict[str, Any]
    prompts_imagem: list[str] = Field(min_length=3, max_length=3)
    prompts_video_ugc: dict[str, Any]
    compliance: dict[str, Any]
    pendencias: list[str]
    status: str
