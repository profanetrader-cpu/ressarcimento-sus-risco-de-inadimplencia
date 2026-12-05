# Ata do portão G3 — Integração e painéis

**Iteração:** I2 · **Data:** 02/09/2026 · **Resultado: APROVADO COM UMA RESSALVA DECLARADA**

## Critérios (plano §5)

| Critério | Situação | Evidência |
|---|---|---|
| Contratos satisfeitos nos dois painéis | ✅ | `config/esquemas/painel-maduro.yml`, `painel-fluxo.yml` — colunas obrigatórias presentes, checado em `verificacao/dados/contratos.py::v_paineis_contrato_satisfeito` |
| Cobertura de cada junção medida e acima do limiar, ou justificada | ⚠️ **parcial, justificado** | `painel-maduro`: 92,48% (limiar 85%) ✅. `painel-fluxo`: 35,95% (limiar 70%) ❌ — investigado e justificado, ver §"A ressalva" abaixo |
| Nenhuma junção com lado vazio tolerada | ✅ | `merge(..., how="left")` seguido de medição explícita de cobertura — nenhuma junção estruturalmente vazia; a lacuna do painel-fluxo é cobertura parcial medida, não junção vazia |
| Composição do desfecho publicada por faixa de carga antes de o desfecho ser usado | ✅ | `relatorios/tabelas/composicao-desfecho-por-faixa.csv`, produzida antes de `gradiente-preliminar.csv` — `gradiente_preliminar.py` **recusa rodar** se a composição não existir; checado também em `v_composicao_antes_do_gradiente` |
| Nenhum número calculado sobre a união dos painéis | ✅ | `painel-maduro` e `painel-fluxo` construídos e gravados em pastas separadas por funções separadas; nenhum código lê as duas tabelas juntas |
| Notebooks executados pelo `Makefile` | ✅ | `notebooks/04-analise-exploratoria.ipynb` — executado de verdade por `./tarefa notebooks` (nbclient + kernel registrado em `--sys-prefix` no `Containerfile`, sem interface do Jupyter), com saídas reais gravadas de volta no arquivo (tabelas renderizadas, a impressão `"C1: 6.30% \| C5: 35.92% \| C5/C1 = 5.70x"`, a figura embutida como PNG). Confirmado rodando duas vezes — uma vez para validar a imagem sem versão travada, outra depois de travar `nbclient==0.11.0`, `ipykernel==7.3.0`, `nbformat==5.11.1` em `container/requisitos.txt` |

## A ressalva: cobertura do painel-fluxo abaixo do limiar

`config/parametros.yml` declara `porte_no_painel_fluxo: 0.70`; a medição real deu **35,95%**
(39,7% mesmo excluindo 2026, ano em que o DIOPS ainda não tem 4º trimestre publicado e a cobertura
é zero por construção). Investigado antes de aceitar ou tentar corrigir:

- Das 1.690 operadoras que aparecem em algum momento na história do IEP (fonte do painel-fluxo,
  2014 em diante), só **845 (50%)** aparecem em algum momento no DIOPS.
- É praticamente a mesma fração — **844 de 1.660** — que aparece cruzando o **numerador do
  ressarcimento** contra o DIOPS, uma população totalmente diferente de entrada.
- Conclusão: o gargalo é o **DIOPS não cobrir metade da população de operadoras pequenas**
  (administradoras de benefícios, odontológicas, operadoras regionais pequenas) — população que
  ADR-004 já havia antecipado como "fora do painel, fração declarada, não estimada". Não é defeito
  da junção, do código, ou de alguma fonte estar incompleta por falha de coleta — as duas fontes
  (IEP e DIOPS) foram coletadas e conformadas integralmente na I1.

**Por que "aprovado com ressalva" e não "reprovado":** o critério do plano permite explicitamente
"acima do limiar **ou justificada**". A causa raiz foi isolada por medição (interseção de
conjuntos de operadoras), não por suposição, e é uma característica real e já antecipada da fonte
— não um defeito de execução que a I2 devesse ter evitado. `painel-fluxo` continua utilizável para
o seu propósito declarado (ADR-005: testar validade externa, atravessar a mudança de regime), com
a cobertura como limitação declarada — não descoberta pelo avaliador (RQ11).

**Nada foi forçado para inflar o número**: nenhum filtro adicional foi aplicado à população do IEP
para artificialmente subir a cobertura. O painel-fluxo entra na I3/I4 com a limitação explícita.

## Um defeito de definição corrigido antes de publicar qualquer número

A primeira versão do gradiente preliminar usava a **taxa média intra-operadora** de dívida ativa
como alvo — plausível, mas não é o desfecho principal do ADR-007, que é definido por **presença**
("houve ao menos uma cobrança do ano inscrita em dívida ativa"). A tabela de composição do
desfecho, escrita com a definição correta, reproduziu a linha de base preliminar quase exatamente;
o gradiente com a definição errada não reproduzia nada. Comparar os dois números um contra o outro
— antes de aceitar qualquer um como certo — foi o que revelou a divergência. Corrigido para
presença; ver `docs/08-desafios-tecnicos.md` §Iteração 2, item 1.

## Validação cruzada com a fase de seleção — de novo, sem ter sido calibrada para isso

| Quantidade | Medido nesta iteração | Já publicado (fase de seleção) |
|---|---:|---:|
| Cobertura de receita, painel-maduro | 92,48% | 92,48% |
| Taxa de dívida ativa, quintil de menor carga | 6,30% | 6,3% |
| Taxa de dívida ativa, quintil de maior carga | 35,92% | 35,8% |
| Gradiente C5/C1, coorte inteira | 5,70× | 5,67× |

Quatro números independentemente reconstruídos, quatro batendo ao ponto percentual ou perto disso,
sem nenhum parâmetro ajustado para produzir esse resultado — a definição do alvo foi corrigida
**antes** de saber que bateria, comparando contra a composição do desfecho, não contra a linha de
base (que só é usada como confronto formal na I3/G4). É a evidência mais forte até agora de que o
pipeline de produção reconstrói o achado, e não o reencena.

## Pendências levadas para a I3

- Os dois estimandos (coorte inteira vs. operadoras que permanecem ativas) e o confronto formal com
  a linha de base preliminar — ambos são G4, não G3.
- Incerteza por reamostragem agrupada na operadora (ADR-006).
- Avaliação dos critérios de fracasso (`config/parametros.yml`).
- Estratificação por modalidade, UF e faixa de porte.
- A pequena divergência entre 35,92% (medido) e 35,8% (linha de base preliminar) — duas casas
  decimais, não investigada a fundo aqui porque o confronto formal é tarefa da I3.
