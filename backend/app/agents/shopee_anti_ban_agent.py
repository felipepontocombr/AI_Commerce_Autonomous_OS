from __future__ import annotations

import re
from collections.abc import Iterable


class ShopeeAntiBanAgent:
    """Shopee listing compliance remediation agent.

    Applies the project's internal Shopee rewrite profile. The agent does not
    guarantee marketplace approval and does not invent product properties.
    Image and price rules are surfaced as validation alerts when the necessary
    evidence is not supplied.
    """

    NAME = "Anti-Ban Shopee"
    ROLE = "Shopee Compliance Rewrite AI"
    DEPARTMENT = "Compliance"
    OBJECTIVE = "Revisar SKUs para reduzir risco de política na Shopee"

    TITLE_FORBIDDEN = (
        r"\bgr[aá]tis\b",
        r"\bpresente\b",
        r"\bpromo[cç][aã]o\b",
        r"\bdesconto\b",
    )
    DESCRIPTION_FORBIDDEN = (
        r"https?://\S+",
        r"www\.\S+",
        r"\bchama\s+no\s+chat\b",
        r"\bme\s+chama\b",
    )
    EMOJI_PATTERN = re.compile(
        "["
        "\U0001F1E0-\U0001F1FF"
        "\U0001F300-\U0001FAFF"
        "\U00002700-\U000027BF"
        "\U00002600-\U000026FF"
        "]+",
        flags=re.UNICODE,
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
        categoria: str | None = None,
        palavras_chave: Iterable[str] | None = None,
        preco: float | None = None,
        preco_medio: float | None = None,
        imagem_fundo_branco: bool | None = None,
        imagem_tem_texto: bool | None = None,
        imagem_tem_logo: bool | None = None,
        imagem_tem_marca_dagua: bool | None = None,
        imagem_e_colagem: bool | None = None,
    ) -> dict:
        keywords = [
            self._clean_spaces(item)
            for item in (palavras_chave or [])
            if isinstance(item, str) and self._clean_spaces(item)
        ]
        clean_title = self._sanitize_title(titulo)
        clean_description = self._sanitize_description(descricao, categoria=categoria)

        titles = self._title_variations(clean_title, keywords)
        description = self._format_description(clean_description, sku=sku)
        alerts = self._build_alerts(
            preco=preco,
            preco_medio=preco_medio,
            imagem_fundo_branco=imagem_fundo_branco,
            imagem_tem_texto=imagem_tem_texto,
            imagem_tem_logo=imagem_tem_logo,
            imagem_tem_marca_dagua=imagem_tem_marca_dagua,
            imagem_e_colagem=imagem_e_colagem,
        )
        return {
            "titulo_variacoes": titles,
            "descricao_nova": description,
            "alertas": alerts,
        }

    def _sanitize_title(self, title: str) -> str:
        value = self.EMOJI_PATTERN.sub("", title or "")
        for pattern in self.TITLE_FORBIDDEN:
            value = re.sub(pattern, "", value, flags=re.IGNORECASE)
        return self._clean_punctuation(value)

    def _sanitize_description(self, description: str, *, categoria: str | None) -> str:
        value = description or ""
        for pattern in self.DESCRIPTION_FORBIDDEN:
            value = re.sub(pattern, "", value, flags=re.IGNORECASE)
        value = re.sub(
            r"\bmelhor\s+que\s+[\wÀ-ÿ._-]+",
            "",
            value,
            flags=re.IGNORECASE,
        )
        value = re.sub(
            r"\b(?:concorrente|outra\s+loja|outras\s+lojas)\b[^.!?\n]*",
            "",
            value,
            flags=re.IGNORECASE,
        )
        if self._is_health_beauty(categoria):
            value = re.sub(r"\bemagrece\b", "auxilia", value, flags=re.IGNORECASE)
            value = re.sub(r"\bemagrecer\b", "auxiliar", value, flags=re.IGNORECASE)
        return self._clean_multiline(value)

    def _title_variations(self, base: str, keywords: list[str]) -> list[str]:
        candidates = [base]
        for keyword in keywords[:4]:
            if not keyword:
                continue
            candidates.append(f"{base} {keyword}" if base else keyword)
            candidates.append(f"{keyword} {base}" if base else keyword)

        output: list[str] = []
        seen: set[str] = set()
        for candidate in candidates:
            clean = self._sanitize_title(candidate)
            marker = clean.casefold()
            if not clean or marker in seen:
                continue
            seen.add(marker)
            output.append(clean)
            if len(output) == 3:
                break

        fallbacks = ("Uso diário", "Prático", "Versátil")
        for suffix in fallbacks:
            if len(output) == 3:
                break
            candidate = self._sanitize_title(f"{base} {suffix}")
            if candidate.casefold() not in seen:
                seen.add(candidate.casefold())
                output.append(candidate)
        return output[:3]

    def _format_description(self, description: str, *, sku: str) -> str:
        sentences = [
            self._clean_spaces(item)
            for item in re.split(r"(?<=[.!?])\s+|\n+", description)
            if self._clean_spaces(item)
        ]
        if not sentences:
            sentences = ["Detalhes do produto não informados no SKU original."]

        paragraphs = []
        for item in sentences[:3]:
            paragraphs.append(f"✅ {item.rstrip('.') }.")
        paragraphs.append(f"SKU: {sku or 'Não informado'}")
        return "\n\n".join(paragraphs)

    def _build_alerts(
        self,
        *,
        preco: float | None,
        preco_medio: float | None,
        imagem_fundo_branco: bool | None,
        imagem_tem_texto: bool | None,
        imagem_tem_logo: bool | None,
        imagem_tem_marca_dagua: bool | None,
        imagem_e_colagem: bool | None,
    ) -> list[str]:
        alerts: list[str] = []
        image_checks = {
            "fundo branco": imagem_fundo_branco,
            "ausência de texto": None if imagem_tem_texto is None else not imagem_tem_texto,
            "ausência de logo": None if imagem_tem_logo is None else not imagem_tem_logo,
            "ausência de marca d'água": None if imagem_tem_marca_dagua is None else not imagem_tem_marca_dagua,
            "ausência de colagem": None if imagem_e_colagem is None else not imagem_e_colagem,
        }
        for label, passed in image_checks.items():
            if passed is False:
                alerts.append(f"Imagem não atende ao perfil interno: {label}.")
            elif passed is None:
                alerts.append(f"Validar imagem antes de publicar: {label} não comprovado.")

        if preco is None or preco_medio is None:
            alerts.append("Validar preço: média de mercado/limiar de análise não informado.")
        elif preco_medio > 0 and preco < preco_medio:
            alerts.append(
                "Preço abaixo da média informada; revisar antes de publicar para evitar análise adicional."
            )
        return alerts

    def _is_health_beauty(self, category: str | None) -> bool:
        value = (category or "").casefold()
        return any(token in value for token in ("saúde", "saude", "beleza", "cosmético", "cosmetico"))

    def _clean_spaces(self, value: str) -> str:
        return re.sub(r"\s+", " ", (value or "").strip())

    def _clean_punctuation(self, value: str) -> str:
        value = self._clean_spaces(value)
        value = re.sub(r"\s+([,.;:])", r"\1", value)
        return value.strip(" -_,;:")

    def _clean_multiline(self, value: str) -> str:
        value = re.sub(r"[ \t]{2,}", " ", value)
        value = re.sub(r"\n{3,}", "\n\n", value)
        value = re.sub(r"\s+([,.;:])", r"\1", value)
        return value.strip(" -_,;:\n")
