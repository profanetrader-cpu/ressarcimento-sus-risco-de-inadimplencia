# Linhagem

RQ16. De qual arquivo bruto vem cada campo dos dois painéis analíticos — a cadeia completa,
camada por camada. Convenção de nomes de arquivo em
[`dicionario-de-dados.md`](dicionario-de-dados.md).

---

## `painel-maduro-com-carga.parquet`

| Campo do painel | Vem de (camada 2-integrado) | Vem de (camada 1-conformado) | Vem do bruto |
|---|---|---|---|
| `REGISTRO_OPERADORA`, `ano` | `numerador_ressarcimento.parquet` (chave) | `ressarcimento.gru` — `REGISTRO_OPERADORA`, `COMPETENCIA` | `ressarc_SUS_operadora_plano.zip` |
| `cobrado_ano`, `n_gru` | idem — soma/contagem de `VALOR_ORIGINAL_GRU` por operadora-ano | `ressarcimento.gru` — `VALOR_ORIGINAL_GRU`, `NUMERO_GRU` | idem |
| `n_divida_ativa`, `taxa_divida_ativa` | idem — de `DATA_DIVIDA_ATIVA notna()` | `ressarcimento.gru` — `DATA_DIVIDA_ATIVA` | idem |
| `n_pago`, `pago_valor`, `adimplencia_valor` | idem — de `SITUACAO_GRU`/`DATA_PAGAMENTO_GRU` | `ressarcimento.gru` — `SITUACAO_GRU`, `DATA_PAGAMENTO_GRU` | idem |
| `parcelado_valor`, `em_aberto_valor` | idem — parcelamento deferido ou quitado sem pagamento registrado; cobrado − pago − parcelado | `ressarcimento.gru` — `STATUS_PARCELAMENTO`, `VALOR_ORIGINAL_GRU` | idem |
| `n_suspensao_judicial` | idem — `SITUACAO_GRU == "suspenso judicialmente (SCPJ)"` | `ressarcimento.gru` — `SITUACAO_GRU` | idem |
| `n_parcelamento_deferido`, `n_parcelamento_solicitado` | idem — de `STATUS_PARCELAMENTO` | `ressarcimento.gru` — `STATUS_PARCELAMENTO` | idem |
| `n_pendente` | idem — residual (nenhuma das flags acima) | idem | idem |
| `receita_anual`, `nivel_receita` | `receita_diops.parquet` — cadeia de fallback ADR-004, contas 311→31→3 | `diops.demonstracoes` — `VL_SALDO_FINAL`, `CD_CONTA_CONTABIL`, `trimestre == 4` | 43 ZIPs do DIOPS, `{ano}/{trimestre}T{ano}.zip` (44 esperados; `3T2017` não existe na fonte) |
| `carga` | calculado em `transformacao/paineis.py` — `cobrado_ano / receita_anual` | — | — (derivado, não vem de arquivo bruto) |

## `painel-fluxo-com-carga.parquet`

| Campo do painel | Vem de (camada 2-integrado) | Vem de (camada 1-conformado) | Vem do bruto |
|---|---|---|---|
| `REGISTRO_OPERADORA`, `ano` | `fluxo_iep.parquet` (chave) | `iep.indice` — `CODIGO_OPERADORA`, `COMPETENCIA` | 85 CSV do IEP |
| `fluxo_cobrado`, `fluxo_pago` | idem — diferença do acumulado entre o fim de dois anos, clipada em zero | `iep.indice` — `VALOR_COBRADO_ACUMULADO`, `VALOR_PAGO_ACUMULADO` | idem |
| `INDICE_ADIMPLENCIA` | idem — última competência do ano, sem diferenciar (já é razão) | `iep.indice` — `INDICE_ADIMPLENCIA` | idem |
| `receita_anual`, `nivel_receita` | mesma `receita_diops.parquet` do painel-maduro | `diops.demonstracoes` | mesmos 43 ZIPs do DIOPS |
| `carga` | calculado em `transformacao/paineis.py` — `fluxo_cobrado / receita_anual` | — | — |

## Covariáveis que entram na análise sem estar no painel

| Covariável | De onde vem | Medida em |
|---|---|---|
| Modalidade | `ressarcimento.atendimentos` — `MODALIDADE_OPERADORA`, primeira ocorrência do ano | no próprio ano de competência |
| UF | `cadastro.ativas` / `cadastro.canceladas` — `UF` | na data do instantâneo do cadastro (02/09/2026) — **não** contemporânea ao painel |
| "Ainda recebe cobrança" | `ressarcimento.gru` — existe guia com competência no ano de referência (`config/parametros.yml`) | 2025, posterior ao desfecho |
| "Cancelada no cadastro" | `cadastro.canceladas` — presença do registro | na data do instantâneo |
| Margem operacional, endividamento, ativo total | `diops.demonstracoes` — contas 1, 21, 23, 3 e 4 do 4º trimestre | no próprio ano |
| Atendimentos por guia | `ressarcimento.atendimentos` — linhas por `NUMERO_GRU` | — |
