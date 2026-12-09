# helix-sandbox

Protótipo para **analisar áudio de guitarra e gerar preset `.hlx` para Line 6 HX Stomp XL**.

## O que já existe

- Documentação do escopo em `docs/audio_to_hlx_scope.md`.
- Pipeline Python em `src/hlx_generator/pipeline.py` com:
  - carregamento de áudio (`librosa`),
  - extração de features de dinâmica/espectro,
  - inferência heurística de perfil de timbre,
  - geração de `.hlx` com base em template,
  - validação estrutural básica do payload.
- CLI em `src/hlx_generator/cli.py` com suporte a template externo (`--template-hlx`).
- Testes unitários em `tests/test_pipeline.py`.

## Execução local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.hlx_generator.cli caminho/do/audio.wav \
  --template-hlx caminho/do/preset_base.hlx \
  --output out/meu_preset.hlx \
  --name "Meu Preset IA"
```

## Testes

```bash
python -m unittest discover -s tests -p 'test_*.py'
```

## Observação importante

Para maior chance de importação sem erro no HX Edit, use um `.hlx` exportado do seu próprio firmware como template e mantenha a estrutura original de blocos.
