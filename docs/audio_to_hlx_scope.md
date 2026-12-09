# Projeto: Áudio ➜ Preset `.hlx` (HX Stomp XL)

## 1) Objetivo de negócio e objetivo técnico

### Objetivo de negócio
Criar um fluxo que receba um áudio de referência de guitarra e produza um preset `.hlx` importável no Line 6 HX Stomp XL, com timbre perceptualmente próximo ao áudio de entrada.

### Objetivo técnico (MVP)
1. Ler arquivo de áudio (WAV/MP3/FLAC).
2. Extrair descritores de timbre relevantes.
3. Estimar uma cadeia de sinal (amp, cab/IR, drive, EQ, comp, modulações, ambiências).
4. Mapear esses descritores para parâmetros de blocos de preset.
5. Exportar JSON em formato `.hlx` válido.

---

## 2) Descobertas iniciais (pesquisa + engenharia reversa)

Durante a análise inicial:
- Encontramos exemplos públicos de presets `.hlx` em repositórios GitHub (ex.: `basstones/stomp_xl_presets`), confirmando que o arquivo é serialização JSON.
- Um arquivo de exemplo possui estrutura de alto nível com chaves `data`, `meta`, `schema`, `version`.
- Dentro de `data.tone`, há estruturas por DSP/snapshots e blocos (`dsp0.block0`, `dsp0.block1`, etc.), além de `inputA`, `outputA`, `split`, `join`, `controller`, `footswitch`, etc.

> Observação importante: para robustez de importação, devemos validar cada preset gerado no HX Edit/HX Stomp real, porque o formato pode variar por versão de firmware/app.

---

## 3) Escopo recomendado por fases

## Fase 0 — Base de conhecimento de presets
- Coletar um conjunto de presets `.hlx` reais (clean, crunch, hi-gain, ambient, lead).
- Catalogar:
  - Tipos de bloco usados.
  - Intervalos de parâmetros reais.
  - Relações comuns (ex.: hi-gain + low cut em cab + gate).
- Criar “biblioteca de templates” de cadeias válidas.

## Fase 1 — Pipeline determinístico (sem LLM gerar JSON cru)
- Extração DSP clássica de features.
- Regras heurísticas para escolha de cadeia e faixa de parâmetros.
- Geração de `.hlx` a partir de template conhecido.

**Meta:** gerar presets importáveis e coerentes antes de otimizar qualidade tímbrica fina.

## Fase 2 — Otimização por similaridade de áudio
- Renderizar áudio de teste (reamp/simulação) e comparar com alvo.
- Ajustar parâmetros automaticamente com busca:
  - Bayesian Optimization,
  - CMA-ES,
  - ou algoritmo genético.

## Fase 3 — IA generativa / assistida
- LLM para explicar decisões e sugerir macro ajustes.
- Modelo de regressão (ou pequeno transformer/tabular model) para prever parâmetros iniciais a partir das features.
- Interface conversacional: “mais brilho”, “menos compressão”, “mais ambiência”.

---

## 4) Arquitetura do sistema

```text
[Áudio de referência]
        |
        v
[Pré-processamento]
- mono/stereo policy
- normalização
- segmentação
        |
        v
[Extração de Features]
- RMS/LUFS
- centroid/rolloff/flatness
- ZCR
- HPSS ratio
- dynamic range
- rough pitch/f0 stats
        |
        v
[Inferência de cadeia]
- classificador de estilo
- regras (if/else + score)
- seleção template HLX
        |
        v
[Mapeamento de parâmetros]
- drive, tone, presence, sag
- cab low/high cut
- delay/reverb mix/time
        |
        v
[Validador HLX]
- schema checks
- ranges
- campos obrigatórios
        |
        v
[Exportador .hlx]
```

---

## 5) Features de áudio sugeridas

### Dinâmica
- `rms_mean`, `rms_std`
- crest factor
- faixa dinâmica curta (short-term)

