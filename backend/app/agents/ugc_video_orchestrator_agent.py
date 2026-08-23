from __future__ import annotations

import json
import re
from collections.abc import Iterable


class UGCVideoOrchestratorAgent:
    """Builds a deterministic 64-second UGC production package in eight 8s scenes."""

    NAME = "Orquestrador de Vídeos UGC"
    ROLE = "UGC Video Orchestration AI"
    DEPARTMENT = "Creative"
    OBJECTIVE = (
        "Transformar um produto físico em roteiro UGC de 64s, oito prompts de vídeo "
        "e código FFmpeg de pós-produção"
    )

    OBJECTIVES = (
        "HOOK",
        "DOR",
        "SOLUCAO",
        "PROVA",
        "BENEFICIO",
        "PROVA_SOCIAL",
        "URGENCIA",
        "CTA",
    )

    EXPRESSIONS = {
        "HOOK": "curiosa e energética",
        "DOR": "empática e natural",
        "SOLUCAO": "confiante e próxima",
        "PROVA": "demonstrativa e concentrada",
        "BENEFICIO": "satisfeita e espontânea",
        "PROVA_SOCIAL": "confiável e transparente",
        "URGENCIA": "objetiva, sem pressão artificial",
        "CTA": "amigável e convidativa",
    }

    def profile(self) -> dict:
        return {
            "name": self.NAME,
            "role": self.ROLE,
            "department": self.DEPARTMENT,
            "objective": self.OBJECTIVE,
            "status": "active",
        }

    def orchestrate(
        self,
        *,
        produto: str,
        dor_principal: str,
        beneficios: Iterable[str],
        publico: str,
        marketplace: str,
        preco: str,
        tom: str,
    ) -> dict:
        clean_product = self._clean(produto)
        clean_pain = self._clean(dor_principal)
        clean_public = self._clean(publico)
        clean_marketplace = self._clean(marketplace).upper()
        clean_price = self._clean(preco)
        clean_tone = self._clean(tom)
        clean_benefits = [self._clean(item) for item in beneficios if self._clean(item)]

        if len(clean_benefits) != 3:
            raise ValueError("beneficios deve conter exatamente 3 benefícios não vazios")

        scenes = self._build_scenes(
            produto=clean_product,
            dor=clean_pain,
            beneficios=clean_benefits,
            marketplace=clean_marketplace,
            preco=clean_price,
        )
        prompts = self._build_prompts(
            produto=clean_product,
            publico=clean_public,
            tom=clean_tone,
            scenes=scenes,
        )
        code = self._build_join_code(
            produto=clean_product,
            falas=[scene["fala_8s"] for scene in scenes],
        )

        return {
            "produto": clean_product,
            "roteiro_8_cenas": scenes,
            "prompts_gemini": prompts,
            "codigo_python_juncao": code,
            "instrucoes_execucao": [
                "1. Gerar as 8 cenas individualmente, mantendo identidade, produto, roupa e cenário consistentes.",
                "2. Salvar os vídeos como cena_1.mp4 até cena_8.mp4 e colocar musica.mp3 na mesma pasta.",
                "3. Salvar codigo_python_juncao como juntar_ugc.py e executar python juntar_ugc.py com FFmpeg instalado no PATH.",
            ],
        }

    def _build_scenes(
        self,
        *,
        produto: str,
        dor: str,
        beneficios: list[str],
        marketplace: str,
        preco: str,
    ) -> list[dict]:
        p = self._fragment(produto, 7)
        d = self._fragment(dor, 9)
        b1 = self._fragment(beneficios[0], 5)
        b2 = self._fragment(beneficios[1], 5)
        b3 = self._fragment(beneficios[2], 5)
        cta = self._marketplace_cta(marketplace)

        speech = [
            f"Se {d}, olha isso: {p}. Em poucos segundos dá pra entender como ele pode facilitar sua rotina.",
            f"O problema é {d}. Quando isso acontece no dia a dia, tudo fica mais demorado e você acaba improvisando.",
            f"A proposta do {p} é simplificar isso. Vou te mostrar como ele entra na rotina sem complicação.",
            "Olha ele funcionando agora. Repara no uso e nos detalhes; assim você avalia o produto pelo que realmente entrega.",
            f"Os pontos que mais chamam atenção são {b1}, {b2} e {b3}. Isso deixa a escolha bem mais prática.",
            "Antes de decidir, confere avaliações reais do anúncio e compara com sua necessidade. Eu sempre faço isso pra comprar com mais segurança.",
            f"Hoje o preço informado é {preco}. Se fizer sentido pra você, confere a condição atual no app antes de finalizar.",
            cta,
        ]

        actions = [
            f"Entra no quadro segurando {produto} perto da câmera e faz uma revelação rápida do produto.",
            f"Mostra de forma natural a situação ligada à dor: {dor}, usando gesto e contexto cotidiano.",
            f"Traz {produto} para o centro do quadro e mostra como ele se encaixa na solução, sem prometer resultado não comprovado.",
            f"Demonstra uma utilização realista de {produto} em close, preservando aparência, marca e proporções do produto.",
            "Alterna close do produto com três microdemonstrações visuais correspondentes aos benefícios informados.",
            "Aponta para o produto e faz gesto de conferir avaliações no anúncio, sem exibir números, depoimentos ou estrelas inventadas.",
            "Segura o produto e menciona o preço apenas na fala; não cria desconto, estoque baixo ou cronômetro artificial.",
            "Olha para a câmera, segura o produto e aponta discretamente para a área de compra correspondente ao marketplace, sem interface falsa.",
        ]

        return [
            {
                "numero": index + 1,
                "objetivo": self.OBJECTIVES[index],
                "fala_8s": self._limit_words(speech[index], 25),
                "acao_visual": actions[index],
            }
            for index in range(8)
        ]

    def _build_prompts(
        self,
        *,
        produto: str,
        publico: str,
        tom: str,
        scenes: list[dict],
    ) -> dict[str, str]:
        prompts: dict[str, str] = {}
        for scene in scenes:
            objective = scene["objetivo"]
            identity = (
                f"Mulher adulta com perfil visual compatível com {publico}"
                if scene["numero"] == 1
                else "A mesma mulher adulta da cena 1, com o mesmo rosto, cabelo, roupa e proporções"
            )
            continuity = (
                "Defina nesta primeira cena um ambiente doméstico realista coerente com o uso do produto."
                if scene["numero"] == 1
                else (
                    "Use exatamente o mesmo ambiente, iluminação, produto e continuidade visual da cena 1. "
                    "Use como referência esta imagem: [URL_IMAGEM_CENA1]."
                )
            )
            prompts[f"cena_{scene['numero']}"] = (
                "Vídeo vertical 9:16, exatamente 8 segundos, UGC hiper-realista gravado como celular na mão, "
                "leve tremor natural, luz de janela, profundidade de campo discreta, sem aparência de comercial. "
                f"{identity}. {continuity} Produto físico: {produto}. "
                f"Tom de performance: {tom}. Expressão: {self.EXPRESSIONS[objective]}. "
                f"Ação visual: {scene['acao_visual']} "
                "Fala em Português (Brasil), sincronização labial natural, sem acelerar artificialmente a voz: "
                f"\"{scene['fala_8s']}\". "
                "Sem texto sobreposto, sem legendas geradas no vídeo, sem logos inventados, sem deformar mãos, rosto ou produto."
            )
        return prompts

    def _build_join_code(self, *, produto: str, falas: list[str]) -> str:
        product_literal = json.dumps(produto, ensure_ascii=False)
        speeches_literal = json.dumps(falas, ensure_ascii=False, indent=4)
        return f'''from pathlib import Path
import re
import shutil
import subprocess

PRODUTO = {product_literal}
CENAS = [Path(f"cena_{{i}}.mp4") for i in range(1, 9)]
MUSICA = Path("musica.mp3")
FALAS = {speeches_literal}


def executar(comando):
    print("$", " ".join(str(item) for item in comando))
    subprocess.run(comando, check=True)


def timestamp_srt(segundos):
    horas = int(segundos // 3600)
    minutos = int((segundos % 3600) // 60)
    segundos_restantes = segundos % 60
    segundos_int = int(segundos_restantes)
    milissegundos = int(round((segundos_restantes - segundos_int) * 1000))
    return f"{{horas:02d}}:{{minutos:02d}}:{{segundos_int:02d}},{{milissegundos:03d}}"


def criar_srt(falas, destino):
    blocos = []
    for indice, fala in enumerate(falas, start=1):
        inicio = (indice - 1) * 8
        fim = indice * 8
        blocos.append(
            f"{{indice}}\\n{{timestamp_srt(inicio)}} --> {{timestamp_srt(fim)}}\\n{{fala}}\\n"
        )
    destino.write_text("\\n".join(blocos), encoding="utf-8")


def nome_seguro(valor):
    valor = re.sub(r"[^\\w-]+", "_", valor, flags=re.UNICODE).strip("_")
    return valor or "produto"


def validar_arquivos(cenas, musica):
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("FFmpeg não encontrado no PATH.")
    if len(cenas) != 8:
        raise ValueError("Informe exatamente 8 cenas.")
    faltantes = [str(path) for path in [*cenas, musica] if not path.exists()]
    if faltantes:
        raise FileNotFoundError("Arquivos ausentes: " + ", ".join(faltantes))


def juntar_video(cenas=CENAS, musica=MUSICA):
    validar_arquivos(cenas, musica)

    srt = Path("legendas.srt")
    temporario_video = Path("_ugc_64s_sem_musica.mp4")
    temporario_mix = Path("_ugc_64s_com_musica.mp4")
    saida = Path(f"{{nome_seguro(PRODUTO)}}_FINAL_64s.mp4")
    criar_srt(FALAS, srt)

    comando_concat = ["ffmpeg", "-y"]
    for cena in cenas:
        comando_concat.extend(["-i", str(cena)])

    filtros = []
    entradas_concat = []
    for indice in range(8):
        filtros.append(
            f"[{{indice}}:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
            "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p,"
            f"setpts=PTS-STARTPTS[v{{indice}}]"
        )
        filtros.append(
            f"[{{indice}}:a]aresample=48000,asetpts=PTS-STARTPTS[a{{indice}}]"
        )
        entradas_concat.append(f"[v{{indice}}][a{{indice}}]")

    filtros.append("".join(entradas_concat) + "concat=n=8:v=1:a=1[vout][aout]")
    comando_concat.extend([
        "-filter_complex", ";".join(filtros),
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        str(temporario_video),
    ])
    executar(comando_concat)

    executar([
        "ffmpeg", "-y",
        "-i", str(temporario_video),
        "-stream_loop", "-1",
        "-i", str(musica),
        "-filter_complex",
        "[0:a]volume=1.0[a0];[1:a]volume=0.20[a1];"
        "[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[a]",
        "-map", "0:v",
        "-map", "[a]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(temporario_mix),
    ])

    executar([
        "ffmpeg", "-y",
        "-i", str(temporario_mix),
        "-vf", "subtitles=legendas.srt",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "copy",
        str(saida),
    ])

    for temporario in (temporario_video, temporario_mix):
        temporario.unlink(missing_ok=True)

    print(f"Vídeo final criado: {{saida.resolve()}}")
    print(f"Legendas SRT: {{srt.resolve()}}")
    return saida


if __name__ == "__main__":
    juntar_video()
'''

    def _marketplace_cta(self, marketplace: str) -> str:
        normalized = marketplace.replace("-", "_").replace(" ", "_")
        mapping = {
            "TIKTOK_SHOP": "Se curtiu, confere o produto no carrinho da TikTok Shop, revisa os detalhes e vê se ele combina com sua rotina.",
            "SHOPEE": "Se curtiu, confere o anúncio na Shopee, revisa os detalhes e vê se ele combina com sua rotina.",
            "MERCADO_LIVRE": "Se curtiu, confere o anúncio no Mercado Livre, revisa os detalhes e vê se ele combina com sua rotina.",
            "AMAZON_BRASIL": "Se curtiu, confere o anúncio na Amazon Brasil, revisa os detalhes e vê se ele combina com sua rotina.",
        }
        return mapping.get(
            normalized,
            "Se curtiu, confere o anúncio no marketplace, revisa os detalhes e vê se o produto combina com sua rotina.",
        )

    def _clean(self, value: str) -> str:
        return re.sub(r"\s+", " ", (value or "").strip())

    def _fragment(self, value: str, max_words: int) -> str:
        return " ".join(self._clean(value).split()[:max_words])

    def _limit_words(self, value: str, max_words: int) -> str:
        words = self._clean(value).split()
        if len(words) <= max_words:
            return " ".join(words)
        shortened = " ".join(words[:max_words]).rstrip(" ,;:-")
        return shortened + "."
