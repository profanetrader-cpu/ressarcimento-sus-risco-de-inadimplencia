# Ata do portão G4 — Métrica e efeito

**Iteração:** I3 · **Data:** 02/09/2026 · **Resultado: APROVADO — HIPÓTESE SOBREVIVE**

> Ata do portão mais importante do projeto (ADR-004): sem ele "carga" e "não pagamento"
> seriam rótulos, não definições, e nenhum número anterior a esta ata tinha incerteza.

## Critérios (plano §5)

| Critério | Situação | Evidência |
|---|---|---|
| Os dois estimandos publicados lado a lado, cada um rotulado pela pergunta que responde, nenhum como estimativa causal | ✅ | `relatorios/tabelas/efeito-carga-vs-porte.csv` — `carga_coorte_inteira` e `carga_sobreviventes`, rótulos explícitos no código e nesta ata |
| Data de medição de toda covariável publicada, ao lado dela | ✅ | Carga, porte e modalidade são contemporâneos ao ano (não precisam de rótulo extra); a UF, que **não** é contemporânea, leva a data do instantâneo do cadastro (`estratificacao-uf.csv`) |
| Incerteza pelo método do ADR-006 | ✅ | Bootstrap agrupado na operadora, cortes recalculados por réplica, 2.000 réplicas — `src/comum/bootstrap.py`, verificado por unidade contra efeito sintético conhecido antes de rodar contra dado real |
| Nenhuma agregação monetária sem mediana e percentil 99 ao lado | ✅ | `relatorios/tabelas/agregados-monetarios-por-faixa.csv` |
| Confronto com a linha de base preliminar, divergência registrada | ✅ | `relatorios/tabelas/confronto-linha-base.csv` — quatro quantidades, todas com diferença publicada |
| Nenhum número sobre a união dos painéis | ✅ | Toda a I3 opera só sobre `painel-maduro` — `painel-fluxo` não é tocado nesta iteração |
| Verificação de código executada | ✅ | `./tarefa verificar` — 18/18, incluindo duas verificações de unidade novas do motor de bootstrap |
| Critérios de fracasso avaliados e veredito registrado | ✅ | `relatorios/tabelas/criterios-de-fracasso.csv` — 6/6 passaram, veredito **HIPÓTESE SOBREVIVE** |

## Os dois estimandos

| | Coorte inteira | Sobreviventes (ativas em 2025) |
|---|---:|---:|
| Pergunta que responde | Associação na população que existiu | Discriminação que a régua entrega numa carteira ativa hoje |
| C1 (menor carga) | 6,30% | — |
| C5 (maior carga) | 35,92% | — |
| **Razão C5/C1** | **5,70×** | **3,64×** |
| IC 95% da razão | [3,89, 8,95] | [2,13, 7,97] |
| n operadora-anos | 3.408 | 2.372 (operadoras com ≥1 GRU em 2025) |
| razão observado/ruído | 7,03 | 3,09 |
| η² | 0,073 | 0,020 |

**Nenhum dos dois é apresentado como estimativa causal.** O restrito a sobreviventes
condiciona numa variável (permanecer gerando cobrança em 2025) que é **posterior ao
desfecho de 2015–2019 e possivelmente consequência dele** — uma operadora que
"morreu" comercialmente por causa da própria inadimplência sai da amostra, e sair
correlaciona com o desfecho que se está medindo. É exatamente o mecanismo que a I4
formaliza como teste de viés de seleção; aqui ele já aparece como a queda de magnitude
entre os dois estimandos (5,70× → 3,64×, **36% de perda**) — o mesmo padrão, e quase o
mesmo número, que a fase de seleção já havia encontrado (5,67× → 3,73×, 34% de perda).

**Definição do recorte "sobreviventes", e por que importa ter usado a mesma da linha de
base:** não é status de cadastro da ANS — é presença própria em `gru.parquet` com ano de
competência 2025. É a definição da medição preliminar (`07-selecao-do-problema.md` §6),
conferida antes de implementar, porque uma definição diferente teria produzido um número não
comparável com a linha de base, e o confronto desta ata perderia o sentido. (Uma
definição alternativa — "não cancelada no cadastro da ANS" — existe na fase de seleção e
dá 4,84×, mais permissiva; não foi a escolhida para reprodução porque a linha de base
registrada em `07-selecao-do-problema.md` usa a primeira.)

## Porte, o preditor que a hipótese contesta