### Espectro
- centroid médio e desvio
- rolloff 85%/95%
- flatness (sujeira/noise)
- razão de energia por bandas (grave/médio/agudo)
- low-end tightness (80–150 Hz)

### Distorção e textura
- harmônico vs. percussivo (HPSS)
- inharmonicity aproximada
- densidade espectral (proxy de ganho)

### Tempo/modulação/ambiência
- estimativa de cauda de reverb (RT proxy)
- detecção de delays por autocorrelação
- micro variação de pitch (chorus/vibrato proxy)

---

## 6) Estratégia de mapeamento (feature ➜ parâmetros)

Exemplos de heurística inicial:
- `spectral_centroid` alto + baixa flatness -> timbre brilhante limpo:
  - amp clean, drive baixo, presence moderada.
- `flatness` alta + RMS comprimido -> high gain comprimido:
  - drive alto, noise gate, low cut em cab, médios ajustados.
- alta energia de cauda temporal -> reverb mix/decay maiores.
- picos periódicos de autocorrelação pós-transiente -> delay provável.

Esse mapeamento deve ser calibrado com A/B auditivo.

---

## 7) Papel da IA (prático)

### Onde usar IA imediatamente
- Classificação de “família de timbre” (clean/crunch/high-gain/lead/ambient).
- Regressão inicial de parâmetros principais (gain, bass, mid, treble, presence, master).

### Onde NÃO depender de IA no início
- Escrever JSON `.hlx` do zero sem template válido.
- Garantir compatibilidade de firmware sem validação.

**Recomendação:** IA para “adivinhar parâmetros”; templates para garantir estrutura válida.

---

## 8) Formato `.hlx`: riscos e validação

Riscos principais:
1. IDs/campos obrigatórios mudarem por firmware.
2. Valores fora de faixa quebrarem importação.
3. Ordem/estrutura de blocos ter dependências implícitas.

Mitigações:
- Usar presets exportados oficialmente como base.
- Nunca remover campos desconhecidos sem teste.
- Criar validador local com regras de intervalo e chaves esperadas.
- Testes de importação no HX Edit por versão alvo.

---

## 9) Plano de implementação sugerido (4 sprints)

### Sprint 1 (MVP funcional)
- Loader de áudio.
- Extração de features básica (librosa + numpy).
- Template `.hlx` fixo.
- Mapeamento heurístico simples.
- Exportação `.hlx` + validação mínima.

### Sprint 2 (qualidade)
- Mais features (HPSS, bandas, envelope).
- Score de similaridade áudio-alvo x áudio-gerado (offline).
- Ajuste automático de 5–10 parâmetros críticos.

### Sprint 3 (ML)
- Dataset de pares {features, parâmetros}.
- Treino de modelo de regressão/tabular.
- Inicialização de preset via modelo + refinamento heurístico.

### Sprint 4 (produto)
- CLI estável e logs.
- Modo batch.
- Relatório explicando decisões do preset.

---

## 10) Dependências recomendadas

- **DSP/áudio:** `librosa`, `numpy`, `scipy`, `soundfile`.
- **ML opcional:** `scikit-learn`, `xgboost`, `optuna`.
- **Validação:** `pydantic` (ou `jsonschema`).
- **CLI:** `typer`.
- **Visualização/debug:** `matplotlib`, `pandas`.

---

## 11) Critérios de sucesso

- Preset `.hlx` gerado e importável sem erro.
- Similaridade tímbrica subjetiva “aceitável” em teste cego inicial.
- Pipeline reproduzível (mesmo áudio => mesmo preset base).
- Tempo de execução razoável (< 30s no modo heurístico).

---

## 12) Próximos passos imediatos

1. Construir parser/exportador `.hlx` baseado em template real.
2. Implementar extrator de features com `librosa`.
3. Criar mapeador heurístico inicial (clean/crunch/high-gain).
4. Gerar primeiro preset e validar importação no HX Edit.
5. Iterar com ajustes auditivos guiados por métricas.
