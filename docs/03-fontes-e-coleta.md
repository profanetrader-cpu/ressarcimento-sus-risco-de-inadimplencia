# Fontes e coleta

RE2. Cada fonte é pública, da ANS, sem dado pessoal de beneficiário. Detalhe por arquivo — origem,
tamanho, hash — em [`dados/brutos/MANIFESTO.md`](../dados/brutos/MANIFESTO.md); contrato de esquema
por safra em [`config/esquemas/`](../config/esquemas/); espelho legível em
[`config/fontes.yml`](../config/fontes.yml). Instantâneo congelado em **02/09/2026**
(ADR-003) — `dados/brutos/` é imutável a partir daqui, e uma cópia versionada e fatiada vive em
`dados/instantaneo/` (`./tarefa restaurar-instantaneo` reconstrói `dados/brutos/` de lá com o
SHA-256 conferido, sem depender do portal estar no ar).

---

## 1. As quatro fontes

| Fonte | Grão | Período coletado | Arquivos | Volume | Layouts (safras) |
|---|---|---|---:|---:|---:|
| **Ressarcimento ao SUS** | linha de atendimento | 2001–2025 | 1 ZIP, 25 membros CSV | 427.683.156 B (408 MiB) | 1 |
| **DIOPS** — demonstrações contábeis trimestrais | operadora × trimestre × conta | 2015–2025 | 43 ZIP (de 44 esperados) | 337.299.181 B (322 MiB) | 2 |
| **IEP** — Índice de Efetivo Pagamento | operadora × competência | 2014-07–2026-07 | 85 CSV | 27.534.174 B (26 MiB) | 2 |
| **Cadastro de operadoras** | operadora | posição 2026-08/09 | 2 CSV (ativas + canceladas) | 1.382.510 B (1,3 MiB) | 2 |

**Total: 131 arquivos, 793.899.021 bytes (757 MiB)** nas quatro fontes de modelagem, mais um quinto
arquivo de referência (abaixo) usado só para reconciliar, não para modelar.

**Tipo de dado e acesso.** Todas são dado **estruturado**, em CSV delimitado por ponto e vírgula
(soltos ou dentro de ZIP), obtidas por **download direto** do portal de dados abertos da ANS — sem
API, sem autenticação, sem raspagem:

| Fonte | Endereço |
|---|---|
| Ressarcimento ao SUS | `https://dadosabertos.ans.gov.br/FTP/PDA/dados_ressarcimento_SUS_operadora_planos_saude/ressarc_SUS_operadora_plano.zip` |
| DIOPS | `https://dadosabertos.ans.gov.br/FTP/PDA/demonstracoes_contabeis/{ano}/{trimestre}T{ano}.zip` |
| IEP | `https://dadosabertos.ans.gov.br/FTP/PDA/ressarcimento_ao_SUS_indice_efetivo_pagamento/` |
| Cadastro | `https://dadosabertos.ans.gov.br/FTP/PDA/operadoras_de_plano_de_saude_ativas/Relatorio_cadop.csv` (e `Relatorio_cadop_canceladas.csv`) |

O cadastro, como a ANS o publica, traz endereço, telefone, e-mail e nome do representante legal
de cada operadora. Nada disso é usado: a conformação mantém só registro, CNPJ, nome, modalidade,
município, UF e datas.

Método de coleta, igual nas quatro: download em série (paralelismo 1), resumível por `Range`,
tamanho exato do servidor como único critério de parada — nunca o status HTTP
(`src/comum/rede.py`). Integridade checada na origem: CRC-32 de todo membro de ZIP contra o
diretório central, tipo do membro validado por assinatura de bytes antes de aceitar como CSV,
ZIP64 resolvido pela biblioteca padrão (`src/comum/zipseguro.py`). Encoding nunca suposto: cadeia
`utf-8-sig → utf-8 → cp1252 → latin-1`, decidida na conformação sobre o arquivo inteiro, não
sobre os primeiros bytes (`src/transformacao/conformar.py`). Os 25 anos do ressarcimento vêm em
`cp1252`.

