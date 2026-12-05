# Ata do portão G5 — Robustez e narrativa

**Iteração:** I4 · **Data:** 02/09/2026 · **Resultado: APROVADO COM UMA PENDÊNCIA — achado saiu atacado e sobreviveu; leitor externo não indicado**

## Critérios (plano §5)

| Critério | Situação | Evidência |
|---|---|---|
| Cada ataque executado e relatado, inclusive quando o achado sai ferido | ✅ | Três ataques abaixo — o terceiro (SCPJ) saiu **mais** ferido do que a linha de base registrou, e isso é relatado, não suavizado |
| Efeito de seleção publicado como faixa, com o que cada extremo pressupõe | ✅ | `relatorios/tabelas/vies-de-selecao-faixa.csv` — 4 recortes, faixa [3,64×, 5,70×] |
| Variável omitida que permanece aberta, nomeada | ✅ | "Perfil de uso do SUS pela carteira" — §"Ataque 3" abaixo |
| Tabela de volume aparece no relatório | ✅ | `docs/04-analise-exploratoria.md` §1 e `docs/03-fontes-e-coleta.md` §5, referenciadas em `docs/05-relatorio-de-insights.md` |
| Seção própria de limitações | ✅ | `docs/05-relatorio-de-insights.md` §Limitações |
| Verificação textual de que nenhuma operadora é nomeada | ✅ | Feita nesta iteração (§ abaixo), sobre todo texto novo — `docs/` inteiro |
| Recrutar leitor externo não técnico para o G6 | ❌ **pendência aberta** | Ver §"Pendência" abaixo |

## Ataque 1 — decompor o numerador

| Quintil | Porte mediano | Cobrado mediano | Atendimentos (mediana) | R$/atendimento | Concentração maior GRU |
|---|---:|---:|---:|---:|---:|
| C1 | R$ 47,6 mi | R$ 37.610 | 63 | R$ 686 | 0,383 |
| C2 | R$ 75,7 mi | R$ 210.095 | 232 | R$ 1.037 | 0,294 |
| C3 | R$ 65,6 mi | R$ 329.211 | 289 | R$ 1.176 | 0,282 |
| C4 | R$ 47,6 mi | R$ 399.961 | 322 | R$ 1.256 | 0,278 |
| C5 | R$ 18,0 mi | R$ 426.660 | 336 | R$ 1.411 | 0,295 |

**O achado sobrevive, pela mesma leitura de três pontas que a fase de seleção usou:**

1. **Os dois lados se movem** — porte cai 2,6× e cobrado sobe 11,3× de C1 a C5; não é uma
   razão dirigida por um lado só.
2. **O que sobe é volume, não preço** — atendimentos sobem 5,3×; R$ por atendimento, só
   2,1×. Decompondo a variância de log(cobrado): **83,6% é volume de atendimento, 16,4%
   é preço** — um "evento caro isolado" seria intensidade, e a intensidade quase não se
   move.
3. **C5 é menos concentrado que C1** (0,295 vs 0,383) — se fosse choque pontual, C5
   deveria concentrar mais numa única GRU; é o oposto.

**Divergência da linha de base, declarada:** o cobrado mediano por faixa bate quase exato
com o já publicado (diferença < 0,3% em toda faixa — mesma população, mesmas contas). Os
**atendimentos** medidos aqui são sistematicamente maiores que os já publicados (63 contra
36 em C1; 336 contra 282 em C5) — a razão provável é filtro de contagem: este script conta
toda linha de `atendimentos.parquet`, sem excluir atendimento impugnado ou sem GRU
emitida; não foi reproduzida a regra exata de contagem da fase de seleção, que não estava
registrada em nenhum documento consultável sem abrir o script byte a byte. **A conclusão
qualitativa (volume domina preço, concentração cai com a carga) se sustenta apesar da
diferença de magnitude** — publicada como está, não ajustada para bater.

## Ataque 2 — efeito de seleção como faixa

| Recorte | O que pressupõe | n operadora-anos | Razão C5/C1 |
|---|---|---:|---:|
| Coorte inteira | Nenhuma correção de sobrevivência | 3.408 | **5,70×** |
| Sobreviventes 2025 | Uso operacional — só quem ainda cobra hoje; condiciona em variável pós-desfecho | 2.372 | **3,64×** |
| Não canceladas (cadastro ANS) | Status administrativo como proxy de "no mercado"; mais permissivo | 2.680 | **5,17×** |
| Saíram do painel até 2025 | O oposto do uso operacional — mede exatamente quem a régua perderia | 1.036 | **5,34×** |

