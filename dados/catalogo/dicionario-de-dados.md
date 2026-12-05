# Dicionário de dados

Coluna a coluna, das quatro fontes conformadas em `dados/processados/1-conformado/`. Tipo é o tipo
**depois** da conformação (`src/transformacao/conformar.py`), não o texto bruto do CSV. Cobertura
real por coluna, medida, está em
[`relatorios/tabelas/perfil-qualidade.csv`](../../relatorios/tabelas/perfil-qualidade.csv) — este
documento explica o que cada campo *significa*; aquele mede o que cada campo *tem*.

---

## `ressarcimento.atendimentos` — grão: linha de atendimento (10.507.502 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| `COMPETENCIA` | texto `AAAA-MM` | Mês do atendimento |
| `ano_competencia` | texto `AAAA` | Ano derivado de `COMPETENCIA` — chave de partição por ano |
| `ABI` | texto | Aviso de Beneficiário Identificado — etapa em que a ANS identifica o atendimento como cobrável |
| `NUM_ATENDIMENTO` | texto | Identificador do atendimento — praticamente único por linha |
| `TIPO_ATENDIMENTO` | texto | Código do tipo de atendimento (internação, consulta etc.) |
| `REGISTRO_OPERADORA` | texto, 6 dígitos | Chave da operadora — normalizada com zero à esquerda |
| `RAZAO_SOCIAL` | texto | Nome da operadora no momento do atendimento |
| `MODALIDADE_OPERADORA` | texto | Medicina de grupo, cooperativa médica, seguradora etc. |
| `SITUACAO_OPERADORA` | texto | Ativa / inativa, no momento do atendimento |
| `CD_CNES` | texto | Código do estabelecimento de saúde |
| `STATUS_ANALISE_ATENDIMENTO` | texto | Resultado da análise administrativa do atendimento (impugnado, não impugnado etc.) |
| `VALOR_ATENDIMENTO` | `float` | Valor do atendimento individual — **não** deduplicado, não somar direto |
| `VALOR_COBRADO` | `float` | Valor cobrado atribuído a esta linha — mesma ressalva |
| `GRU_EMITIDA` | texto (`Sim`/`Não`) | Se este atendimento já tem GRU emitida |
| `NUMERO_GRU` | texto | **Chave da cobrança** — vários atendimentos compartilham a mesma GRU; deduplicar por aqui antes de somar (ADR-004) |
| `SITUACAO_GRU` | texto | Estado da guia (pendente, paga, suspensa por decisão judicial etc.) |
| `VALOR_ORIGINAL_GRU` | `float` | Valor original da guia — repete-se em toda linha da mesma GRU |
| `VALOR_ATUALIZADO_GRU` | `float` | Valor com juros/multa, só preenchido após atualização (cobertura baixa por natureza) |
| `DATA_EMISSAO_GRU` | data | Emissão da guia |
| `DATA_VENCIMENTO_GRU` | data | Vencimento da guia |
| `DATA_PAGAMENTO_GRU` | data | Preenchida só se paga — base do desfecho "pagou integralmente" (ADR-007) |
| `DATA_DIVIDA_ATIVA` | data | Preenchida só se inscrita em dívida ativa — desfecho principal (ADR-007) |
| `STATUS_PARCELAMENTO` | texto | Deferido, quitado, cancelado, proposto — muda "não pagou" para "renegociou" |
| `DATA_ATUALIZACAO_ARQUIVO` | data | Quando a ANS atualizou este registro no portal — **não é** a data do fato |
| `_arquivo_origem` | texto | Nome do arquivo-fonte (ano) — linhagem, não entra em análise |

## `ressarcimento.gru` — grão: guia de cobrança (148.468 linhas, deduplicada de `atendimentos`)

Mesmas colunas de GRU acima (`NUMERO_GRU`, `REGISTRO_OPERADORA`, `COMPETENCIA`, `SITUACAO_GRU`,
`VALOR_ORIGINAL_GRU`, `VALOR_ATUALIZADO_GRU`, as quatro datas, `STATUS_PARCELAMENTO`,
`GRU_EMITIDA`), uma linha por `NUMERO_GRU`. **É a tabela a usar para somar valor** — a de
atendimentos não deve ser somada diretamente.

## `diops.demonstracoes` — grão: operadora × trimestre × conta contábil (29.865.300 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| `DATA` | data | Data de referência do trimestre contábil |
| `REG_ANS` | texto, 6 dígitos | Chave da operadora — mesma normalização de `REGISTRO_OPERADORA` |
| `CD_CONTA_CONTABIL` | texto | Código da conta do plano de contas padrão da ANS |
| `DESCRICAO` | texto | Nome da conta contábil |
| `VL_SALDO_FINAL` | `float` | Saldo da conta ao fim do trimestre — é a fonte da receita no denominador da carga (ADR-004, conta 311, contraprestações líquidas) |
| `VL_SALDO_INICIAL` | `float`, nulo antes do 4º trimestre de 2021 | Saldo ao início do trimestre — só existe no layout mais recente |
| `ano`, `trimestre` | inteiro | Extraídos do nome do arquivo — linhagem |