## 2. Uma lacuna real, não uma falha de coleta

`3T2017.zip` do DIOPS devolve **HTTP 404 do próprio portal da ANS** — confirmado por `HEAD`
isolado e repetido, não por timeout nem erro de rede. É tratada como lacuna declarada: a coleta
segue para o trimestre seguinte, e o arquivo ausente é registrado no manifesto em vez de
interromper a coleta ou ser preenchido por suposição. Nenhuma outra lacuna foi encontrada nos 44
arquivos esperados.

## 3. O que o cabeçalho e o conteúdo reais revelaram

Todo cabeçalho de todo arquivo da série foi lido — não só as pontas —, e a conformação recusa
arquivo cujo cabeçalho não seja um dos layouts conhecidos.

- **DIOPS tem dois layouts de colunas**: 26 arquivos só com `VL_SALDO_FINAL` e 17, a partir do 4º
  trimestre de 2021, com `VL_SALDO_INICIAL` também.
- **E três formatos de data, que não acompanham o layout**: `DD/MM/AAAA` em 28 arquivos,
  `AAAA-MM-DD` em 14 e `AAAA/MM/DD` em 1. O formato é detectado e convertido por arquivo; formato
  desconhecido derruba a execução em vez de ser adivinhado.
- **Um arquivo do DIOPS traz 155.525 linhas inteiramente vazias** (`2T2018.zip`, um quinto do
  arquivo). São descartadas e contadas — mantidas, inflariam a contagem de lançamentos e criariam
  uma operadora que não existe.
- **IEP tem dois layouts de colunas**: 25 arquivos com 8 colunas (6 anuais, de 2014 a 2019, e 19
  mensais, de 2020-01 a 2021-07) e 60 mensais com 13 colunas, de 2021-08 em diante.
- **E a competência do IEP vem em quatro notações**: `2014/07`, `2015//04`, `201601` e `2021-08`.
  Todas são normalizadas para `AAAA-MM`; sem isso a ordenação da série acumulada sai errada sem
  nenhum erro (§4).
- **O arquivo do IEP de 2014 usa separador de milhar** (`12.134.038,85`); os demais, não. A
  convenção é decidida por coluna em cada arquivo.
- **17 índices do IEP vêm como `Inf%`** — divisão por zero já na origem. Viram nulo, e são
  contados.
- **Ressarcimento tem um layout único** nos 25 anos — 23 colunas idênticas de 2001 a 2025.

## 4. Conformação — tipos, encoding, chaves e deduplicação

`src/transformacao/conformar.py`. Nenhuma regra de negócio: só tipo, chave e deduplicação — a
métrica é construída na I3.

- **Um arquivo de origem por vez.** Cada arquivo é lido, tipado e gravado como um bloco do
  Parquet antes de o seguinte ser aberto; as tabelas grandes nunca ficam inteiras em memória
  ([ADR-002](decisoes/ADR-002-motor-de-execucao.md)).
- **Decimal com vírgula → `float`**, **data → ISO**, convertidos **por arquivo** — detectar o
  formato numa coluna já concatenada leria o de um único arquivo e transformaria os outros em nulo.
- **Toda conversão conta o que virou nulo.** Valor que existia como texto e não pôde ser
  convertido aparece no log e na saída da etapa. Na execução publicada: 17, todos `Inf%` do IEP.
- **Registro da operadora normalizado**: preenchimento à esquerda para seis dígitos nos dois
  lados de toda junção futura.
- **Deduplicação pela chave da cobrança** (`NUMERO_GRU`) **antes de qualquer soma** — somar
  `VALOR_ORIGINAL_GRU` por linha de atendimento, sem deduplicar, produz R$ 26,53 trilhões; a soma
  correta, deduplicada por GRU, é R$ 12,98 bilhões. **A soma por linha infla o total em 2.044,8×**
  (`relatorios/tabelas/deduplicacao-por-gru.csv`) — não a simples razão entre linhas e GRUs, que é
  52 linhas por guia: as guias com mais atendimentos repetem o próprio valor mais vezes e são
  também as de maior valor, então o fator em valor é muito maior que o fator em contagem.
