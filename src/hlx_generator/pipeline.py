from __future__ import annotations

import copy
import importlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class PipelineConfig:
    sample_rate: int = 44_100
    preset_name: str = "AI Generated Preset"
    template_hlx_path: Path | None = None


class AudioToHLXPipeline:
    """Pipeline para converter áudio de referência em preset HLX baseado em template."""

    def __init__(self, config: PipelineConfig | None = None) -> None:
        self.config = config or PipelineConfig()

    def run(self, audio_path: str | Path, output_hlx_path: str | Path) -> dict[str, Any]:
        audio_path = Path(audio_path)
        output_hlx_path = Path(output_hlx_path)

        waveform, sr = self.load_audio(audio_path)
        features = self.extract_features(waveform, sr)
        tone_profile = self.infer_tone_profile(features)
        hlx_data = self.build_hlx_from_profile(tone_profile)
        self.validate_hlx_payload(hlx_data)
        self.save_hlx(hlx_data, output_hlx_path)

        return hlx_data

    def load_audio(self, audio_path: Path) -> tuple[Any, int]:
        librosa = importlib.import_module("librosa")
        waveform, sr = librosa.load(str(audio_path), sr=self.config.sample_rate, mono=True)
        return waveform, sr

    def extract_features(self, waveform: Any, sample_rate: int) -> dict[str, float]:
        np = importlib.import_module("numpy")
        librosa = importlib.import_module("librosa")

        rms = librosa.feature.rms(y=waveform)[0]
        centroid = librosa.feature.spectral_centroid(y=waveform, sr=sample_rate)[0]
        rolloff = librosa.feature.spectral_rolloff(y=waveform, sr=sample_rate)[0]
        zcr = librosa.feature.zero_crossing_rate(y=waveform)[0]
        flatness = librosa.feature.spectral_flatness(y=waveform)[0]

        return {
            "rms_mean": float(np.mean(rms)),
            "rms_std": float(np.std(rms)),
            "centroid_mean": float(np.mean(centroid)),
            "rolloff_mean": float(np.mean(rolloff)),
            "zcr_mean": float(np.mean(zcr)),
            "flatness_mean": float(np.mean(flatness)),
        }

    def infer_tone_profile(self, features: dict[str, float]) -> dict[str, Any]:
        centroid = features["centroid_mean"]
        rms_std = features["rms_std"]
        flatness = features.get("flatness_mean", 0.0)

        if centroid < 1400 and flatness < 0.15:
            style = "warm_clean"
            drive = 1.8
            treble = 4.0
            gate_threshold = -72.0
        elif centroid < 2600:
            style = "crunch"
            drive = 4.4
            treble = 5.0
            gate_threshold = -68.0
        else:
            style = "bright_gain"
            drive = 6.4
            treble = 6.4
            gate_threshold = -62.0

        return {
            "style": style,
            "amp": {
                "drive": drive,
                "bass": 4.8,
                "mid": 5.2,
                "treble": treble,
                "presence": 5.0,
                "master": 6.0,
            },
            "cab": {
                "low_cut": 80.0,
                "high_cut": 8000.0 if style != "bright_gain" else 7200.0,
            },
            "gate": {"threshold": gate_threshold},
            "effects": {
                "reverb_mix": 18.0 if rms_std < 0.03 else 12.0,
                "reverb_decay": 5.0 if rms_std < 0.03 else 3.8,
            },
            "features": features,
        }

    def build_hlx_from_profile(self, tone_profile: dict[str, Any]) -> dict[str, Any]:
        payload = self._load_template_hlx()

        payload.setdefault("data", {}).setdefault("meta", {})["name"] = self.config.preset_name

        dsp0 = payload["data"]["tone"]["dsp0"]
        self._update_first_matching_block(dsp0, ["Amp"], tone_profile["amp"])
        self._update_first_matching_block(dsp0, ["Cab"], tone_profile["cab"])
        self._update_first_matching_block(dsp0, ["NoiseGate", "Gate"], tone_profile["gate"])
        self._update_first_matching_block(dsp0, ["Reverb"], {
            "mix": tone_profile["effects"]["reverb_mix"],
            "decay": tone_profile["effects"]["reverb_decay"],
        })

        payload.setdefault("meta", {})["tone_profile"] = tone_profile
        return payload

    def _update_first_matching_block(self, dsp0: dict[str, Any], accepted_models: list[str], updates: dict[str, Any]) -> None:
        for _, block in dsp0.items():
            if not isinstance(block, dict):
                continue
            model = str(block.get("model", ""))
            if any(tag.lower() in model.lower() for tag in accepted_models):
                params = block.setdefault("parameters", {})
                for key, value in updates.items():
                    if key in params:
                        params[key] = value
                return

    def validate_hlx_payload(self, payload: dict[str, Any]) -> None:
        required_top_level = ["data", "meta", "schema", "version"]
        missing = [k for k in required_top_level if k not in payload]
        if missing:
            raise ValueError(f"HLX inválido: faltando chaves {missing}")

        data = payload["data"]
        tone = data.get("tone", {})
        if "dsp0" not in tone:
            raise ValueError("HLX inválido: faltando data.tone.dsp0")

        name = data.get("meta", {}).get("name", "")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("HLX inválido: nome do preset vazio.")

    def save_hlx(self, hlx_data: dict[str, Any], output_hlx_path: Path) -> None:
        output_hlx_path.parent.mkdir(parents=True, exist_ok=True)
        with output_hlx_path.open("w", encoding="utf-8") as fp:
            json.dump(hlx_data, fp, ensure_ascii=False, indent=2)

    def _load_template_hlx(self) -> dict[str, Any]:
        if self.config.template_hlx_path:
            with self.config.template_hlx_path.open("r", encoding="utf-8") as fp:
                return json.load(fp)
        return copy.deepcopy(self._fallback_template_hlx())

    def _fallback_template_hlx(self) -> dict[str, Any]:
        return {
            "data": {
                "meta": {
                    "name": "Template Preset",
                    "application": "HX Edit",
                    "build_sha": "stub",
                    "modifieddate": 0,
                    "appversion": 0,
                },
                "device": 2162699,
                "device_version": 0,
                "tone": {
                    "dsp0": {
                        "inputA": {"model": "Input", "parameters": {}},
                        "block0": {"model": "NoiseGate", "parameters": {"threshold": -60.0}},
                        "block1": {
                            "model": "Amp",
                            "parameters": {
                                "drive": 4.0,
                                "bass": 5.0,
                                "mid": 5.0,
                                "treble": 5.0,
                                "presence": 5.0,
                                "master": 5.0,
                            },
                        },
                        "block2": {"model": "Cab", "parameters": {"low_cut": 80.0, "high_cut": 8000.0}},
                        "block3": {"model": "Reverb", "parameters": {"mix": 12.0, "decay": 4.0}},
                        "outputA": {"model": "Output", "parameters": {}},
                    },
                    "dsp1": {},
                    "global": {},
                    "controller": {},
                    "footswitch": {},
                    "snapshot0": {},
                    "snapshot1": {},
                    "snapshot2": {},
                    "snapshot3": {},
                    "variax": {},
                },
            },
            "meta": {
                "source": "audio-to-hlx-pipeline",
                "notes": "Estrutura inicial para iteração e validação em HX Edit",
            },
            "schema": "L6Preset",
            "version": 1,
        }

    def classify_guitar_style_ml(self, features: dict[str, float]) -> str:
        raise NotImplementedError

    def optimize_parameters_by_audio_similarity(
        self,
        target_audio_path: Path,
        initial_hlx: dict[str, Any],
    ) -> dict[str, Any]:
        raise NotImplementedError
