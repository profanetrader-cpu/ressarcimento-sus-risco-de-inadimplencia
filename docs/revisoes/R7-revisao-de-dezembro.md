# Ata R7 — Revisão completa de dezembro

**Data:** 04/12/2026 · **Escopo:** todo o repositório — documentos, código, dados gerados,
reprodução · **Resultado: 13 defeitos corrigidos, cadeia reexecutada do zero; três pendências
continuam abertas**

## Como foi feita

Três frentes, separadas: o repositório lido só pelo que um leitor de fora recebe; cada cifra dos
documentos conferida contra tabelas, logs e o dado bruto; o código revisado contra os ADRs. Em
paralelo, a cadeia foi executada de novo, o pico de memória foi medido, e as hipóteses levantadas
foram conferidas no dado antes de qualquer correção. Nenhuma correção entrou só porque foi
apontada: cada uma foi reproduzida primeiro.

## O que mudou nos números

| Grandeza | Em 02/09 | Agora | Por quê |
|---|---:|---:|---|
| Carga, razão entre quintis extremos (e intervalo) | 5,70× [3,89; 8,95] | **igual, em todas as casas** | — |
| Carga entre sobreviventes · porte | 3,64× · 1,05× | **iguais** | — |
| Valor absoluto da dívida (comparador do ADR-004) | não medido | 2,68× [1,84; 4,06] | comparador prometido e nunca calculado |
| Excedente sem causa | 38.696 GRUs · R$ 627,6 mi | 34.409 GRUs · R$ 629,5 mi | somava a coluna errada, sem tolerância |
| Fração do numerador que é volume | 83,6% | 89,0% | contava atendimentos sem guia |
| Quebras de monotonicidade do IEP | 6.099 em 1.256 | 2.049 em 756 | competência ordenada como texto em quatro notações |
| Diferenças negativas zeradas no fluxo | 364 | 518 | idem, e 8.390 valores de 2014 recuperados |
| Lançamentos do DIOPS · operadoras | 30.020.825 · 1.581 | 29.865.300 · 1.580 | 155.525 linhas vazias criavam uma operadora fictícia |
| Painel de fluxo com carga válida | 6.409 | 6.300 | 109 linhas sem fluxo contavam como válidas |
| Razão em Cooperativa Médica | 1,73× | 1,73× [0,93; 3,19] | intervalo por estrato não existia |
| Pico de memória da conformação | 12,5 GB | ~3 GB | leitura por arquivo, gravação incremental |

Reconciliação, composição do desfecho, viés de seleção e a conferência por ativo total não mudaram.

## O que mudou no que o projeto afirma

1. **A premissa de que ordenar por valor "privilegia as que pagam" não se confirmou.** O valor
   absoluto também discrimina; a recomendação passou de "carga em vez de valor" para "carga junto
   do valor", com a leitura em casos e em dinheiro lado a lado.
2. **A medida é retrospectiva**, e isso passou a ser dito: a guia sai anos depois da competência.
3. **O teste de validade externa não foi feito**, e isso passou a ser dito: o painel de fluxo não
   tem cobertura para sustentá-lo.
4. **"Caso concreto, anonimizado"** virou "exemplo hipotético": era ilustração, não caso real.
5. **Um requisito saiu da matriz** (RQ15): não era verificável a partir do repositório.

## O que mudou na reprodução

- `./tarefa tudo` passou a ser a cadeia inteira, a partir do snapshot versionado, sem rede.
- Tabelas, figuras, tabelas do painel e o notebook passaram a ser versionados: é para eles que os
  documentos apontam, e é contra eles que uma reprodução se confere.
- A restauração confere o hash de todo arquivo; recoletar por cima de um snapshot congelado exige
  opção explícita; a verificação tem 27 checagens, e uma terceira situação — ressalva declarada.

## Evidência

| O que | Resultado |
|---|---|
| Cadeia completa na pasta de trabalho | código de saída 0; verificação final 26 de 27 + 1 ressalva declarada |
| Duas execuções das etapas de análise | 43 saídas byte a byte idênticas |
| Estimandos de setembro recalculados | idênticos em todas as casas |
| Conformação de setembro reexecutada em dezembro | arquivos byte a byte idênticos aos de setembro |
| Clone novo do repositório (`git clone` para outra pasta) | verificação inicial passa; 132 arquivos remontados do snapshot com hash conferido; `./tarefa tudo` do zero com código de saída 0 e 43 saídas byte a byte idênticas às publicadas |

## Pendências que continuam abertas

1. **Dashboard no Looker Studio** — dados e especificação prontos; montagem, link e capturas não.
2. **Leitor externo não técnico** (RQ9) — ainda não indicado; sem ele a verificação de legibilidade
   não existe.
3. **Reprodução em segunda máquina** — toda execução é do computador de construção.

## Não corrigido, declarado

Retomada de download sem `If-Range`; imagem-base por etiqueta e dependências transitivas sem trava;
caminho com Docker nunca executado; carga calculável na data da decisão não construída; teste de
validade externa não feito. Estão em [`../08-desafios-tecnicos.md`](../08-desafios-tecnicos.md) e
nas limitações do relatório de insights.
