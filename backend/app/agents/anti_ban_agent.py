from __future__ import annotations

import re
from typing import Iterable


class AntiBanMasterAgent:
    """Compliance remediation agent for marketplace listing copy.

    The agent applies the project's internal content rules without claiming
    that a marketplace will approve a listing. It never invents brand,
    authenticity evidence, product benefits, usage instructions, or box
    contents that are absent from the supplied SKU data.
    """

    NAME = "Anti-Ban Master"
    ROLE = "Marketplace Compliance Rewrite AI"
    DEPARTMENT = "Compliance"
    OBJECTIVE = (
        "Diagnosticar e reescrever SKUs para reduzir risco de política em "
        "Mercado Livre, Shopee, Amazon BR e TikTok Shop"
    )

    SUPPORTED_MARKETPLACES = {
        "mercado livre",
        "mercado_livre",
        "shopee",
        "amazon br",
        "amazon_br",
        "tiktok shop",
        "tiktok_shop",
    }

    PROMISE_PATTERNS = (
        r"\bmelhor\b",
        r"\bcura\b",
        r"\bcurar\b",
        r"\bgarante\b",
        r"\bgarantido\b",
        r"\bn[º°o]\s*1\b",
        r"\bn[uú]mero\s*1\b",
    )
    AUTHENTICITY_PATTERNS = (
        r"\boriginal\b",
        r"\bgenu[ií]no\b",
        r"\bgenu[ií]na\b",
    )

    INTERNAL_RULES = (
        "Sem promessas absolutas ou superlativos não comprovados; "
        "não usar 'original' ou 'genuíno' sem comprovação; título-alvo "
        "entre 60 e 80 caracteres quando os dados fornecidos permitirem; "
        "descrição estruturada em ficha técnica, benefícios informados, "
        "como usar e conteúdo da embalagem; imagens devem ser validadas "
        "separadamente para marca d'água, logos de outros marketplaces e "
        "excesso de texto."
    )

    def profile(self):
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
        marketplace: str,
        categoria: str,
        sku_original: str,
        titulo: str,
        descricao: str,
        palavras_chave: Iterable[str] | None = None,
        motivo_queda_aviso: str | None = None,
        marca: str | None = None,
        comprovante_autenticidade: bool = False,
    ) -> dict:
        keywords = [
            item.strip()
            for item in (palavras_chave or [])
            if isinstance(item, str) and item.strip()
        ]
        marketplace_normalized = self._normalize_marketplace(marketplace)

        findings = []
        findings.extend(self._find_risky_terms(titulo, "título"))
        findings.extend(self._find_risky_terms(descricao, "descrição"))
        for keyword in keywords:
            findings.extend(self._find_risky_terms(keyword, "palavra-chave"))

        if motivo_queda_aviso and motivo_queda_aviso.strip():
            findings.append(
                "Há motivo de queda/aviso informado e ele exige revisão antes "
                "de nova publicação."
            )

        if len(titulo.strip()) < 60:
            findings.append("Título abaixo da faixa interna de 60 caracteres.")
        elif len(titulo.strip()) > 80:
            findings.append("Título acima da faixa interna de 80 caracteres.")

        if marketplace_normalized not in self.SUPPORTED_MARKETPLACES:
            findings.append(
                "Marketplace fora da matriz explícita do agente; aplicar revisão "
                "humana das regras específicas antes de publicar."
            )

        if not marca:
            findings.append(
                "Marca não informada; o agente não inventará marca para completar "
                "o título."
            )

        clean_title = self._sanitize_text(
            titulo,
            comprovante_autenticidade=comprovante_autenticidade,
        )
        clean_description = self._sanitize_text(
            descricao,
            comprovante_autenticidade=comprovante_autenticidade,
        )
        clean_keywords = [
            self._sanitize_text(
                keyword,
                comprovante_autenticidade=comprovante_autenticidade,
            )
            for keyword in keywords
        ]
        clean_keywords = [item for item in clean_keywords if item]

        safe_title = self._build_title(
            clean_title,
            categoria=categoria,
            keywords=clean_keywords,
            marca=marca,
        )
        description_new, usage, package = self._build_description(
            categoria=categoria,
            sku=sku_original,
            description=clean_description,
        )
        bullets = self._build_bullets(
            categoria=categoria,
            description=clean_description,
            keywords=clean_keywords,
            usage=usage,
            package=package,
        )

        risk = self._risk_level(findings, motivo_queda_aviso)
        diagnostic = self._diagnostic(findings)
        plan = self._action_plan(risk, marketplace_normalized)

        return {
            "diagnostico": diagnostic,
            "nivel_risco": risk,
            "plano_acao": plan,
            "titulo_novo": safe_title,
            "descricao_nova": description_new,
            "bullet_points": bullets,
        }

    def _normalize_marketplace(self, marketplace: str) -> str:
        return re.sub(r"\s+", " ", (marketplace or "").strip().lower())

    def _find_risky_terms(self, text: str, field: str) -> list[str]:
        value = text or ""
        findings = []
        if self._matches_any(value, self.PROMISE_PATTERNS):
            findings.append(
                f"{field.capitalize()} contém promessa/superlativo de risco."
            )
        if self._matches_any(value, self.AUTHENTICITY_PATTERNS):
            findings.append(
                f"{field.capitalize()} contém alegação de autenticidade que "
                "requer comprovação."
            )
        return findings

    def _sanitize_text(
        self,
        text: str,
        *,
        comprovante_autenticidade: bool,
    ) -> str:
        value = re.sub(r"\s+", " ", (text or "").strip())
        for pattern in self.PROMISE_PATTERNS:
            value = re.sub(pattern, "", value, flags=re.IGNORECASE)
        if not comprovante_autenticidade:
            for pattern in self.AUTHENTICITY_PATTERNS:
                value = re.sub(pattern, "", value, flags=re.IGNORECASE)
        value = re.sub(r"\s+([,.;:])", r"\1", value)
        value = re.sub(r"\s{2,}", " ", value)
        value = re.sub(r"([,;:]){2,}", r"\1", value)
        return value.strip(" -_,;:")

    def _build_title(
        self,
        original: str,
        *,
        categoria: str,
        keywords: list[str],
        marca: str | None,
    ) -> str:
        candidates = []
        for item in [keywords[0] if keywords else "", original, categoria, marca or ""]:
            item = re.sub(r"\s+", " ", (item or "").strip())
            if item and item.lower() not in {value.lower() for value in candidates}:
                candidates.append(item)

        title = " - ".join(candidates)
        title = re.sub(r"\s+", " ", title).strip(" -")
        if len(title) > 80:
            title = title[:80].rstrip(" -_,;:")
        return title

    def _build_description(
        self,
        *,
        categoria: str,
        sku: str,
        description: str,
    ) -> tuple[str, str, str]:
        usage = self._extract_sentence(
            description,
            ("como usar", "modo de uso", "usar", "utilizar", "aplicar", "instalar"),
        )
        package = self._extract_sentence(
            description,
            ("acompanha", "conteúdo", "conteudo", "vem com", "inclui", "kit"),
        )
        benefit = self._first_sentence(description)

        usage_line = usage or "Modo de uso não informado no SKU original."
        package_line = package or "Conteúdo da embalagem não informado no SKU original."
        benefit_line = benefit or "Benefícios não informados no SKU original."

        structured = (
            "FICHA TÉCNICA\n"
            f"Categoria: {categoria or 'Não informada'}\n"
            f"SKU: {sku or 'Não informado'}\n\n"
            "BENEFÍCIOS\n"
            f"{benefit_line}\n\n"
            "COMO USAR\n"
            f"{usage_line}\n\n"
            "O QUE VEM NA CAIXA\n"
            f"{package_line}"
        )
        return structured, usage_line, package_line

    def _build_bullets(
        self,
        *,
        categoria: str,
        description: str,
        keywords: list[str],
        usage: str,
        package: str,
    ) -> list[str]:
        first_sentence = self._first_sentence(description)
        keyword_summary = ", ".join(keywords[:3])
        return [
            f"Categoria: {categoria or 'não informada'}",
            first_sentence or "Características principais não informadas no SKU original.",
            (
                f"Palavras-chave informadas: {keyword_summary}"
                if keyword_summary
                else "Palavras-chave não informadas no SKU original."
            ),
            f"Como usar: {usage}",
            f"Conteúdo da embalagem: {package}",
        ]

    def _risk_level(
        self,
        findings: list[str],
        motivo_queda_aviso: str | None,
    ) -> str:
        if motivo_queda_aviso and motivo_queda_aviso.strip():
            return "VERMELHO"
        if any(
            "promessa" in finding.lower() or "autenticidade" in finding.lower()
            for finding in findings
        ):
            return "VERMELHO"
        if findings:
            return "AMARELO"
        return "VERDE"

    def _diagnostic(self, findings: list[str]) -> str:
        if not findings:
            return (
                "Nenhuma violação foi detectada pelas regras internas configuradas. "
                "A aprovação final ainda depende da política vigente do marketplace."
            )
        unique = list(dict.fromkeys(findings))
        return " ".join(unique) + (
            " Conteúdo reescrito sem inventar comprovações ou atributos. "
            "A aprovação final depende da política vigente do marketplace."
        )

    def _action_plan(self, risk: str, marketplace: str) -> list[str]:
        return [
            "Substituir o texto de risco pela saída segura e revisar os dados factuais do SKU.",
            "Validar imagens separadamente: sem marca d'água, logo de outro marketplace ou excesso de texto.",
            (
                f"Revisar a política vigente de {marketplace or 'marketplace'} antes de republicar"
                if risk != "VERDE"
                else f"Manter revisão preventiva da política vigente de {marketplace or 'marketplace'} antes de publicar"
            ),
        ]

    def _matches_any(self, text: str, patterns: Iterable[str]) -> bool:
        return any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns)

    def _first_sentence(self, text: str) -> str:
        value = (text or "").strip()
        if not value:
            return ""
        parts = re.split(r"(?<=[.!?])\s+", value, maxsplit=1)
        return parts[0].strip()

    def _extract_sentence(self, text: str, terms: Iterable[str]) -> str:
        value = (text or "").strip()
        if not value:
            return ""
        sentences = re.split(r"(?<=[.!?])\s+|\n+", value)
        for sentence in sentences:
            lowered = sentence.lower()
            if any(term in lowered for term in terms):
                return sentence.strip()
        return ""
