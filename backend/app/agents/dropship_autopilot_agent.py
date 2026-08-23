from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

from app.agents.amazon_brasil_anti_ban_agent import AmazonBrasilAntiBanAgent
from app.agents.mercado_livre_anti_ban_agent import MercadoLivreAntiBanAgent
from app.agents.shopee_anti_ban_agent import ShopeeAntiBanAgent
from app.agents.tiktok_shop_anti_ban_agent import TikTokShopAntiBanAgent
from app.intelligence.product_intelligence_service import ProductIntelligenceService


class DropshipAutopilotAgent:
    """Product preparation orchestrator for dropshipping spreadsheet rows.

    This agent composes existing Product Intelligence and marketplace-specific
    compliance agents. It does not replace Listing, Compliance, Creative or
    Publication engines and it never publishes by itself.

    Fiscal classification codes and logistics dimensions are high-impact facts.
    When they are not explicitly supplied or backed by a validated data source,
    the orchestrator marks them as pending instead of fabricating values.
    """

    NAME = "Dropship Autopilot Brain"
    ROLE = "Dropship Product Preparation Orchestrator AI"
    DEPARTMENT = "Product"
    OBJECTIVE = (
        "Transformar uma linha de produto em pacote de cadastro para Mercado "
        "Livre, Shopee, Amazon Brasil e TikTok Shop reutilizando Product "
        "Intelligence, compliance e Creative/UGC existentes"
    )

    REQUIRED_FISCAL_LOGISTICS = (
        "NCM",
        "Peso",
        "Altura",
        "Largura",
        "Profundidade",
        "Marca",
        "Garantia",
    )

    def __init__(self):
        self.product_intelligence = ProductIntelligenceService()
        self.ml_agent = MercadoLivreAntiBanAgent()
        self.shopee_agent = ShopeeAntiBanAgent()
        self.amazon_agent = AmazonBrasilAntiBanAgent()
        self.tiktok_agent = TikTokShopAntiBanAgent()

    def profile(self) -> dict:
        return {
            "name": self.NAME,
            "role": self.ROLE,
            "department": self.DEPARTMENT,
            "objective": self.OBJECTIVE,
            "status": "active",
        }

    def prepare(
        self,
        *,
        sku_trazpraca: str,
        nome_bruto: str,
        descricao_bruta: str,
        preco_custo: float,
        imagens_url: Iterable[str] | None,
        categoria: str,
        ncm: str | None = None,
        cest: str | None = None,
        peso_kg: float | None = None,
        altura_cm: float | None = None,
        largura_cm: float | None = None,
        profundidade_cm: float | None = None,
        marca: str | None = None,
        modelo: str | None = None,
        garantia: str | None = None,
        cor: str | None = None,
    ) -> dict:
        sku = self._clean(sku_trazpraca)
        name = self._clean(nome_bruto)
        description = self._clean_multiline(descricao_bruta)
        category = self._clean(categoria)
        images = [self._clean(url) for url in (imagens_url or []) if self._clean(url)]
        if not all((sku, name, description, category)):
            raise ValueError("sku_trazpraca, nome_bruto, descricao_bruta e categoria são obrigatórios")

        product_ai = self.product_intelligence.analyze(
            {"sku": sku, "name": name, "category": category}
        )
        classification = product_ai.get("classification") or {}

        model_value, model_source = self._resolve_model(name, modelo)
        fiscal, pending = self._build_fiscal(
            ncm=ncm,
            cest=cest,
            peso_kg=peso_kg,
            altura_cm=altura_cm,
            largura_cm=largura_cm,
            profundidade_cm=profundidade_cm,
            marca=marca,
            modelo=model_value,
            modelo_source=model_source,
            garantia=garantia,
            cor=cor,
            category=category,
            classification=classification,
        )

        keywords_by_marketplace = {
            marketplace: self._seo_keywords(
                marketplace=marketplace,
                name=name,
                category=category,
                description=description,
                brand=marca,
                model=model_value,
            )
            for marketplace in ("mercado_livre", "shopee", "amazon_brasil", "tiktok_shop")
        }

        benefits = self._benefit_candidates(description)
        base_copy = self._base_copy(
            name=name,
            category=category,
            description=description,
            benefits=benefits,
        )

        attributes = {
            "Marca": marca or "",
            "Modelo": model_value or "",
            "NCM": ncm or "",
            "Garantia": garantia or "",
            "Cor": cor or "",
        }
        ml_result = self.ml_agent.rewrite(
            sku=sku,
            titulo=self._title_seed(name, marca, model_value),
            descricao=base_copy,
            atributos=attributes,
            caracteristica=benefits[0] if benefits else None,
        )
        shopee_result = self.shopee_agent.rewrite(
            sku=sku,
            titulo=self._title_seed(name, marca, model_value),
            descricao=base_copy,
            categoria=category,
            palavras_chave=keywords_by_marketplace["shopee"],
            # preco_custo is internal procurement cost, not the marketplace
            # selling price. Never leak it into marketplace price validation.
            preco=None,
            preco_medio=None,
        )
        amazon_result = self.amazon_agent.rewrite(
            sku=sku,
            titulo=self._title_seed(name, marca, model_value),
            descricao=base_copy,
            keywords=keywords_by_marketplace["amazon_brasil"],
            marca=marca,
            caracteristica=benefits[0] if benefits else None,
            cor=cor,
            quantidade="1 unidade",
            bullets_origem=benefits,
        )
        tiktok_result = self.tiktok_agent.rewrite(
            sku=sku,
            produto=name,
            descricao=base_copy,
            categoria=category,
            keywords=keywords_by_marketplace["tiktok_shop"],
            roupa_intima=self._looks_like_underwear(category, name),
            modelo_presente=None,
            produto_saude=self._looks_like_health(category, name),
            conteudo_antes_depois=None,
        )

        risk = self._compliance_summary(
            pending=pending,
            ml_result=ml_result,
            shopee_result=shopee_result,
            tiktok_result=tiktok_result,
        )

        image_prompts = self._image_prompts(
            name=name,
            category=category,
            description=description,
        )
        ugc_prompt = self._ugc_prompt(
            name=name,
            description=description,
            benefits=benefits,
            category=category,
        )

        blockers = list(pending)
        blockers.extend(
            "Shopee: " + item
            for item in shopee_result.get("alertas", [])
        )
        blockers.extend(
            f"Mercado Livre: atributo obrigatório pendente — {item}"
            for item in ml_result.get("atributos_faltantes", [])
            if f"{item} não informado/validado" not in blockers
        )
        if tiktok_result.get("bloqueado"):
            blockers.append(
                "TikTok Shop: " + (tiktok_result.get("motivo_bloqueio") or "publicação bloqueada")
            )

        status = "PRONTO_PARA_CADASTRO" if not blockers else "REQUER_VALIDACAO"

        return {
            "sku_interno": sku,
            "dados_fiscais": fiscal,
            "ml": {
                "titulo": ml_result["titulo_novo"],
                "descricao": ml_result["descricao_nova"],
                "atributos": attributes,
                "tags": keywords_by_marketplace["mercado_livre"],
                "atributos_faltantes": ml_result["atributos_faltantes"],
            },
            "shopee": {
                "titulo": shopee_result["titulo_variacoes"][0],
                "titulo_variacoes": shopee_result["titulo_variacoes"],
                "descricao": shopee_result["descricao_nova"],
                "tags": keywords_by_marketplace["shopee"],
                "alertas": shopee_result["alertas"],
            },
            "amazon": {
                "titulo": amazon_result["titulo_novo"],
                "5_bullets": amazon_result["5_bullets"],
                "descricao_html": amazon_result["descricao_html"],
                "tags": keywords_by_marketplace["amazon_brasil"],
            },
            "tiktok": {
                "titulo": tiktok_result["titulo_viral"],
                "descricao": tiktok_result["descricao_nova"],
                "roteiro_15s": tiktok_result["roteiro_15s"],
                "tags": keywords_by_marketplace["tiktok_shop"],
                "bloqueado": tiktok_result["bloqueado"],
                "motivo_bloqueio": tiktok_result["motivo_bloqueio"],
            },
            "prompts_imagem": image_prompts,
            "prompts_video_ugc": ugc_prompt,
            "compliance": risk,
            "pendencias": self._dedupe(blockers),
            "status": status,
        }

    def _build_fiscal(
        self,
        *,
        ncm: str | None,
        cest: str | None,
        peso_kg: float | None,
        altura_cm: float | None,
        largura_cm: float | None,
        profundidade_cm: float | None,
        marca: str | None,
        modelo: str | None,
        modelo_source: str,
        garantia: str | None,
        cor: str | None,
        category: str,
        classification: dict,
    ) -> tuple[dict, list[str]]:
        values = {
            "ncm": self._optional(ncm),
            "cest": self._optional(cest),
            "peso_kg": peso_kg,
            "altura_cm": altura_cm,
            "largura_cm": largura_cm,
            "profundidade_cm": profundidade_cm,
            "marca": self._optional(marca),
            "modelo": self._optional(modelo),
            "garantia": self._optional(garantia),
            "cor": self._optional(cor),
        }
        pending = []
        labels = {
            "ncm": "NCM",
            "peso_kg": "Peso",
            "altura_cm": "Altura",
            "largura_cm": "Largura",
            "profundidade_cm": "Profundidade",
            "marca": "Marca",
            "garantia": "Garantia",
        }
        for key, label in labels.items():
            if values.get(key) in (None, ""):
                pending.append(f"{label} não informado/validado")

        # CEST is not universally applicable. Absence is a review item rather
        # than an automatic publication blocker until fiscal applicability is known.
        cest_status = "informado" if values["cest"] else "verificar_aplicabilidade"
        model_status = "informado" if modelo_source == "fornecido" else (
            "sugerido_do_nome" if values["modelo"] else "pendente"
        )

        if modelo_source == "sugerido_do_nome" and values["modelo"]:
            pending.append("Modelo sugerido a partir do nome; confirmar antes de publicar")

        return {
            **values,
            "cest_status": cest_status,
            "modelo_status": model_status,
            "categoria_origem": category,
            "categoria_inteligencia": classification.get("category_group", "general"),
            "aviso_fiscal": (
                "NCM/CEST e dados logísticos não são inventados. Confirme em fonte fiscal/logística "
                "válida antes de publicar ou faturar."
            ),
        }, pending

    def _resolve_model(self, name: str, supplied: str | None) -> tuple[str | None, str]:
        if self._optional(supplied):
            return self._clean(supplied), "fornecido"
        tokens = re.findall(r"\b(?=[A-Za-z0-9-]*\d)[A-Za-z0-9-]{2,16}\b", name)
        if tokens:
            return tokens[-1], "sugerido_do_nome"
        return None, "pendente"

    def _seo_keywords(
        self,
        *,
        marketplace: str,
        name: str,
        category: str,
        description: str,
        brand: str | None,
        model: str | None,
    ) -> list[str]:
        # These are SEO candidates derived from supplied product facts. They are
        # intentionally not labelled as search-volume rankings because no live
        # keyword-volume source is connected to this pipeline yet.
        words = self._tokens(" ".join([name, category, description, brand or "", model or ""]))
        bigrams = [f"{words[i]} {words[i + 1]}" for i in range(max(0, len(words) - 1))]
        source = [
            name,
            f"{name} {category}",
            f"{name} {brand or ''}",
            f"{name} {model or ''}",
            *bigrams,
            *words,
        ]
        marketplace_terms = {
            "mercado_livre": [f"{name} comprar", f"{name} online", f"{name} {category}"],
            "shopee": [f"{name} achadinho", f"{name} prático", f"{name} {category}"],
            "amazon_brasil": [f"{name} características", f"{name} uso", f"{name} {category}"],
            "tiktok_shop": [f"{name} achadinho", f"{name} trend", f"{name} tiktok shop"],
        }[marketplace]
        source.extend(marketplace_terms)
        # deterministic combinations avoid fake search-volume claims and also
        # avoid meaningless numeric filler when the source row is sparse.
        for left in words[:6]:
            for right in words[1:7]:
                if left.casefold() != right.casefold():
                    source.append(f"{left} {right}")

        output = []
        for item in source:
            clean = self._clean(item).lower()
            if not clean or clean in output:
                continue
            output.append(clean[:80])
            if len(output) == 13:
                break
        fallback_terms = [
            f"{name} detalhes", f"{name} especificações", f"{name} uso diário",
            f"{category} {name}", f"{model or name} {category}",
        ]
        for item in fallback_terms:
            clean = self._clean(item).lower()
            if clean and clean not in output:
                output.append(clean[:80])
            if len(output) == 13:
                break
        return output[:13]

    def _base_copy(
        self,
        *,
        name: str,
        category: str,
        description: str,
        benefits: list[str],
    ) -> str:
        benefit_lines = "\n".join(f"• {item}" for item in benefits[:5])
        benefits_block = (
            f"\n\nDESTAQUES INFORMADOS\n{benefit_lines}" if benefit_lines else ""
        )
        return (
            f"{name} é um produto da categoria {category}. {description}\n\n"
            "Confira as características confirmadas no anúncio e compare com sua necessidade antes da compra.\n\n"
            "As especificações não presentes na fonte devem ser validadas antes da publicação."
            f"{benefits_block}"
        )

    def _benefit_candidates(self, description: str) -> list[str]:
        # Only source-backed statements are treated as benefits/highlights.
        # Sparse rows stay sparse instead of receiving invented claims.
        sentences = [
            self._clean(item).rstrip(".")
            for item in re.split(r"(?<=[.!?])\s+|\n+", description)
            if self._clean(item)
        ]
        return sentences[:3]

    def _image_prompts(self, *, name: str, category: str, description: str) -> list[str]:
        facts = self._first_sentence(description)
        return [
            (
                f"Foto publicitária hiper-realista do produto {name} em uso real, categoria {category}, "
                f"preservar exatamente características visuais fornecidas, contexto lifestyle coerente. "
                f"Referência factual: {facts}. 4K, iluminação natural, sem texto, sem logotipos inventados."
            ),
            (
                f"Foto de e-commerce premium do {name}, produto centralizado e claramente visível, fundo limpo, "
                "iluminação de estúdio suave, textura realista, 4K, sem marca d'água, sem texto, sem alterar o produto."
            ),
            (
                f"Close publicitário do {name} mostrando detalhes físicos reais e uso contextual da categoria {category}, "
                "profundidade de campo natural, fotografia 4K, sem alegações escritas, sem componentes inventados."
            ),
        ]

    def _ugc_prompt(self, *, name: str, description: str, benefits: list[str], category: str) -> dict:
        confirmed = benefits[:3]
        padded = list(confirmed)
        while len(padded) < 3:
            padded.append(f"[PREENCHER BENEFÍCIO CONFIRMADO {len(padded) + 1}]")
        return {
            "agente_destino": "Orquestrador de Vídeos UGC",
            "produto": name,
            "dor_principal": (
                "Definir a dor real atendida pelo produto usando apenas dados confirmados"
            ),
            "beneficios": padded,
            "beneficios_confirmados": confirmed,
            "pronto_para_executar": len(confirmed) == 3,
            "publico": f"Público interessado em {category}",
            "marketplace": "TIKTOK_SHOP",
            "preco": "Definir preço de venda antes de gerar o vídeo",
            "tom": "Natural, UGC, direto e demonstrativo",
            "instrucao": (
                "Gerar 8 cenas de 8s somente quando houver 3 benefícios confirmados. Usar somente fatos do SKU. "
                "Cenas 2-8 devem usar a mesma pessoa e a referência visual da cena 1."
            ),
        }

    def _compliance_summary(self, *, pending: list[str], ml_result: dict, shopee_result: dict, tiktok_result: dict) -> dict:
        ml_risk = "AMARELO" if ml_result.get("atributos_faltantes") else "VERDE"
        shopee_alerts = shopee_result.get("alertas") or []
        shopee_risk = "AMARELO" if shopee_alerts else "VERDE"
        tiktok_risk = "VERMELHO" if tiktok_result.get("bloqueado") else "VERDE"
        overall = "VERMELHO" if "VERMELHO" in (ml_risk, shopee_risk, tiktok_risk) else (
            "AMARELO" if pending or "AMARELO" in (ml_risk, shopee_risk) else "VERDE"
        )
        return {
            "nivel_risco": overall,
            "mercado_livre": ml_risk,
            "shopee": shopee_risk,
            "amazon_brasil": "VERDE",
            "tiktok_shop": tiktok_risk,
            "observacao": "Aprovação final depende das políticas e atributos reais exigidos por cada marketplace.",
        }

    def _looks_like_underwear(self, category: str, name: str) -> bool:
        value = f"{category} {name}".casefold()
        return any(token in value for token in ("lingerie", "calcinha", "sutiã", "sutia", "cueca"))

    def _looks_like_health(self, category: str, name: str) -> bool:
        value = f"{category} {name}".casefold()
        return any(token in value for token in ("saúde", "saude", "suplemento", "medic", "terap"))

    def _title_seed(self, name: str, brand: str | None, model: str | None) -> str:
        output = [name]
        for item in (self._clean(brand or ""), self._clean(model or "")):
            if not item:
                continue
            current = " ".join(output).casefold()
            if item.casefold() not in current:
                output.append(item)
        return " ".join(output)

    def _tokens(self, value: str) -> list[str]:
        normalized = unicodedata.normalize("NFKD", value)
        words = re.findall(r"[A-Za-z0-9À-ÿ-]{3,}", normalized)
        stop = {"para", "com", "sem", "uma", "das", "dos", "que", "produto", "categoria"}
        return [word for word in words if word.casefold() not in stop]

    def _first_sentence(self, value: str) -> str:
        parts = re.split(r"(?<=[.!?])\s+|\n+", value, maxsplit=1)
        return self._clean(parts[0]) if parts else self._clean(value)

    def _optional(self, value: str | None) -> str | None:
        clean = self._clean(value or "")
        return clean or None

    def _clean(self, value) -> str:
        return re.sub(r"\s+", " ", str(value or "").strip())

    def _clean_multiline(self, value) -> str:
        text = str(value or "").strip()
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text

    def _dedupe(self, items: list[str]) -> list[str]:
        output = []
        seen = set()
        for item in items:
            marker = item.casefold()
            if marker not in seen:
                output.append(item)
                seen.add(marker)
        return output
