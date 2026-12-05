# Análise exploratória

RE3. Limpeza e pré-processamento estão em [`03-fontes-e-coleta.md`](03-fontes-e-coleta.md) §3–4 e
§7. Este documento é a análise descritiva: como a série se comporta no tempo, como as variáveis se
distribuem, o que anda junto com o quê, como os painéis foram montados e o primeiro gradiente,
ainda sem incerteza. Tudo aqui é descrição — a métrica com intervalo e os ataques estão em
[`05-relatorio-de-insights.md`](05-relatorio-de-insights.md).

A narrativa executável está em
[`notebooks/04-analise-exploratoria.ipynb`](../notebooks/04-analise-exploratoria.ipynb), versionado
com as saídas; os cálculos, em `src/analise/descritiva.py`, `src/transformacao/` e
`src/qualidade/`. Rodam com `./tarefa i2`.

---

## 1. Tendência: a série anual e a maturação do desfecho

![Valor cobrado e estado das GRUs por ano de competência](../relatorios/figuras/serie-anual-ressarcimento.png)

`relatorios/tabelas/serie-anual-ressarcimento.csv`, toda a base de GRUs (2001–2025).

- **O valor cobrado cresce uma ordem de grandeza.** De R$ 71 milhões na competência de 2001 para
  a faixa de R$ 700 milhões a R$ 1 bilhão por ano a partir de 2012.
- **A inscrição em dívida ativa cai nas competências recentes — e isso é calendário.** Chegou a
  19,7% das guias na competência de 2007, fica entre 5,6% e 6,8% de 2015 a 2019, e desce para 2,8%
  em 2022, 0,9% em 2023, 0,3% em 2024 e zero em 2025. No mesmo trecho final, as guias ainda sem
  desfecho sobem de 3% para 10%. As operadoras não passaram a pagar: ainda não houve tempo de
  inscrever.
- **Por isso a janela é 2015–2019.** É o trecho mais recente em que o desfecho já estabilizou e
  para o qual existe demonstração contábil (o DIOPS começa em 2015).

**Quanto tempo a guia leva para sair** (`defasagem-de-emissao.csv`, guias de 2015–2019): 5,8% são
emitidas em até um ano depois da competência, 38,7% em até dois, 66,1% em até três e 85,0% em até
quatro. A carga de um ano só fica completa anos depois — limitação que o relatório de insights
carrega.

## 2. Distribuição: as variáveis atravessam ordens de grandeza

![Distribuição de carga, valor cobrado e receita, em escala logarítmica](../relatorios/figuras/distribuicoes-painel.png)

`relatorios/tabelas/distribuicoes-painel.csv`, painel maduro com carga (3.408 operadora-anos).

| Variável | p5 | mediana | p95 | máximo | média ÷ mediana |
|---|---:|---:|---:|---:|---:|
| Carga (cobrado ÷ receita) | 0,00044 | 0,0050 | 0,030 | 28,3 | 3,5 |
| Valor cobrado no ano | R$ 5,9 mil | R$ 245,5 mil | R$ 3,3 mi | R$ 73,2 mi | 4,4 |
| Receita anual | R$ 2,7 mi | R$ 47,6 mi | R$ 777 mi | R$ 24,2 bi | 5,4 |
| GRUs no ano | 3 | 9 | 24 | 44 | 1,2 |

- **Caudas longas em tudo que é dinheiro.** O percentil 95 é 68 vezes o percentil 5 na carga, 562
  vezes no valor cobrado e 288 vezes na receita. Média não descreve nada aqui; corte absoluto,
  também não.
- **Daí as escolhas de método**: quintis em vez de cortes absolutos, mediana e percentil 99 ao lado
  de toda soma, escala logarítmica nas figuras, correlação de posto.
- **A carga típica é pequena.** Na mediana, o ressarcimento cobrado no ano é 0,5% da receita da
  operadora; no quintil de maior carga, passa de 1,2% (`cortes-das-faixas.csv`). Há um punhado de
  valores extremos — o máximo é 28 vezes a receita —, que os quintis absorvem sem distorcer.

## 3. Correlação: o que anda junto com o quê

![Correlação de posto entre as variáveis do painel](../relatorios/figuras/correlacoes-painel.png)

`relatorios/tabelas/correlacoes-painel.csv` — Spearman, pelas caudas vistas acima.

| Par | Correlação de posto |
|---|---:|
| Valor cobrado × receita | +0,75 |
| Carga × valor cobrado | +0,39 |
| Carga × receita | −0,25 |
| Dívida ativa × carga | +0,26 |
| Dívida ativa × valor cobrado | +0,17 |
| Dívida ativa × receita | −0,02 |

- **Quem é maior deve mais em valor absoluto** (+0,75): ordenar por valor é, em boa parte, ordenar
  por tamanho.
- **A carga não é nenhum dos dois**: acompanha pouco o valor e anda contra a receita.
- **A dívida ativa acompanha a carga, um pouco o valor, e não acompanha a receita.** É a primeira
  pista, ainda sem incerteza, do que a métrica vai medir.