- **Verificado, não suposto**: nenhuma das 148.468 GRUs mistura operadora, e nenhuma tem atributo
  da guia (situação, valor, datas, parcelamento) diferente entre suas linhas; 69 (0,046%)
  consolidam atendimentos de dois anos-competência — 65 entre 2001 e 2002 e 4 entre 2002 e 2003,
  no início do programa (ADR-004). Ficam atribuídas ao ano mais antigo.
- **Quebra de monotonicidade do IEP** (série acumulada por operadora): 2.049 quebras em 756
  operadoras, contadas e marcadas — não corrigidas em silêncio, porque uma queda no acumulado é
  sinal de republicação, não ruído a suavizar (ADR-005). A primeira contagem deu 6.099 em 1.256:
  dois terços eram artefato da competência ordenada como texto em quatro notações.

## 5. Volume processado

| Fonte | Linhas conformadas | Arquivos | Operadoras distintas |
|---|---:|---:|---:|
| Ressarcimento — atendimentos | 10.507.502 | 25 | 1.739 |
| Ressarcimento — GRUs (deduplicadas) | 148.468 | — | 1.660 |
| DIOPS — lançamentos contábeis | 29.865.300 | 43 | 1.580 |
| IEP — competências | 227.406 | 85 | 1.690 |
| Cadastro — ativas / canceladas | 1.115 / 3.067 | 2 | — |

Bytes por fonte em [`relatorios/tabelas/volume-por-fonte.csv`](../relatorios/tabelas/volume-por-fonte.csv);
linhas e operadoras distintas por coluna em
[`relatorios/tabelas/perfil-qualidade.csv`](../relatorios/tabelas/perfil-qualidade.csv). O DIOPS
tem 30.020.825 linhas no bruto; 155.525 são inteiramente vazias e ficam de fora.

## 6. Reconciliação contra o total oficial

A própria ANS publica um total acumulado (`PDA_Cobranca_e_Arrecadacao_SUS.csv`,
competência 2026/07) — fonte de referência, não uma das quatro de modelagem. A soma própria,
deduplicada por `NUMERO_GRU`, é conferida contra ele:

| Grandeza | Medido (soma própria) | Oficial (ANS) | Diferença |
|---|---:|---:|---:|
| Cobrado | R$ 12.976.117.646,36 | R$ 12.978.752.081,00 | **−0,0203%** |
| Pago | R$ 6.063.780.413,58 | R$ 6.064.462.044,07 | **−0,0112%** |

Tabela completa em [`relatorios/tabelas/reconciliacao.csv`](../relatorios/tabelas/reconciliacao.csv).
A referência só existe como total acumulado: a reconciliação valida a soma de 2001 a 2025, não
cada ano nem cada operadora.

## 7. Perfil de qualidade — o que "campo preenchido" realmente cobre

Publicado por coluna em
[`relatorios/tabelas/perfil-qualidade.csv`](../relatorios/tabelas/perfil-qualidade.csv). Alguns
números que importam para a leitura dos painéis:

- `NUMERO_GRU` e os campos ligados à GRU (`VALOR_ORIGINAL_GRU`, datas de emissão/vencimento) têm
  cobertura de **73,49%** dos atendimentos — o resto (26,51%) são atendimentos sem GRU
  (`GRU_EMITIDA = "Não"`: em análise, contestados ou ainda não cobrados). Não é dado faltando, e
  não entra em nenhuma soma de valor.
- `DATA_PAGAMENTO_GRU` cobre **36,76%**; `DATA_DIVIDA_ATIVA`, **11,39%** — consistente com a
  maturação lenta do desfecho que o ADR-007 já previa.
- `VALOR_ATUALIZADO_GRU` cobre só **10,4%** — só é preenchido depois de algum evento de
  atualização (juros/multa), não em toda GRU.

Nenhum desses números usa a sentinela `"ND"` como preenchido — ela já entra como nulo na leitura.
