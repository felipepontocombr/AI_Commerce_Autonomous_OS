import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.agents.agent_manager import AgentManager
from app.agents.agent_roles import AgentRole
from app.agents.company_agents import agents
from app.agents.ugc_video_automation_agent import UGCVideoAutomationAgent
from app.agents.ugc_video_orchestrator_agent import UGCVideoOrchestratorAgent
from app.api.agents import router
from app.services.ugc_video_automation_service import (
    OBJECTIVES,
    _build_veo_prompt,
    _upload_s3,
    _validate_roteiro,
    gerar_roteiro_8_cenas,
    juntar_e_renderizar_video,
)
from app.services.ugc_video_queue_service import UGCVideoQueueDisabled, UGCVideoQueueService


def sample_script():
    return [
        {"numero": index, "objetivo": objective, "fala": f"Fala curta da cena {index}."}
        for index, objective in enumerate(OBJECTIVES, start=1)
    ]


class FakeOpenAIClient:
    def __init__(self, roteiro):
        self.last_kwargs = None
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps({"cenas": roteiro})))]
        )

        def create(**kwargs):
            self.last_kwargs = kwargs
            return response

        self.chat = SimpleNamespace(completions=SimpleNamespace(create=create))


class FakeS3Client:
    def __init__(self):
        self.uploaded = []

    def upload_file(self, path, bucket, key, ExtraArgs=None):
        self.uploaded.append((path, bucket, key, ExtraArgs))

    def generate_presigned_url(self, operation, Params, ExpiresIn):
        return f"https://signed.example/{Params['Bucket']}/{Params['Key']}?ttl={ExpiresIn}"


