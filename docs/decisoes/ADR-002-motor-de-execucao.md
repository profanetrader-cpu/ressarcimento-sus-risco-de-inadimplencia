# ADR-002 — Motor de execução por etapa

**Status:** aceito · **Data:** 01/09/2026

## Contexto

O projeto atravessa duas ordens de grandeza. A varredura das fontes brutas percorre a ordem de
**10,5 milhões de linhas** de atendimento em 25 arquivos anuais; o painel analítico final tem
**milhares** de linhas. *(Cifras de contexto herdadas da fase de seleção do problema; o congelamento da I1 as
confirmou — 10.507.502 linhas e 3.685 operadora-anos.)* Usar o mesmo motor nos dois extremos é errado nos dois sentidos: um motor distribuído em
3.685 linhas é peso morto, e leitura ingênua de 10,5 milhões de linhas em memória é imprudente.

## Decisão

**O motor é escolhido por etapa, e a escolha é declarada no cabeçalho de cada módulo.**

| Etapa | Motor | Motivo |
|---|---|---|
| Coleta e verificação de integridade | biblioteca padrão | É leitura de bytes e checagem de hash; dependência aqui é risco sem ganho |
| Conformação das fontes brutas | pandas, **um arquivo de origem por vez**, com gravação incremental em Parquet (`pyarrow.ParquetWriter`) | As duas tabelas grandes nunca existem inteiras em memória; o pico fica no tamanho do maior arquivo, não da série |
| Leitura das tabelas conformadas | Parquet com projeção de colunas e filtro na leitura | Formato colunar: cada etapa abre só as colunas e as linhas que usa |
| Integração e análise | pandas | O painel cabe folgadamente em memória, e a expressividade acelera a análise |
| Publicação | pandas | Tabelas finas |

## Alternativas consideradas

**PySpark em todo o pipeline.** Descartado. O volume que justificaria Spark aparece só na varredura
inicial, que é sequencial e limitada por E/S — Spark não a torna mais rápida e acrescenta uma
dependência de JVM ao ambiente. Adotar Spark aqui seria escolher a ferramenta antes do problema, e o projeto tem
regra explícita contra técnica sem justificativa.

**Banco relacional intermediário.** Descartado por não haver consulta interativa no fluxo: o
pipeline é lote, do bruto ao painel, e um banco acrescentaria estado a gerenciar.

## Consequências

O ambiente fica leve e o contêiner sobe rápido. A justificativa do contêiner **não é** o motor de
análise — é que a máquina hospedeira não tem biblioteca de análise nem gerenciador de pacotes, e o
ambiente precisa ser reprodutível na máquina de terceiros (restrição **RT4**, em
`01-requisitos-e-rastreabilidade.md` §3).

Se em algum momento a varredura deixar de caber no tempo aceitável, a decisão é revisitada por um
novo ADR — não por acréscimo silencioso de dependência.

**Nota de 04/12/2026 — o que a primeira implementação fazia, e o que foi medido.** A primeira
versão da conformação lia cada fonte inteira e concatenava tudo em memória antes de gravar —
o contrário do que esta decisão dizia. Medido: pico de **12,5 GB** de RAM, o que impede a
reprodução em máquina de 8 GB ou no limite padrão de memória de uma máquina virtual de contêiner.
Reescrita para um arquivo por vez com gravação incremental, o pico caiu para cerca de **3 GB**
com as mesmas saídas. O detalhe está em `08-desafios-tecnicos.md`.
