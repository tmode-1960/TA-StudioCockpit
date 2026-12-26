"""Unit tests for MusicMaker writer.model fallback, validation, and HTTP error formatting."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from modules.music_maker import comfy_client, music_service  # noqa: E402


class MusicWriterModelTests(unittest.TestCase):
    def test_format_http_error_omits_none_details(self) -> None:
        detail = {
            "error": {
                "message": "'gemma4_e4b_it_fp8_scaled.safetensors' is not a choice of the field 'writer.model'.",
                "details": None,
            },
            "node_errors": {
                "4": {
                    "class_type": "PlenioLocalLLM",
                    "errors": [{"message": "Invalid value", "details": None}],
                }
            },
        }
        out = comfy_client._format_http_error(400, detail, lang="en")
        self.assertNotIn("None", out)
        self.assertIn("writer.model", out)
        self.assertIn("Node 4 (PlenioLocalLLM): Invalid value", out)

    def test_resolve_model_field_value_no_hardcoded_gemma_when_choices_empty(self) -> None:
        with mock.patch.object(music_service, "get_field_choices", return_value=None):
            res = music_service.resolve_model_field_value("PlenioWriterChoice", "model", "Gemma 4 12B (auto)")
        self.assertEqual(res, "Gemma 4 12B (auto)")

    def test_extract_plenio_v2_field_choices_supports_list_and_dict(self) -> None:
        info_list = {
            "templates": [
                {
                    "id": "minimax-song",
                    "fields": [
                        {"name": "writer.model", "choices": ["gemma-4-12b-it-Q6_K.gguf", "auto"]},
                    ],
                }
            ]
        }
        self.assertEqual(
            music_service._extract_plenio_v2_field_choices(info_list, "minimax-song", "writer.model"),
            ["gemma-4-12b-it-Q6_K.gguf", "auto"],
        )

        info_dict = {
            "templates": [
                {
                    "id": "minimax-song",
                    "fields": {
                        "writer.model": {"options": [{"value": "model-a"}, {"id": "model-b"}]},
                    },
                }
            ]
        }
        self.assertEqual(
            music_service._extract_plenio_v2_field_choices(info_dict, "minimax-song", "writer.model"),
            ["model-a", "model-b"],
        )

    def test_build_plenio_v2_song_fields_skips_invalid_or_auto_writer_model(self) -> None:
        fake_client = mock.Mock()
        fake_client.object_info.return_value = {}
        fake_client.plenio_v2_info.return_value = {
            "templates": [
                {
                    "id": "minimax-song",
                    "fields": [
                        {"name": "writer.model", "choices": ["gemma-4-12B-it-qat-UD-Q4_K_XL.gguf"]},
                    ],
                }
            ]
        }
        with mock.patch.object(music_service, "client", return_value=fake_client):
            # Unsupported model gets omitted
            f1 = music_service._build_plenio_v2_song_fields(
                {"brief": {}, "options": {"writer_model": "gemma4_e4b_it_fp8_scaled.safetensors"}}
            )
            self.assertNotIn("writer.model", f1)

            # Placeholder "auto" gets omitted
            f2 = music_service._build_plenio_v2_song_fields(
                {"brief": {}, "options": {"writer_model": "Gemma 4 12B (auto)"}}
            )
            self.assertNotIn("writer.model", f2)

            # Case-insensitive matching choice is normalized and kept
            f3 = music_service._build_plenio_v2_song_fields(
                {"brief": {}, "options": {"writer_model": "gemma-4-12b-it-qat-ud-q4_k_xl.gguf"}}
            )
            self.assertEqual(f3.get("writer.model"), "gemma-4-12B-it-qat-UD-Q4_K_XL.gguf")


if __name__ == "__main__":
    unittest.main()