| | Carga (coorte inteira) | Porte (receita anual) |
|---|---:|---:|
| Razão C5/C1 | **5,70×** | **1,05×** |
| IC 95% | [3,89, 8,95] | [0,71, 1,49] |
| razão observado/ruído | **7,03** | **1,65** |
| η² | 0,073 | 0,004 |

O IC do porte **inclui 1** — sem discriminação detectável entre o quintil de maior e o de
menor porte. A razão observado/ruído da carga é **4,3× maior** que a do porte. É a medição
central do projeto: o preditor óbvio (tamanho) não discrimina; o proposto (carga), sim.
Figura lado a lado em `relatorios/figuras/efeito-carga-vs-porte.png`.

**Achado adicional, não pedido pelo portão mas relevante**: a receita mediana por faixa de
carga é R$ 47,6 mi → 75,7 mi → 65,6 mi → 47,6 mi → 18,0 mi (`agregados-monetarios-por-faixa.csv`)
— sobe de C1 para C2 e cai dali em diante, com a menor mediana em C5. A relação não é monotônica:
carga não é o inverso do porte, embora as operadoras de carga mais alta tendam a ser menores.

## Conferência de ordem de grandeza — dívida sobre ativo total

O ADR-004 prometia esta conferência para a I3, com o resultado entrando nesta ata — "uma
segunda via que ninguém roda não é segunda via". Uma revisão adversarial encontrou que a
promessa não tinha sido cumprida nem declarada como adiada; executada agora, com
`src/qualidade/conferencia_ativo_total.py`, publicada em
`relatorios/tabelas/conferencia-ativo-total.csv`:

| Quantidade | Valor |
|---|---:|
| Cobertura de ativo total no painel-maduro (DIOPS) | 100% |
| Correlação entre log(carga) e log(dívida/ativo total) | **0,858** |
| Razão C5/C1 usando ativo total como denominador | **5,81×** |
| Mediana da carga (dívida/receita) | 0,004957 |
| Mediana da carga por ativo (dívida/ativo total) | 0,007593 |

**Ordem de grandeza consistente com a métrica primária.** Um denominador diferente
(estoque de ativo, em vez de fluxo de receita anual) produz um gradiente quase idêntico
(5,81× contra 5,70×) e correlação alta (0,858) com a carga por receita — não é a mesma
medida, mas discrimina a mesma coisa. Não substitui a métrica primária (ativo é estoque,
a dívida do ano é fluxo — a razão de descarte já registrada no ADR-004 continua válida),
só confirma que a escolha da receita como denominador não estava produzindo um artefato
de escala.

## Estratificação — onde o efeito se sustenta, e onde não

**Modalidade** (contemporânea ao atendimento, sem defasagem de data):

| Modalidade | n | C1 | C5 | Razão |
|---|---:|---:|---:|---:|
| Medicina de Grupo | 1.186 | 7,56% | 43,46% | **5,75×** |
| Cooperativa Médica | 1.390 | 11,87% | 20,50% | **1,73×** |
| Autogestão | 576 | 0,00% | 10,43% | — (C1 zero) |
| Filantropia | 211 | — | — | massa insuficiente (< 500) |
| Seguradora Especializada | 45 | — | — | massa insuficiente |

**A régua discrimina bem em Medicina de Grupo (34,8% do painel) e mal em
Cooperativa Médica (40,8%, a maior fatia) — ficando abaixo do próprio critério de fracasso (2×) dentro deste
estrato**, sem que isso derrube a hipótese geral (o critério de fracasso do plano é sobre
inversão de sinal, não sobre magnitude por estrato) — mas é o **limite de escopo** que o
dashboard final (RE5) precisa exibir. Autogestão tem C1 = 0,00% (nenhuma operadora do
quintil mais baixo teve dívida ativa), sinal correto mas razão indefinida.

**Porte** (terços por receita anual): gradiente **sustentado nos três terços** (5,52×,
6,44×, 5,67×) — a defesa 2 do ADR-004 contra "carga é só tamanho disfarçado" passa: o
efeito não desaparece dentro de nenhuma faixa de porte.

**UF** (medida em 2026-09-02 — instantâneo do cadastro atual, **não contemporânea** aos
anos do painel, rótulo obrigatório por G4): 5 de 27 UFs com massa suficiente para o corte
de 2 grupos (SP, MG, RJ, RS, PR); todas as 5 com sinal correto (razão entre 1,32× e
3,23×). As demais 22 UFs, incluindo a inversão que apareceu numa primeira passada
(Paraíba, n=55), **não têm massa para sustentar conclusão nenhuma** — corretamente
excluídas, não escondidas (ver §"Um bug pego antes de publicar" abaixo).

