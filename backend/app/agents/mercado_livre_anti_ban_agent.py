from __future__ import annotations

import re
from collections.abc import Mapping


class MercadoLivreAntiBanAgent:
    """Mercado Livre listing compliance remediation agent.

    The agent applies conservative rewrite rules to a supplied SKU. It does not
    guarantee approval by Mercado Livre and it never fabricates attributes,
    compatibility, authenticity, benefits, or technical specifications.
    """

    NAME = "Anti-Ban Mercado Livre"
    ROLE = "Mercado Livre Compliance Rewrite AI"
    DEPARTMENT = "Compliance"
    OBJECTIVE = (
        "Revisar títulos, descrições e atributos de SKUs do Mercado Livre "
        "antes de publicação ou republicação"
    )

    TITLE_MAX_LENGTH = 60
    INTERNAL_ATTRIBUTE_CHECKLIST = ("Marca", "Modelo", "NCM", "Garantia", "Cor")

    FORBIDDEN_PATTERNS = (
        (r"\boriginal\b", "original"),
        (r"\bpromo[cç][aã]o\b", "promoção"),
        (r"\burgente\b", "urgente"),
        (r"\bmelhor\s+pre[cç]o\b", "melhor preço"),
        (r"\boferta\b", "oferta"),
    )

    EXTERNAL_CONTACT_PATTERNS = (
        r"https?://\S+",
        r"www\.\S+",
        r"\b(?:wa\.me|whatsapp)\b[^\n]*",
        r"\binstagram\b[^\n]*",
        r"@[A-Za-z0-9_.]{2,}",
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
        atributos: Mapping[str, str] | None = None,
        caracteristica: str | None = None,
        compatibilidade: str | None = None,
        atributos_obrigatorios: list[str] | None = None,
    ) -> dict:
        normalized_attributes = self._normalize_attributes(atributos or {})

        required_attributes = (
            atributos_obrigatorios
            if atributos_obrigatorios
            else list(self.INTERNAL_ATTRIBUTE_CHECKLIST)
        )
        missing_attributes = self._missing_attributes(
            normalized_attributes,
            required_attributes,
        )

        clean_title = self._sanitize_title(
            titulo,
            compatibilidade=compatibilidade,
        )
        new_title = self._build_title(
            source_title=clean_title,
            attributes=normalized_attributes,
            caracteristica=caracteristica,
        )

        clean_description = self._sanitize_description(descricao)
        new_description = self._build_description(
            sku=sku,
            source_description=clean_description,
            attributes=normalized_attributes,
        )

        return {
            "titulo_novo": new_title,
            "descricao_nova": new_description,
            "atributos_faltantes": missing_attributes,
        }

    def _normalize_attributes(self, attributes: Mapping[str, str]) -> dict[str, str]:
        normalized: dict[str, str] = {}
        for key, value in attributes.items():
            if key is None:
                continue
            normalized_key = self._normalize_key(str(key))
            normalized_value = re.sub(r"\s+", " ", str(value or "")).strip()
            if normalized_key:
                normalized[normalized_key] = normalized_value
        return normalized

    def _normalize_key(self, value: str) -> str:
        value = value.strip().lower()
        translations = str.maketrans("áàâãéèêíìîóòôõúùûç", "aaaaeeeiiioooouuuc")
        return value.translate(translations)

    def _missing_attributes(
        self,
        attributes: Mapping[str, str],
        required_attributes: list[str],
    ) -> list[str]:
        missing = []
        for attribute in required_attributes:
            key = self._normalize_key(attribute)
            if not attributes.get(key, "").strip():
                missing.append(attribute)
        return missing

    def _sanitize_title(self, title: str, *, compatibilidade: str | None) -> str:
        value = re.sub(r"\s+", " ", (title or "").strip())

        # "Original" is not blindly converted to compatibility because doing so
        # can make a genuine product factually incorrect. When compatibility is
        # explicitly supplied, use it; otherwise remove the unsupported claim.
        if re.search(r"\boriginal\b", value, flags=re.IGNORECASE):
            replacement = ""
            if compatibilidade and compatibilidade.strip():
                replacement = f"Compatível com {compatibilidade.strip()}"
            value = re.sub(
                r"\boriginal\b",
                replacement,
                value,
                flags=re.IGNORECASE,
            )

        for pattern, label in self.FORBIDDEN_PATTERNS:
            if label == "original":
                continue
            value = re.sub(pattern, "", value, flags=re.IGNORECASE)

        value = self._remove_external_contacts(value)
        value = re.sub(r"\s{2,}", " ", value)
        value = re.sub(r"\s+([,.;:])", r"\1", value)
        return value.strip(" -_,;:")

    def _build_title(
        self,
        *,
        source_title: str,
        attributes: Mapping[str, str],
        caracteristica: str | None,
    ) -> str:
        brand = attributes.get("marca", "").strip()
        model = attributes.get("modelo", "").strip()
        characteristic = re.sub(r"\s+", " ", (caracteristica or "").strip())

        core = source_title
        for removable in (brand, model):
            if removable:
                core = re.sub(
                    rf"\b{re.escape(removable)}\b",
                    "",
                    core,
                    flags=re.IGNORECASE,
                )
        core = re.sub(r"\s{2,}", " ", core).strip(" -_,;:")

        # Conservative ML structure: Brand + product + characteristic + model.
        # Color is intentionally not forced into the title; it belongs in
        # attributes/variations when applicable.
        candidates = [brand, core, characteristic, model]
        parts: list[str] = []
        seen: set[str] = set()
        for item in candidates:
            item = re.sub(r"\s+", " ", item).strip(" -_,;:")
            if not item:
                continue
            marker = item.casefold()
            if marker in seen:
                continue
            seen.add(marker)
            parts.append(item)

        title = " ".join(parts)
        title = re.sub(r"\s+", " ", title).strip()
        if len(title) > self.TITLE_MAX_LENGTH:
            title = title[: self.TITLE_MAX_LENGTH].rstrip(" -_,;:")
        return title

    def _sanitize_description(self, description: str) -> str:
        value = description or ""
        value = self._remove_external_contacts(value)
        for pattern, label in self.FORBIDDEN_PATTERNS:
            if label == "original":
                value = re.sub(pattern, "", value, flags=re.IGNORECASE)
            else:
                value = re.sub(pattern, "", value, flags=re.IGNORECASE)
        value = re.sub(r"[ \t]{2,}", " ", value)
        value = re.sub(r"\s+([,.;:])", r"\1", value)
        value = re.sub(r"\n{3,}", "\n\n", value)
        return value.strip(" -_,;:\n")

    def _remove_external_contacts(self, value: str) -> str:
        for pattern in self.EXTERNAL_CONTACT_PATTERNS:
            value = re.sub(pattern, "", value, flags=re.IGNORECASE)
        return value

    def _build_description(
        self,
        *,
        sku: str,
        source_description: str,
        attributes: Mapping[str, str],
    ) -> str:
        benefits = self._extract_benefits(source_description)
        bullet_lines = [f"• {item}" for item in benefits]

        technical_lines = [f"SKU: {sku or 'Não informado'}"]
        preferred_order = ["marca", "modelo", "ncm", "garantia", "cor"]
        labels = {
            "marca": "Marca",
            "modelo": "Modelo",
            "ncm": "NCM",
            "garantia": "Garantia",
            "cor": "Cor",
        }
        for key in preferred_order:
            value = attributes.get(key, "").strip()
            if value:
                technical_lines.append(f"{labels[key]}: {value}")

        for key, value in attributes.items():
            if key in preferred_order or not value.strip():
                continue
            technical_lines.append(f"{key.replace('_', ' ').title()}: {value}")

        return (
            "\n".join(bullet_lines)
            + "\n\nFICHA TÉCNICA\n"
            + "\n".join(technical_lines)
        )

    def _extract_benefits(self, description: str) -> list[str]:
        candidates = [
            re.sub(r"\s+", " ", item).strip(" -•\t")
            for item in re.split(r"(?<=[.!?])\s+|\n+", description)
        ]
        candidates = [item for item in candidates if item]

        benefits: list[str] = []
        for item in candidates:
            if len(benefits) == 5:
                break
            benefits.append(item.rstrip("."))

        placeholders = (
            "Benefício principal não informado no SKU original",
            "Benefício de uso não informado no SKU original",
            "Benefício de compatibilidade não informado no SKU original",
            "Benefício de material ou construção não informado no SKU original",
            "Benefício adicional não informado no SKU original",
        )
        for placeholder in placeholders:
            if len(benefits) == 5:
                break
            benefits.append(placeholder)

        return benefits[:5]