class TestUGCVideoAutomation(unittest.TestCase):
    def test_agent_profile_and_catalog(self):
        profile = UGCVideoAutomationAgent().profile()
        self.assertEqual(profile["name"], "VideoSell AI Automation")
        self.assertIn("VideoSell AI Automation", [agent.profile()["name"] for agent in agents])

    def test_role_registered_in_manager(self):
        managed = AgentManager().get_agents()
        self.assertIn(AgentRole.UGC_VIDEO_AUTOMATION, managed)
        self.assertEqual(managed[AgentRole.UGC_VIDEO_AUTOMATION]["status"], "active")

    def test_api_routes_registered(self):
        paths = {route.path for route in router.routes}
        self.assertIn("/agents/ugc-video/auto/jobs", paths)
        self.assertIn("/agents/ugc-video/auto/jobs/{job_id}", paths)

    def test_queue_disabled_by_default(self):
        with patch.dict(os.environ, {"UGC_VIDEO_AUTOMATION_ENABLED": "false"}, clear=False):
            with self.assertRaises(UGCVideoQueueDisabled):
                UGCVideoQueueService().enqueue({"produto": "Teste"})

    def test_openai_script_uses_gpt4o_structured_output(self):
        fake = FakeOpenAIClient(sample_script())
        with patch.dict(os.environ, {"OPENAI_SCRIPT_MODEL": "gpt-4o"}, clear=False):
            result = gerar_roteiro_8_cenas(
                {
                    "produto": "Mixer",
                    "dor": "demora no preparo",
                    "beneficios": ["compacto", "prático", "fácil de limpar"],
                    "publico": "mulheres 25-40",
                },
                _client=fake,
            )
        self.assertEqual(len(result), 8)
        self.assertEqual([item["objetivo"] for item in result], OBJECTIVES)
        self.assertEqual(fake.last_kwargs["model"], "gpt-4o")
        self.assertEqual(fake.last_kwargs["response_format"]["type"], "json_schema")

    def test_script_rejects_wrong_scene_order(self):
        roteiro = sample_script()
        roteiro[1]["objetivo"] = "CTA"
        with self.assertRaises(ValueError):
            _validate_roteiro(roteiro)

    def test_script_rejects_speech_over_22_words(self):
        roteiro = sample_script()
        roteiro[0]["fala"] = " ".join(["palavra"] * 23)
        with self.assertRaises(ValueError):
            _validate_roteiro(roteiro)

    def test_veo_prompt_contains_scene1_reference_url(self):
        prompt = _build_veo_prompt(
            sample_script()[1],
            produto="Mixer",
            dor="demora",
            beneficios=["compacto"],
            publico="adultos",
            reference_url="https://cdn.example/ref.png",
        )
        self.assertIn("Use como referência esta imagem: https://cdn.example/ref.png", prompt)
        self.assertIn("mesma mulher da cena 1", prompt)

    def test_prompt_package_has_requested_placeholder_on_scenes_2_to_8(self):
        result = UGCVideoOrchestratorAgent().orchestrate(
            produto="Mixer",
            dor_principal="demora no preparo",
            beneficios=["compacto", "prático", "fácil de limpar"],
            publico="mulheres 25-40",
            marketplace="TIKTOK_SHOP",
            preco="R$ 99,90",
            tom="descontraído",
        )
        self.assertNotIn("[URL_IMAGEM_CENA1]", result["prompts_gemini"]["cena_1"])
        for index in range(2, 9):
            self.assertIn(
                "Use como referência esta imagem: [URL_IMAGEM_CENA1]",
                result["prompts_gemini"][f"cena_{index}"],
            )

    def test_s3_upload_returns_presigned_url(self):
        fake = FakeS3Client()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ,
            {"UGC_VIDEO_S3_BUCKET": "bucket", "UGC_VIDEO_URL_TTL_SECONDS": "3600"},
            clear=False,
        ):
            file = Path(tmp) / "x.mp4"
            file.write_bytes(b"video")
            url = _upload_s3(file, "final/x.mp4", content_type="video/mp4", _client=fake)
        self.assertTrue(url.startswith("https://signed.example/bucket/final/x.mp4"))
        self.assertEqual(fake.uploaded[0][3]["ContentType"], "video/mp4")

    def test_render_creates_concat_list_and_srt_contract(self):
        fake_s3 = FakeS3Client()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ,
            {
                "UGC_VIDEO_OUTPUT_DIR": tmp,
                "UGC_VIDEO_S3_BUCKET": "bucket",
                "UGC_VIDEO_URL_TTL_SECONDS": "3600",
            },
            clear=False,
        ), patch("app.services.ugc_video_automation_service.shutil.which", return_value="/usr/bin/ffmpeg"), patch(
            "app.services.ugc_video_automation_service._run", return_value=None
        ):
            paths = []
            for index in range(1, 9):
                path = Path(tmp) / f"cena_{index}.mp4"
                path.write_bytes(b"x")
                paths.append(str(path))
            audio = Path(tmp) / "audio_narracao.mp3"
            audio.write_bytes(b"audio")
            url = juntar_e_renderizar_video(
                paths,
                str(audio),
                produto="Produto Teste",
                roteiro=sample_script(),
                _s3=fake_s3,
            )
            self.assertTrue((Path(tmp) / "lista.txt").exists())
            srt = (Path(tmp) / "legendas.srt").read_text(encoding="utf-8")
            self.assertIn("00:00:00,000 --> 00:00:08,000", srt)
            self.assertIn("00:00:56,000 --> 00:01:04,000", srt)
            self.assertIn("https://signed.example", url)

    def test_subscriber_agent_accepts_only_business_inputs(self):
        class QueueStub:
            def enqueue(self, payload):
                return {"job_id": "job-1", "status": "queued", "status_url": "/x"}

        agent = UGCVideoAutomationAgent(queue_service=QueueStub())
        result = agent.enqueue(
            produto="Mixer",
            dor="demora",
            beneficios=["compacto", "rápido"],
            publico="mulheres 25-40",
        )
        self.assertEqual(result["job_id"], "job-1")


if __name__ == "__main__":
    unittest.main()