## 4. Integração operadora-ano

Três agregações (`src/transformacao/integrar.py`), cada uma em `dados/processados/2-integrado/`:

| Agregação | Operadora-anos | De onde vem |
|---|---:|---|
| Numerador (ressarcimento) | 20.935 | GRU deduplicada, por operadora × ano de competência |
| Receita (DIOPS) | 12.036 | 4º trimestre, cadeia de fallback do ADR-004 |
| Fluxo (IEP) | 20.885 | Última competência do ano, diferenciada contra o ano anterior |

**Qual conta deu a receita**, registrada observação a observação (ADR-004):

| Conta usada | Operadora-anos |
|---|---:|
| Contraprestações líquidas (311) | 10.104 |
| Receitas com operações de assistência à saúde (31) | 1.203 |
| Receitas (3) | 705 |
| Nenhuma das três com valor positivo | 24 |

**518 diferenças negativas do IEP foram zeradas** ao construir o fluxo anual — a política do
ADR-005: queda no acumulado vira "sem acréscimo neste ano", nunca fluxo negativo, e a contagem é
publicada.

## 5. Os dois painéis e a cobertura de receita

`relatorios/tabelas/cobertura-dos-paineis.csv`.

| | `painel-maduro` (2015–2019) | `painel-fluxo` (2016–2026) |
|---|---:|---:|
| Operadora-anos | 3.685 | 17.828 |
| Cobertura de receita | **92,48%** (limiar 85%) ✅ | **35,95%** (limiar 70%) ❌ |
| Operadora-anos com carga válida | 3.408 | 6.300 |
| Operadoras no painel | 845 | 1.687 |
| Operadoras com receita em algum ano | 770 | 803 |

No painel maduro com carga, 3.399 observações usam a conta de contraprestações líquidas e 9 a de
receitas totais — o fallback quase não age.

**O painel de fluxo fica abaixo do limiar, e a causa é a fonte.** Das 1.687 operadoras que
aparecem no índice de pagamento a partir de 2016, só 803 (48%) têm demonstração contábil de 4º
trimestre em algum ano: administradoras de benefícios, odontológicas e operadoras pequenas entram
no índice sem entregar o DIOPS. Tirando os anos em que o DIOPS ainda não foi publicado, a cobertura
sobe só para 39,7%. Nada foi filtrado para melhorar o número. Consequência: o teste que esse painel
deveria sustentar — se o achado vale no período recente — **não foi feito**, e nenhum resultado do
projeto vem dele.

## 6. Composição do desfecho por faixa de carga

Publicada antes de qualquer gradiente (`composicao-desfecho-por-faixa.csv`), com os estados que o
ADR-007 manda nomear. Cada percentual é a fração das operadora-anos da faixa com **ao menos uma**
guia naquele estado; os estados não se excluem.

| Faixa | N | Dívida ativa | Tudo pago | Suspensão judicial | Parcelamento (deferido ou quitado / qualquer pedido) | Pendente |
|---|---:|---:|---:|---:|---:|---:|
| C1 (menor carga) | 682 | 6,30% | 79,33% | 2,64% | 10,70% / 11,58% | 6,30% |
| C2 | 681 | 12,04% | 61,23% | 6,90% | 22,17% / 24,08% | 14,54% |
| C3 | 682 | 13,20% | 55,43% | 7,77% | 27,71% / 30,06% | 12,17% |
| C4 | 681 | 22,17% | 39,94% | 10,57% | 34,95% / 38,18% | 16,74% |
| C5 (maior carga) | 682 | 35,92% | 24,93% | 8,94% | 44,28% / 53,67% | 27,27% |

A suspensão judicial **não** cresce de forma monotônica com a carga (pico em C4); dívida ativa,
parcelamento e a queda do pagamento integral, sim. E o parcelamento é frequente justamente onde a
carga é alta — por isso a leitura em valor separa o que foi parcelado do que ficou em aberto.

## 7. Gradiente preliminar — sem incerteza

O desfecho principal é por presença — ao menos uma cobrança do ano inscrita em dívida ativa
(ADR-007).

| Faixa | N | Com dívida ativa | Carga mediana |
|---|---:|---:|---:|
| C1 | 682 | **6,30%** | 0,000922 |
| C2 | 681 | 12,04% | 0,002792 |
| C3 | 682 | 13,20% | 0,004957 |
| C4 | 681 | 22,17% | 0,008330 |
| C5 | 682 | **35,92%** | 0,019594 |

**C5 ÷ C1 = 5,70×.** A medição preliminar da fase de seleção, com as mesmas definições sobre uma
coleta anterior da mesma fonte, tinha dado 6,3%, 35,8% e 5,67×
([`07-selecao-do-problema.md`](07-selecao-do-problema.md) §6). É uma replicação, não uma
confirmação independente.

**O padrão se repete ano a ano** (`gradiente-por-ano.csv`, quintis recalculados dentro de cada
ano): 3,83× em 2015, 4,25× em 2016, 6,25× em 2017, 9,17× em 2018 e 6,25× em 2019.
