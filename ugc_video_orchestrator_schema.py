from typing import Literal

from pydantic import BaseModel, Field


UGCObjective = Literal[
    "HOOK",
    "DOR",
    "SOLUCAO",
    "PROVA",
    "BENEFICIO",
    "PROVA_SOCIAL",
    "URGENCIA",
    "CTA",
]


class UGCVideoOrchestratorRequest(BaseModel):
    produto: str = Field(min_length=1)
    dor_principal: str = Field(min_length=1)
    beneficios: list[str] = Field(min_length=3, max_length=3)
    publico: str = Field(min_length=1)
    marketplace: str = Field(min_length=1)
    preco: str = Field(min_length=1)
    tom: str = Field(min_length=1)


class UGCVideoScene(BaseModel):
    numero: int = Field(ge=1, le=8)
    objetivo: UGCObjective
    fala_8s: str = Field(min_length=1)
    acao_visual: str = Field(min_length=1)


class UGCVideoOrchestratorResponse(BaseModel):
    produto: str
    roteiro_8_cenas: list[UGCVideoScene] = Field(min_length=8, max_length=8)
    prompts_gemini: dict[str, str]
    codigo_python_juncao: str
    instrucoes_execucao: list[str]
