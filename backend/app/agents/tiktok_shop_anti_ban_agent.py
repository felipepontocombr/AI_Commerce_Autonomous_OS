from __future__ import annotations

import re
from collections.abc import Iterable


class TikTokShopAntiBanAgent:
    """TikTok Shop listing and UGC copy compliance remediation agent."""

    NAME = "Anti-Ban TikTok Shop"
    ROLE = "TikTok Shop Compliance Rewrite AI"
    DEPARTMENT = "Compliance"
    OBJECTIVE = "Revisar SKUs e copy UGC para reduzir risco de política no TikTok Shop"

    TITLE_MAX_LENGTH = 34
    FORBIDDEN_PATTERNS = (
        r"\bmelhor\b",
        r"\bn[º°o]\s*1\b",
        r"\bn[uú]mero\s*1\b",
        r"\bmelhor\s+que\s+[^,.;:!?\n]+",
    )
    BLOCKED_CATEGORY_TOKENS = (
        "arma",
        "armas",
        "adulto",
        "produto adulto",
        "conteúdo adulto",
        "conteudo adulto",
    )

    def profile(self) -> dict:
        return {
            "name": self.NAME,
            "role": self.ROLE,
            "department": self.DEPARTMENT,
            "objective": self.OBJECTIVE,
            "status": "active",
        }

    def rewrite(
        self,
        *,
        sku: str,
        produto: str,
        descricao: str,
        categoria: str | None = None,
        keywords: Iterable[str] | None = None,
        roupa_intima: bool = False,
        modelo_presente: bool | None = None,
        produto_saude: bool = False,
        conteudo_antes_depois: bool | None = None,
    ) -> dict:
        block_reason = self._block_reason(
            categoria=categoria,
            roupa_intima=roupa_intima,
            modelo_presente=modelo_presente,
            produto_saude=produto_saude,
            conteudo_antes_depois=conteudo_antes_depois,
        )
        if block_reason:
            return {
                "bloqueado": True,
                "motivo_bloqueio": block_reason,
                "titulo_viral": "",
                "descricao_nova": "",
                "roteiro_15s": "",
            }

        clean_product = self._sanitize(produto)
        clean_description = self._sanitize(descricao)
        keyword_list = [self._hashtag_token(item) for item in (keywords or [])]
        keyword_list = [item for item in keyword_list if item]

        title = self._viral_title(clean_product)
        hashtags = self._three_hashtags(keyword_list)
        description = self._description(clean_description, hashtags)
        script = self._script(clean_product, clean_description)
        return {
            "bloqueado": False,
            "motivo_bloqueio": None,
            "titulo_viral": title,
            "descricao_nova": description,
            "roteiro_15s": script,
        }

    def _block_reason(
        self,
        *,
        categoria: str | None,
        roupa_intima: bool,
        modelo_presente: bool | None,
        produto_saude: bool,
        conteudo_antes_depois: bool | None,
    ) -> str | None:
        normalized_category = (categoria or "").casefold()
        if any(token in normalized_category for token in self.BLOCKED_CATEGORY_TOKENS):
            return "Categoria marcada como proibida pelo perfil interno do TikTok Shop."
        if roupa_intima and modelo_presente is not True:
            return "Roupa íntima exige validação visual com modelo presente antes da publicação."
        if produto_saude and conteudo_antes_depois is True:
            return "Produto de saúde com conteúdo de antes/depois está bloqueado pelo perfil interno."
        return None

    def _sanitize(self, value: str) -> str:
        output = re.sub(r"\s+", " ", (value or "").strip())
        for pattern in self.FORBIDDEN_PATTERNS:
            output = re.sub(pattern, "", output, flags=re.IGNORECASE)
        output = re.sub(r"\s+([,.;:])", r"\1", output)
        return output.strip(" -_,;:")

    def _viral_title(self, product: str) -> str:
        prefix = "Viral do TikTok: "
        base = product or "Produto em destaque"
        title = prefix + base
        if len(title) > self.TITLE_MAX_LENGTH:
            available = max(1, self.TITLE_MAX_LENGTH - len(prefix))
            title = prefix + base[:available].rstrip(" -_,;:")
        return title[: self.TITLE_MAX_LENGTH].rstrip(" -_,;:")

    def _description(self, description: str, hashtags: list[str]) -> str:
        core = description or "Confira os detalhes do produto no anúncio."
        return f"{core} {' '.join(hashtags)} Compre na live!"

    def _script(self, product: str, description: str) -> str:
        fact = self._first_sentence(description)
        if not fact:
            fact = "confere os detalhes no anúncio"
        return (
            f"0-3s: 'Olha esse {product}, tá aparecendo muito por aqui.' "
            f"3-10s: 'O que me chamou atenção: {fact.rstrip('.')}.' "
            "10-15s: 'Se fez sentido pra você, confere na live e veja os detalhes.'"
        )

    def _three_hashtags(self, keywords: list[str]) -> list[str]:
        tags = []
        for token in keywords:
            tag = f"#{token}"
            if tag not in tags:
                tags.append(tag)
            if len(tags) == 3:
                return tags
        for fallback in ("#achadinhos", "#trend", "#tiktokshop"):
            if fallback not in tags:
                tags.append(fallback)
            if len(tags) == 3:
                break
        return tags

    def _hashtag_token(self, value: str) -> str:
        clean = self._sanitize(value).casefold()
        clean = re.sub(r"[^a-z0-9à-ÿ]+", "", clean)
        return clean[:40]

    def _first_sentence(self, value: str) -> str:
        match = re.split(r"(?<=[.!?])\s+|\n+", value or "", maxsplit=1)
        return self._sanitize(match[0]) if match and match[0] else ""
