from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path

from app.tenancy.scope import activate_tenant_scope
from app.tenancy.scope import reset_tenant_scope
from typing import Callable, Iterable

logger = logging.getLogger("ai_commerce.ugc_video_automation")

OBJECTIVES = ["HOOK", "DOR", "SOLUCAO", "PROVA", "BENEFICIO", "PROVA_SOCIAL", "URGENCIA", "CTA"]


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _slugify(value: str) -> str:
    value = re.sub(r"[^\w-]+", "_", value, flags=re.UNICODE).strip("_")
    return value[:100] or "produto"


def _run(command: list[str]) -> None:
    logger.info("Executando FFmpeg: %s", " ".join(command))
    subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def _retry(fn: Callable, *, retries: int = 2, base_delay: float = 2.0):
    last_error = None
    for attempt in range(retries + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - retry boundary intentionally broad
            last_error = exc
            if attempt >= retries:
                raise
            delay = base_delay * (2**attempt)
            logger.warning("Tentativa %s falhou: %s. Retry em %.1fs", attempt + 1, exc, delay)
            time.sleep(delay)
    raise last_error  # pragma: no cover


def _validate_input(data: dict) -> dict:
    produto = str(data.get("produto") or "").strip()
    dor = str(data.get("dor") or "").strip()
    publico = str(data.get("publico") or "").strip()
    beneficios = [str(item).strip() for item in (data.get("beneficios") or []) if str(item).strip()]
    if not produto or not dor or not publico or not beneficios:
        raise ValueError("produto, dor, beneficios e publico são obrigatórios")
    organization_id = str(data.get("organization_id") or "").strip() or None
    return {
        "produto": produto,
        "dor": dor,
        "beneficios": beneficios,
        "publico": publico,
        "organization_id": organization_id,
    }


def _validate_roteiro(roteiro: list[dict]) -> list[dict]:
    if not isinstance(roteiro, list) or len(roteiro) != 8:
        raise ValueError("O roteiro precisa conter exatamente 8 cenas")
    normalized = []
    for index, scene in enumerate(roteiro, start=1):
        numero = int(scene.get("numero", 0))
        objetivo = str(scene.get("objetivo") or "").upper().strip()
        fala = str(scene.get("fala") or "").strip()
        if numero != index or objetivo != OBJECTIVES[index - 1] or not fala:
            raise ValueError(f"Cena {index} inválida ou fora da ordem AIDA definida")
        if len(fala.split()) > 22:
            raise ValueError(f"Cena {index} excede 22 palavras e pode não caber em 8 segundos")
        normalized.append({"numero": numero, "fala": fala, "objetivo": objetivo})
    return normalized


def gerar_roteiro_8_cenas(input_data: dict, *, _client=None) -> list[dict]:
    """Generate exactly eight 8-second AIDA scenes with GPT-4o Structured Outputs."""
    data = _validate_input(input_data)
    if _client is None:
        from openai import OpenAI

        _client = OpenAI(api_key=_required_env("OPENAI_API_KEY"))

    schema = {
        "type": "object",
        "properties": {
            "cenas": {
                "type": "array",
                "minItems": 8,
                "maxItems": 8,
                "items": {
                    "type": "object",
                    "properties": {
                        "numero": {"type": "integer", "minimum": 1, "maximum": 8},
                        "fala": {"type": "string", "minLength": 1},
                        "objetivo": {"type": "string", "enum": OBJECTIVES},
                    },
                    "required": ["numero", "fala", "objetivo"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["cenas"],
        "additionalProperties": False,
    }
    prompt = (
        "Crie um roteiro UGC em Português do Brasil com exatamente 8 cenas de 8 segundos. "
        "Use a ordem fixa HOOK, DOR, SOLUCAO, PROVA, BENEFICIO, PROVA_SOCIAL, URGENCIA, CTA. "
        "Cada fala deve ter no máximo 22 palavras, soar natural como criador UGC e não inventar "
        "avaliações, escassez, resultados, desconto ou benefícios que não estejam no input.\n\n"
        f"Produto: {data['produto']}\nDor: {data['dor']}\n"
        f"Benefícios: {json.dumps(data['beneficios'], ensure_ascii=False)}\nPúblico: {data['publico']}"
    )

    def request():
        return _client.chat.completions.create(
            model=os.getenv("OPENAI_SCRIPT_MODEL", "gpt-4o"),
            temperature=0.4,
            messages=[
                {
                    "role": "system",
                    "content": "Você é um roteirista de UGC para e-commerce. Responda apenas no schema JSON solicitado.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "ugc_roteiro_8_cenas", "strict": True, "schema": schema},
            },
        )

    response = _retry(request, retries=2)
    content = response.choices[0].message.content
    parsed = json.loads(content)
    return _validate_roteiro(parsed["cenas"])


def _build_veo_prompt(scene: dict, *, produto: str, dor: str, beneficios: Iterable[str], publico: str, reference_url: str | None) -> str:
    continuity = ""
    if int(scene["numero"]) >= 2:
        continuity = (
            f" Use como referência esta imagem: {reference_url or '[URL_IMAGEM_CENA1]'}. "
            "Mantenha exatamente a mesma mulher da cena 1: mesmo rosto, cabelo, idade aparente, roupa, proporções e identidade visual."
        )
    return (
        "Vídeo UGC hiper-realista, vertical 9:16, exatamente 8 segundos, câmera de celular na mão, "
        "leve tremor natural, luz natural de janela, ambiente cotidiano coerente, sem texto na tela. "
        f"Pessoa: mulher adulta compatível com o público {publico}. Produto físico: {produto}. "
        f"Contexto da dor: {dor}. Benefícios permitidos: {', '.join(beneficios)}. "
        f"Objetivo da cena: {scene['objetivo']}. Ela atua e movimenta os lábios naturalmente como se dissesse: \"{scene['fala']}\". "
        "Não inventar marca, prova social, desconto, escassez, atributo ou resultado. Produto deve permanecer fiel e sem deformações."
        f"{continuity}"
    )


def _poll_and_save_video(client, operation, output_path: Path) -> None:
    poll_seconds = int(os.getenv("GOOGLE_VEO_POLL_SECONDS", "10"))
    max_wait = int(os.getenv("GOOGLE_VEO_MAX_WAIT_SECONDS", "900"))
    started = time.monotonic()
    while not operation.done:
        if time.monotonic() - started > max_wait:
            raise TimeoutError("Veo generation exceeded configured timeout")
        time.sleep(poll_seconds)
        operation = client.operations.get(operation)
    if not operation.response or not operation.response.generated_videos:
        raise RuntimeError("Veo returned no generated video")
    generated = operation.response.generated_videos[0]
    client.files.download(file=generated.video)
    generated.video.save(str(output_path))
    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError(f"Veo output file was not saved: {output_path}")


def _extract_reference_frame(video_path: Path, image_path: Path) -> None:
    second = os.getenv("UGC_VIDEO_REFERENCE_FRAME_SECOND", "1.0")
    _run([
        "ffmpeg", "-y", "-ss", second, "-i", str(video_path), "-frames:v", "1", "-q:v", "2", str(image_path)
    ])


def _s3_client(_client=None):
    if _client is not None:
        return _client
    import boto3

    return boto3.client("s3", region_name=os.getenv("AWS_REGION", "sa-east-1"))


def _upload_s3(local_path: Path, key: str, *, content_type: str, _client=None) -> str:
    bucket = _required_env("UGC_VIDEO_S3_BUCKET")
    client = _s3_client(_client)
    client.upload_file(
        str(local_path),
        bucket,
        key,
        ExtraArgs={"ContentType": content_type},
    )
    expiry = int(os.getenv("UGC_VIDEO_URL_TTL_SECONDS", "86400"))
    return client.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": key},
        ExpiresIn=expiry,
    )


def gerar_8_videos_gemini(
    roteiro: list[dict],
    *,
    produto: str,
    dor: str,
    beneficios: list[str],
    publico: str,
    work_dir: str | Path,
    organization_id: str | None = None,
    _client=None,
    _s3=None,
) -> list[str]:
    """Generate eight Veo clips. Scenes 2-8 use a real scene-1 frame as reference_images."""
    roteiro = _validate_roteiro(roteiro)
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("FFmpeg is required to extract the scene-1 reference frame")

    if _client is None:
        from google import genai

        _client = genai.Client(api_key=_required_env("GOOGLE_API_KEY"))
    from google.genai import types

    model = os.getenv("GOOGLE_VEO_MODEL", "veo-3.1-generate-preview")
    resolution = os.getenv("GOOGLE_VEO_RESOLUTION", "720p")
    max_retries = int(os.getenv("UGC_VIDEO_MAX_SCENE_RETRIES", "2"))
    paths: list[str] = []
    reference_path: Path | None = None
    reference_url: str | None = None

    for scene in roteiro:
        number = int(scene["numero"])
        logger.info("Gerando cena %s/8...", number)
        output_path = work / f"cena_{number}.mp4"

        def generate_one():
            prompt = _build_veo_prompt(
                scene,
                produto=produto,
                dor=dor,
                beneficios=beneficios,
                publico=publico,
                reference_url=reference_url,
            )
            refs = None
            person_generation = "allow_all"
            if number >= 2:
                if reference_path is None:
                    raise RuntimeError("Scene 1 reference image was not created")
                person_generation = "allow_adult"
                ref_image = types.Image.from_file(location=str(reference_path))
                refs = [
                    types.VideoGenerationReferenceImage(
                        image=ref_image,
                        reference_type="asset",
                    )
                ]
            config = types.GenerateVideosConfig(
                number_of_videos=1,
                duration_seconds=8,
                aspect_ratio="9:16",
                resolution=resolution,
                person_generation=person_generation,
                reference_images=refs,
            )
            operation = _client.models.generate_videos(model=model, prompt=prompt, config=config)
            _poll_and_save_video(_client, operation, output_path)
            return output_path

        _retry(generate_one, retries=max_retries, base_delay=5.0)
        paths.append(str(output_path))

        if number == 1:
            reference_path = work / "referencia_cena_1.png"
            _extract_reference_frame(output_path, reference_path)
            tenant_prefix = f"organizations/{organization_id}/" if organization_id else ""
            key = f"{os.getenv('UGC_VIDEO_S3_PREFIX', 'ugc-videos').strip('/')}/{tenant_prefix}references/{uuid.uuid4().hex}.png"
            reference_url = _retry(
                lambda: _upload_s3(reference_path, key, content_type="image/png", _client=_s3),
                retries=2,
            )
            logger.info("Imagem de referência da cena 1 preparada para cenas 2-8")

    return paths


def _ffprobe_duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return max(float(result.stdout.strip()), 0.01)


def _atempo_chain(speed: float) -> str:
    parts = []
    while speed > 2.0:
        parts.append("atempo=2.0")
        speed /= 2.0
    while speed < 0.5:
        parts.append("atempo=0.5")
        speed /= 0.5
    parts.append(f"atempo={speed:.6f}")
    return ",".join(parts)


def gerar_narracao_elevenlabs(roteiro: list[dict], *, work_dir: str | Path, _client=None) -> str:
    roteiro = _validate_roteiro(roteiro)
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise RuntimeError("FFmpeg/ffprobe are required for narration timing")

    if _client is None:
        from elevenlabs.client import ElevenLabs

        _client = ElevenLabs(api_key=_required_env("ELEVENLABS_API_KEY"))
    voice_id = _required_env("ELEVENLABS_VOICE_ID")
    model_id = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
    normalized_segments: list[Path] = []

    for scene in roteiro:
        number = scene["numero"]
        logger.info("Gerando narração %s/8...", number)
        raw = work / f"narracao_{number}_raw.mp3"

        def request_audio():
            audio = _client.text_to_speech.convert(
                text=scene["fala"],
                voice_id=voice_id,
                model_id=model_id,
                output_format="mp3_44100_128",
            )
            audio_bytes = bytes(audio) if isinstance(audio, (bytes, bytearray)) else b"".join(audio)
            raw.write_bytes(audio_bytes)
            if raw.stat().st_size == 0:
                raise RuntimeError("ElevenLabs returned empty audio")

        _retry(request_audio, retries=2)
        duration = _ffprobe_duration(raw)
        target_speech = 7.6
        speed = max(duration / target_speech, 1.0)
        audio_filter = _atempo_chain(speed) + ",apad=pad_dur=8,atrim=0:8"
        normalized = work / f"narracao_{number}.wav"
        _run([
            "ffmpeg", "-y", "-i", str(raw), "-af", audio_filter, "-ar", "48000", "-ac", "2", str(normalized)
        ])
        normalized_segments.append(normalized)

    list_path = work / "narracao_lista.txt"
    list_path.write_text(
        "\n".join(f"file '{path.as_posix().replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'" for path in normalized_segments),
        encoding="utf-8",
    )
    output = work / "audio_narracao.mp3"
    _run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_path), "-c:a", "libmp3lame", "-b:a", "192k", str(output)
    ])
    return str(output)


def _timestamp(seconds: int) -> str:
    hours, rem = divmod(seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},000"


def _write_srt(roteiro: list[dict], path: Path) -> None:
    blocks = []
    for scene in roteiro:
        number = scene["numero"]
        start = (number - 1) * 8
        end = number * 8
        blocks.append(f"{number}\n{_timestamp(start)} --> {_timestamp(end)}\n{scene['fala']}\n")
    path.write_text("\n".join(blocks), encoding="utf-8")


def juntar_e_renderizar_video(
    caminhos: list[str],
    audio_narracao: str,
    *,
    produto: str,
    roteiro: list[dict],
    organization_id: str | None = None,
    _s3=None,
) -> str:
    """Concatenate 8 clips, replace Veo audio with ElevenLabs, burn SRT, upload to S3, return URL."""
    if len(caminhos) != 8:
        raise ValueError("São necessários exatamente 8 caminhos de vídeo")
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("FFmpeg is required")
    roteiro = _validate_roteiro(roteiro)
    paths = [Path(item) for item in caminhos]
    audio = Path(audio_narracao)
    missing = [str(path) for path in [*paths, audio] if not path.exists()]
    if missing:
        raise FileNotFoundError("Arquivos ausentes: " + ", ".join(missing))

    work = paths[0].parent
    list_path = work / "lista.txt"
    list_path.write_text(
        "\n".join(f"file '{path.resolve().as_posix().replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'" for path in paths),
        encoding="utf-8",
    )
    srt = work / "legendas.srt"
    _write_srt(roteiro, srt)
    concat = work / "video_64s_sem_audio.mp4"
    _run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_path),
        "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20", str(concat),
    ])

    output_dir = Path(os.getenv("UGC_VIDEO_OUTPUT_DIR", "/outputs"))
    output_dir.mkdir(parents=True, exist_ok=True)
    final_path = output_dir / f"{_slugify(produto)}_FINAL.mp4"
    escaped_srt = str(srt.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    _run([
        "ffmpeg", "-y", "-i", str(concat), "-i", str(audio),
        "-vf", f"subtitles='{escaped_srt}'",
        "-map", "0:v:0", "-map", "1:a:0", "-t", "64",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final_path),
    ])

    tenant_prefix = f"organizations/{organization_id}/" if organization_id else ""
    key = f"{os.getenv('UGC_VIDEO_S3_PREFIX', 'ugc-videos').strip('/')}/{tenant_prefix}final/{uuid.uuid4().hex}_{final_path.name}"
    return _retry(
        lambda: _upload_s3(final_path, key, content_type="video/mp4", _client=_s3),
        retries=2,
    )