## `iep.indice` — grão: operadora × competência (227.406 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| `COMPETENCIA` | texto `AAAA-MM` | Mês de referência do índice — normalizado das quatro notações em que a fonte o publica |
| `CODIGO_OPERADORA` | texto, 6 dígitos | Chave da operadora |
| `RAZAO_SOCIAL` | texto | Nome da operadora |
| `SITUACAO_OPERADORA` | texto | Situação cadastral na competência |
| `VALOR_PAGO_ACUMULADO` | `float` | Pago, **acumulado desde o início da série** — não é fluxo do mês |
| `VALOR_PARCELADO_ACUMULADO` | `float` | Parcelado, acumulado |
| `VALOR_COBRADO_ACUMULADO` | `float` | Cobrado, acumulado — é o denominador de `INDICE_ADIMPLENCIA` |
| `INDICE_ADIMPLENCIA` | `float` (fração 0–1) | `(pago + parcelado) / cobrado`, acumulado, como a ANS o publica; 17 valores `Inf%` da origem ficam nulos |
| `VALOR_PAGO_ACUMULADO_5ANOS` etc. | `float`, nulo antes de 2021-08 | Mesmas métricas numa janela de 5 anos — só existe no layout de 13 colunas |
| `DT_ATUALIZACAO` | data, nulo antes de 2021-08 | Quando a ANS publicou esta linha — só existe no layout de 13 colunas |
| `_arquivo_origem` | texto | Nome do arquivo-fonte — linhagem |

**Sendo acumulado, o valor cobrado nunca deveria cair de uma competência para a seguinte por
definição.** 2.049 quebras foram encontradas em 756 operadoras — contadas e marcadas, não
corrigidas (ADR-005; detalhe em `docs/03-fontes-e-coleta.md` §4).

## `cadastro.ativas` / `cadastro.canceladas` — grão: operadora

| Coluna | Tipo | O que é |
|---|---|---|
| `REGISTRO_OPERADORA` | texto, 6 dígitos | Chave da operadora |
| `CNPJ` | texto | CNPJ da operadora |
| `RAZAO_SOCIAL`, `NOME_FANTASIA` | texto | Identificação — nunca aparecem em resultado, que é sempre agregado |
| `MODALIDADE` | texto | Mesma tipologia de `MODALIDADE_OPERADORA` |
| `CIDADE`, `UF` | texto | Sede registrada; a UF é usada na estratificação |
| `REGIAO_DE_COMERCIALIZACAO` | texto | Onde a operadora comercializa planos |
| `DATA_REGISTRO_ANS` | data | Quando a operadora foi registrada |
| `DATA_DESCREDENCIAMENTO`* | data | Só em `canceladas` — quando saiu do mercado |
| `MOTIVO_DO_DESCREDENCIAMENTO`* | texto | Só em `canceladas` |
| `situacao` | texto (`ativas`/`canceladas`) | Coluna acrescentada na conformação — de qual das duas fontes a linha veio |

O arquivo bruto do cadastro traz também logradouro, telefone, fax, e-mail e nome e cargo do
representante legal. **Essas colunas não passam da leitura**: não são usadas e não são gravadas
em nenhuma camada processada.

---

## Camada `2-integrado` — agregações operadora × ano (I2)

Grão de todas as três tabelas: `REGISTRO_OPERADORA` × `ano`. Linhagem completa (de qual campo
bruto vem cada coluna) em [`linhagem.md`](linhagem.md).

- **`numerador_ressarcimento.parquet`**: `cobrado_ano`, `n_gru`, contagens por flag de desfecho
  (`n_divida_ativa`, `n_pago`, `n_suspensao_judicial`, `n_parcelamento_deferido`,
  `n_parcelamento_solicitado`, `n_pendente` — flags **independentes**, uma GRU pode ter mais de uma
  verdadeira), `taxa_divida_ativa` (intensidade intra-operadora — **não** é o alvo do desfecho
  principal, que é por presença), `pago_valor`, `parcelado_valor` (guias em parcelamento deferido
  ou quitado, sem pagamento registrado), `em_aberto_valor` (cobrado − pago − parcelado) e
  `adimplencia_valor` (pago ÷ cobrado). As definições dos estados estão num lugar só:
  `src/comum/desfechos.py`.
- **`receita_diops.parquet`**: `receita_anual` (4º trimestre, cadeia de queda) e `nivel_receita`
  (`contraprestacoes_liquidas` / `receitas_assistencia_saude` / `receita_total` / `ausente` — qual
  conta do plano de contas foi usada, registrado por observação conforme ADR-004).
- **`fluxo_iep.parquet`**: `fluxo_cobrado`, `fluxo_pago` (diferença do acumulado entre o fim de dois
  anos, clipada em zero — nunca negativa), `INDICE_ADIMPLENCIA` (última competência do ano, não
  diferenciado).

## Camada `3-analitico` — os dois painéis (I2)

Contrato formal em `config/esquemas/painel-maduro.yml` e `painel-fluxo.yml`. `*-com-carga.parquet`
é o subconjunto com receita positiva e carga definida — a versão a usar para qualquer cálculo
com `carga`; o
`.parquet` sem sufixo mantém todas as linhas, inclusive as sem receita, para medir cobertura.

- **`painel-maduro/`**: operadora × ano, 2015–2019. `carga = cobrado_ano / receita_anual`. Alvo
  principal: presença de dívida ativa (`n_divida_ativa > 0`), não a coluna `taxa_divida_ativa`.
- **`painel-fluxo/`**: operadora × ano, 2016 em diante. `carga = fluxo_cobrado / receita_anual`.
  Cobertura de receita abaixo do limiar declarado — ver `docs/04-analise-exploratoria.md` §5.

**Regra dura, verificada em `verificacao/dados/contratos.py` (`paineis_nunca_combinados`):** fora
do módulo que os constrói, nenhum módulo de `src/` referencia os dois painéis (ADR-005).
