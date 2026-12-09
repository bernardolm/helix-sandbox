from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.hlx_generator.pipeline import AudioToHLXPipeline, PipelineConfig


class PipelineTests(unittest.TestCase):
    def test_build_hlx_with_fallback_template(self) -> None:
        pipeline = AudioToHLXPipeline(PipelineConfig(preset_name="Preset Teste"))
        profile = pipeline.infer_tone_profile(
            {
                "rms_mean": 0.2,
                "rms_std": 0.01,
                "centroid_mean": 1200.0,
                "rolloff_mean": 3000.0,
                "zcr_mean": 0.03,
                "flatness_mean": 0.1,
            }
        )

        payload = pipeline.build_hlx_from_profile(profile)
        pipeline.validate_hlx_payload(payload)

        self.assertEqual(payload["data"]["meta"]["name"], "Preset Teste")
        self.assertIn("tone_profile", payload["meta"])

    def test_build_hlx_with_external_template(self) -> None:
        template = {
            "data": {
                "meta": {"name": "X"},
                "tone": {
                    "dsp0": {
                        "block_amp": {
                            "model": "US Deluxe Amp",
                            "parameters": {"drive": 3.0, "bass": 5.0, "mid": 5.0, "treble": 5.0, "presence": 5.0, "master": 5.0},
                        },
                        "block_cab": {"model": "2x12 Cab", "parameters": {"low_cut": 90.0, "high_cut": 8500.0}},
                        "block_gate": {"model": "Input NoiseGate", "parameters": {"threshold": -60.0}},
                        "block_reverb": {"model": "Dynamic Reverb", "parameters": {"mix": 10.0, "decay": 2.5}},
                    }
                },
            },
            "meta": {},
            "schema": "L6Preset",
            "version": 1,
        }

        with tempfile.TemporaryDirectory() as tmp:
            template_path = Path(tmp) / "template.hlx"
            template_path.write_text(json.dumps(template), encoding="utf-8")

            pipeline = AudioToHLXPipeline(
                PipelineConfig(preset_name="From Template", template_hlx_path=template_path)
            )
            profile = pipeline.infer_tone_profile(
                {
                    "rms_mean": 0.2,
                    "rms_std": 0.04,
                    "centroid_mean": 3200.0,
                    "rolloff_mean": 5000.0,
                    "zcr_mean": 0.08,
                    "flatness_mean": 0.2,
                }
            )
            payload = pipeline.build_hlx_from_profile(profile)
            pipeline.validate_hlx_payload(payload)

            dsp0 = payload["data"]["tone"]["dsp0"]
            self.assertNotEqual(dsp0["block_amp"]["parameters"]["drive"], 3.0)
            self.assertEqual(payload["data"]["meta"]["name"], "From Template")


if __name__ == "__main__":
    unittest.main()
