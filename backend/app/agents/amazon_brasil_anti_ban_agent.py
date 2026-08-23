from __future__ import annotations

import html
import re
from collections.abc import Iterable


class AmazonBrasilAntiBanAgent:
    """Amazon Brasil listing compliance remediation agent.

    Produces conservative copy using only supplied SKU facts. Image requirements
    are not asserted as satisfied unless metadata is supplied separately.
    """

    NAME = "Anti-Ban Amazon Brasil"
    ROLE = "Amazon Brasil Compliance Rewrite AI"
    DEPARTMENT = "Compliance"
    OBJECTIVE = "Revisar SKUs para reduzir risco de política na Amazon Brasil"

    TITLE_MAX_LENGTH = 200
    FORBIDDEN_PATTERNS = (
        r"\bamazon\b",
        r"\benvio\s+r[aá]pido\b",
        r"\bmelhor\s+que\s+[^,.;:!?\n]+",
        r"https?://\S+",
        r"www\.\S+",
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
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
        titulo: str,
        descricao: str,
        keywords: Iterable[str] | None = None,
        marca: str | None = None,
        caracteristica: str | None = None,
        cor: str | None = None,
        tamanho: str | None = None,
        quantidade: str | None = None,
        bullets_origem: Iterable[str] | None = None,
    ) -> dict:
        clean_description = self._sanitize(descricao)
        clean_title_source = self._sanitize(titulo)
        keyword_list = [
            self._clean_spaces(self._sanitize(item))
            for item in (keywords or [])
            if isinstance(item, str) and self._clean_spaces(self._sanitize(item))
        ]
        title = self._build_title(
            source=clean_title_source,
            marca=marca,
            caracteristica=caracteristica,
            cor=cor,
            tamanho=tamanho,
            quantidade=quantidade,
            keywords=keyword_list,
        )
        bullets = self._build_bullets(
            description=clean_description,
            supplied=list(bullets_origem or []),
            keywords=keyword_list,
        )
        description_html = self._build_html(
            description=clean_description,
            bullets=bullets,
            sku=sku,
        )
        return {
            "titulo_novo": title,
            "5_bullets": bullets,
            "descricao_html": description_html,
        }

    def _sanitize(self, value: str) -> str:
        output = value or ""
        for pattern in self.FORBIDDEN_PATTERNS:
            output = re.sub(pattern, "", output, flags=re.IGNORECASE)
        output = re.sub(r"\s{2,}", " ", output)
        output = re.sub(r"\s+([,.;:])", r"\1", output)
        return output.strip(" -_,;:\n")

    def _build_title(
        self,
        *,
        source: str,
        marca: str | None,
        caracteristica: str | None,
        cor: str | None,
        tamanho: str | None,
        quantidade: str | None,
        keywords: list[str],
    ) -> str:
        supplied = [marca, source, caracteristica, cor, tamanho, quantidade]
        if keywords:
            supplied.append(keywords[0])
        parts: list[str] = []
        seen: set[str] = set()
        for value in supplied:
            clean = self._clean_spaces(self._sanitize(value or ""))
            if not clean:
                continue
            marker = clean.casefold()
            if marker in seen:
                continue
            seen.add(marker)
            parts.append(clean)
        title = " ".join(parts)
        if self._looks_like_caps_lock(title):
            title = self._soft_title_case(title)
        if len(title) > self.TITLE_MAX_LENGTH:
            title = title[: self.TITLE_MAX_LENGTH].rstrip(" -_,;:")
        return title

    def _build_bullets(
        self,
        *,
        description: str,
        supplied: list[str],
        keywords: list[str],
    ) -> list[str]:
        source_items = [self._sanitize(item) for item in supplied if self._sanitize(item)]
        source_items.extend(
            self._clean_spaces(item).rstrip(".")
            for item in re.split(r"(?<=[.!?])\s+|\n+", description)
            if self._clean_spaces(item)
        )

        labels = ["BENEFÍCIO", "MATERIAL", "USO", "DETALHES", "INFORMAÇÕES"]
        bullets: list[str] = []
        for index in range(5):
            text = source_items[index] if index < len(source_items) else "Não informado no SKU original"
            if index == 4 and keywords and text == "Não informado no SKU original":
                text = f"Palavras-chave fornecidas: {', '.join(keywords[:3])}"
            bullets.append(f"{labels[index]}: {text}")
        return bullets

    def _build_html(self, *, description: str, bullets: list[str], sku: str) -> str:
        safe_description = html.escape(description or "Detalhes do produto não informados no SKU original.")
        safe_sku = html.escape(sku or "Não informado")
        items = "".join(f"<li>{html.escape(item)}</li>" for item in bullets)
        return (
            f"<p>{safe_description}</p>"
            f"<ul>{items}</ul>"
            f"<p><strong>SKU:</strong> {safe_sku}</p>"
        )

    def _looks_like_caps_lock(self, value: str) -> bool:
        letters = [char for char in value if char.isalpha()]
        if len(letters) < 4:
            return False
        uppercase = sum(1 for char in letters if char.isupper())
        return uppercase / len(letters) > 0.8

    def _soft_title_case(self, value: str) -> str:
        words = []
        for word in value.split():
            if len(word) <= 4 and any(char.isdigit() for char in word):
                words.append(word.upper())
            else:
                words.append(word.capitalize())
        return " ".join(words)

    def _clean_spaces(self, value: str) -> str:
        return re.sub(r"\s+", " ", (value or "").strip())
