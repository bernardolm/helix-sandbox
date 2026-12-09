from __future__ import annotations

from pathlib import Path

from .pipeline import AudioToHLXPipeline, PipelineConfig


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Gera preset HLX a partir de áudio de referência.")
    parser.add_argument("audio", type=Path, help="Caminho do arquivo de áudio de entrada")
    parser.add_argument("--output", type=Path, default=Path("out/generated.hlx"), help="Arquivo .hlx de saída")
    parser.add_argument("--name", type=str, default="AI Generated Preset", help="Nome do preset")
    parser.add_argument(
        "--template-hlx",
        type=Path,
        default=None,
        help="Template .hlx real exportado do HX Edit para servir de base",
    )
    args = parser.parse_args()

    pipeline = AudioToHLXPipeline(
        config=PipelineConfig(preset_name=args.name, template_hlx_path=args.template_hlx)
    )
    pipeline.run(audio_path=args.audio, output_hlx_path=args.output)
    print(f"Preset gerado em: {args.output}")


if __name__ == "__main__":
    main()