def executar_job_ugc_video(payload: dict) -> dict:
    """RQ entrypoint: complete automated VideoSell AI pipeline."""
    data = _validate_input(payload)
    organization_id = data.get("organization_id")
    tenant_token = activate_tenant_scope(organization_id) if organization_id else None
    try:
        job_id = uuid.uuid4().hex
        root = Path(os.getenv("UGC_VIDEO_TMP_DIR", "/tmp/video-sell-ai")) / job_id
        root.mkdir(parents=True, exist_ok=True)
        logger.info(
            "Iniciando UGC automático para produto=%s job=%s organization=%s",
            data["produto"],
            job_id,
            organization_id or "legacy",
        )

        roteiro = gerar_roteiro_8_cenas(data)
        clips = gerar_8_videos_gemini(
            roteiro,
            produto=data["produto"],
            dor=data["dor"],
            beneficios=data["beneficios"],
            publico=data["publico"],
            work_dir=root,
            organization_id=organization_id,
        )
        narration = gerar_narracao_elevenlabs(roteiro, work_dir=root)
        final_url = juntar_e_renderizar_video(
            clips,
            narration,
            produto=data["produto"],
            roteiro=roteiro,
            organization_id=organization_id,
        )
        logger.info("UGC automático concluído job=%s", job_id)
        return {
            "produto": data["produto"],
            "organization_id": organization_id,
            "roteiro_8_cenas": roteiro,
            "video_url": final_url,
            "duracao_segundos": 64,
            "cenas": 8,
        }
    finally:
        if tenant_token is not None:
            reset_tenant_scope(tenant_token)