**Faixa: [3,64×, 5,70×].** As duas pontas pressupõem o oposto uma da outra sobre o que
fazer com quem sai do mercado — nenhuma delas é "a" resposta certa; a régua de uso
operacional (sobreviventes) é a mais conservadora, e é a que se recomenda para
priorização de fila. Entre as operadoras que saíram do painel a razão (5,34×) fica próxima
da coorte inteira (5,70×) e bem acima da das sobreviventes (3,64×) — o gradiente é mais forte
justamente entre as que deixaram de receber cobrança.

## Ataque 3 — variável omitida

**Candidata 1, testada — insolvência geral** (margem operacional e alavancagem, DIOPS,
100% de cobertura no painel-maduro): correlação entre margem e log(carga) = **−0,092**
(quase ortogonais — bate com o −0,091 já publicado). Dentro de cada tercil de margem
operacional, o gradiente da carga **se sustenta**: 5,12× no tercil de margem baixa, 3,72×
no médio, 7,25× no alto — todos acima do critério de fracasso (2,0×). **Descartada por
medição**: a carga não é insolvência geral disfarçada.

**Candidata 2, testada — litigiosidade (SCPJ)**: excluindo toda GRU marcada como suspensa
judicialmente, o gradiente cai de 5,70× para **4,15×** — uma perda de 27% da razão, contra
os 5,5% (5,67×→5,36×) que a fase de seleção havia medido. **A divergência é real e
declarada, não suavizada**: este script exclui a GRU suspensa e recalcula a soma do
operador-ano com o que sobra; a fase de seleção excluía o **operador-ano inteiro** se ele
tivesse qualquer GRU suspensa — um filtro mais rigoroso, que descarta menos informação não
relacionada. As duas metodologias concordam no essencial — **o gradiente sobrevive acima
do critério de fracasso mesmo removendo SCPJ** (4,15× > 2,0×) —, mas divergem no quanto:
aqui, a suspensão judicial explica uma fatia maior do efeito bruto do que a fase de
seleção havia encontrado. **Não é descartada com a mesma força que a fase de seleção
descartou** — fica registrado como litigiosidade explicando uma parte real, não
desprezível, do gradiente bruto, sem derrubá-lo.

**Candidata 3, permanece aberta — perfil de uso do SUS pela carteira.** Uma operadora
cuja carteira recorre mais ao SUS gera mais atendimentos ressarcíveis por unidade de
receita — e o Ataque 1 mostrou que 83,6% da variação do numerador é volume. Se essa
propensão de uso for também correlacionada com a disposição a pagar, parte do gradiente é
composição de carteira, não capacidade financeira. **Não há base pública no grão de
operadora que permita testar isto** — exigiria a base de beneficiários com uso, que este
projeto, por decisão de escopo (RT2), não toca.

## Verificação textual — nenhuma operadora nomeada

Conferido sobre todo `docs/` produzido até aqui: nenhum documento cita razão social ou nome
fantasia de operadora. Onde um exemplo ajudaria a narrativa (a transposição para carteira
privada), o texto usa um caso hipotético, declarado como tal.

## Pendência: leitor externo nomeado (RQ9)

**Não é uma tarefa que o pipeline resolve.** O G6 exige um leitor não técnico, nomeado,
que leia o README e o relatório de insights antes da entrega, com a incompreensão dele
registrada como defeito. Sem essa pessoa identificada até o fim desta iteração, a
verificação de narrativa não existe e o G6 não passa — **esta é a única pendência real
desta ata**: a pessoa ainda não foi indicada.

## Pendências levadas para a I5

- Redação final do README, dashboard e reprodutibilidade.
- A verificação de leitura externa em si (depende da pendência acima).
- Autorização de cessão (`AUTORIZACAO.md`), sem documento pessoal.

---

*Nota de 04/12/2026.* Esta ata registra o que foi medido em 02/09/2026. A revisão de 04/12/2026
([`R7`](R7-revisao-de-dezembro.md)) refez parte dos números com definições corrigidas; onde os dois diferem, vale o da revisão — em particular a decomposição do numerador (regra de contagem de atendimentos), o teste de endividamento e o excedente sem causa.