## Critérios de fracasso — avaliados, veredito registrado

| Critério | Medido | Limiar | Passou |
|---|---:|---:|---|
| Gradiente ≥ 2,0 — coorte inteira | 5,70 | 2,0 | ✅ |
| Limite inferior do IC ≥ 1,5 — coorte inteira | 3,89 | 1,5 | ✅ |
| Gradiente ≥ 2,0 — sobreviventes | 3,64 | 2,0 | ✅ |
| Limite inferior do IC ≥ 1,5 — sobreviventes | 2,13 | 1,5 | ✅ |
| Razão observado/ruído da carga > a do porte | 7,03 > 1,65 | — | ✅ |
| Nenhuma inversão de sinal em estrato com massa suficiente | 0 inversões | 0 | ✅ |

**VEREDITO: HIPÓTESE SOBREVIVE — 6/6 critérios passaram.** Registrado porque a hipótese
se confirmou, não apesar disso (RQ14 exige o registro nos dois sentidos).

## Um bug pego antes de publicar — e por que ele quase mudou o veredito

A primeira execução da estratificação usou um piso de massa mínima **diluído por faixa**
(`massa_minima // faixas` em vez de `massa_minima`) tanto para modalidade/porte (5 faixas)
quanto para UF (2 grupos). Com o piso diluído, a Paraíba (n=55, muito abaixo do piso real
de 100 por célula) passou como "massa suficiente" e mostrou sinal invertido — e **o
veredito automático saiu "HIPÓTESE CAI"**, movido por uma célula que nunca deveria ter
sido testada. Investigado antes de aceitar: o piso foi corrigido para o valor direto de
`config/parametros.yml` (100 por célula, não dividido), a Paraíba corretamente saiu do
cálculo por massa insuficiente, e o veredito real — sem essa distorção — é **HIPÓTESE
SOBREVIVE**, 6/6. Registrado aqui porque é exatamente o tipo de defeito que a
fase de seleção já havia caracterizado como o mais caro: "a verificação roda, retorna
sucesso, e não prova o que se acredita estar provando" — aqui a verificação rodou e quase
provou o contrário do que os dados sustentam.

## Fórmula da razão observado/ruído — recuperada, não reinventada

A primeira versão do motor estatístico usava uma fórmula derivada por raciocínio
(χ²/graus de liberdade) a partir só do texto do ADR-006. Antes de rodar contra dado real,
a conferência com a medição preliminar da fase de seleção recuperou a fórmula **exata** que produziu os números já publicados (12,45 para
suspensão judicial, 1,25 para porte): desvio-padrão populacional das taxas por célula,
sobre a raiz da média do ruído binomial esperado por célula — **desvio-padrão sobre
desvio-padrão, não variância sobre variância, e sem ponderar por tamanho de célula**.
Divergia da derivação por raciocínio em três pontos (escala, ponderação do numerador,
ponderação do denominador). Corrigida antes de qualquer número entrar nesta ata.

## Validação cruzada com a fase de seleção

| Quantidade | Medido | Linha de base | Diferença |
|---|---:|---:|---:|
| C1 (%), coorte inteira | 6,30 | 6,3 | 0,00% |
| C5 (%), coorte inteira | 35,92 | 35,8 | +0,34% |
| Razão C5/C1, coorte inteira | 5,70 | 5,67 | +0,53% |
| Razão C5/C1, sobreviventes | 3,64 | 3,73 | −2,41% |

Quatro números, quatro divergências abaixo de 2,5% — a maior (sobreviventes) explicável
por diferença de instantâneo bruto: a fase de seleção mediu contra um congelamento
anterior; esta iteração, contra o instantâneo próprio da I1, mais recente. **Nenhuma
divergência foi ajustada para caber** — publicada como saiu.

## Pendências levadas para a I4

- Ataque formal ao numerador (decompor volume de atendimento vs. evento caro).
- Teste formal de variável omitida.
- Efeito de seleção publicado como faixa (o que os dois estimandos aqui já sugerem, mas
  a I4 formaliza).
- A transposição para carteira privada, defendida com caso concreto.
- Redação do relatório de insights e da dissertação.

---

*Nota de 04/12/2026.* Esta ata registra o que foi medido em 02/09/2026. A revisão de 04/12/2026
([`R7`](R7-revisao-de-dezembro.md)) refez parte dos números com definições corrigidas; onde os dois diferem, vale o da revisão — em particular o comparador de valor absoluto, que o ADR-004 prometia e esta ata não mediu, e o intervalo por estrato.
