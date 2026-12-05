# Relatório de insights

## O achado, em uma frase

**A carga da dívida sobre a receita da operadora ordena o risco de inadimplência no ressarcimento
ao SUS melhor que o valor da dívida, e o porte não ordena nada: entre o quinto de maior e o de
menor carga a inscrição em dívida ativa muda 5,70 vezes (IC 95% 3,89–8,95); pelo valor absoluto,
2,68 vezes (1,84–4,06); pelo porte, 1,05 vez (0,71–1,49).**

Painel: 3.408 operadora-anos de 770 operadoras, competências de 2015 a 2019, com desfecho já
maturado. Desfecho: ao menos uma cobrança do ano inscrita em dívida ativa
([ADR-007](decisoes/ADR-007-definicao-do-desfecho.md)). Carga: valor cobrado no ano ÷ receita do
mesmo ano ([ADR-004](decisoes/ADR-004-metrica-de-carga.md)).

## Números que sustentam a recomendação

| Quantidade | Carga | Valor absoluto | Porte | Tabela |
|---|---:|---:|---:|---|
| Razão da taxa de dívida ativa, 5º ÷ 1º quintil | **5,70×** | 2,68× | 1,05× | `efeito-carga-vs-porte.csv` |
| IC 95% (bootstrap agrupado na operadora, 2.000 réplicas) | 3,89–8,95 | 1,84–4,06 | 0,71–1,49 | idem |
| AUC | 0,70 | 0,63 | 0,49 | `ordenacoes-resumo.csv` |
| KS | 0,31 | 0,20 | 0,07 | idem |
| Casos de dívida ativa no quintil de topo | 40,1% | 31,1% | 21,9% | idem |
| Valor cobrado no quintil de topo | 24,9% | 81,8% | 76,2% | idem |
| Valor em aberto no quintil de topo | 50,4% | 90,6% | 82,1% | idem |
| Valor em aberto ÷ cobrado, 1º → 5º quintil | 2,5% → 59,1% | 10,1% → 32,3% | 23,2% → 31,5%, sem ordem | `ordenacoes-da-fila.csv` |

"Em aberto" é o valor sem pagamento registrado **nem** parcelamento deferido ou quitado — a mesma
leitura do índice de efetivo pagamento da ANS. No painel, de R$ 3.695,9 milhões cobrados,
R$ 1.079,2 milhões (29,2%) ficaram em aberto. Na leitura mais dura, que conta todo parcelamento
como não pago, a carga vai de 6,9% a 82,2% do cobrado sem pagamento.

Outros números de sustentação: reconciliação do cobrado contra o total oficial da ANS em −0,02%
(`reconciliacao.csv`); seis de seis critérios de fracasso do plano satisfeitos, com 11 estratos
testados para inversão de sinal (`criterios-de-fracasso.csv`).

## Volume processado

| Fonte | Linhas | Arquivos | Período |
|---|---:|---:|---|
| Ressarcimento ao SUS — atendimentos | 10.507.502 | 1 ZIP (25 CSV anuais) | 2001–2025 |
| Ressarcimento ao SUS — GRUs deduplicadas | 148.468 | — | 2001–2025 |
| DIOPS — lançamentos contábeis | 29.865.300 | 43 (de 44 esperados — 1 lacuna na fonte) | 2015–2025 |
| IEP — índice de pagamento | 227.406 | 85 | 2014-07 a 2026-07 |
| Cadastro de operadoras | 4.182 | 2 | posição de 2026-09 |

Detalhe e reconciliação em [`03-fontes-e-coleta.md`](03-fontes-e-coleta.md).

## O que sobreviveu ao ataque

O achado foi atacado antes de entrar neste relatório, e é relatado também onde saiu ferido.

- **A decisão: carga contra valor absoluto.** O plano partia da premissa de que ordenar a fila por
  valor "privilegia as operadoras que pagam". Medida pelo mesmo método, a premissa **não se
  confirmou como escrita**: o valor absoluto também discrimina (2,68×), só que menos que a carga.
  E as duas ordenações alcançam coisas diferentes. A de valor chega ao dinheiro: o quintil de
  maiores cobranças tem 81,8% do valor cobrado e 90,6% do valor em aberto. A de carga chega ao
  risco: 40,1% dos casos de dívida ativa estão no quintil de topo, e é nele que mais da metade do
  que se cobra fica em aberto. Uma não é a outra disfarçada — a carga discrimina **dentro** de
  cada terço de valor (6,97×, 7,96× e 2,33×), e o valor ainda discrimina dentro de cada terço de
  carga, mais fraco (2,52×, 2,28× e 1,48×) (`ordenacoes-cruzadas.csv`). É esse resultado que muda
  a recomendação: carga **junto** do valor, não no lugar dele.
- **Decomposição do numerador.** Carga alta é volume de atendimento, não um evento caro isolado:
  89,0% da variação do valor cobrado é número de atendimentos e 11,0% é preço por atendimento. Do
  quintil de menor ao de maior carga, a mediana de atendimentos nas guias vai de 36 para 281,5
  (7,8×) e o valor por atendimento, de R$ 993 para R$ 1.661 (1,7×). O quintil de maior carga é
  **menos** concentrado numa única guia (0,295) que o de menor (0,383)
  (`ataque-numerador-decomposicao.csv`). Sobrevive.
- **Viés de seleção.** Publicado como faixa: de 3,64× (só operadoras que ainda recebem cobrança em
  2025) a 5,70× (coorte inteira); pelos outros dois recortes, 5,17× (não canceladas no cadastro) e
  5,34× (as que deixaram de receber cobrança). O gradiente é mais forte entre as que saíram — um
  terço da magnitude bruta vem delas. **Para uma fila de operadoras ativas, a referência é 3,64×**
  (IC 2,13–7,97), a mais conservadora, e ainda acima do limiar de 2×. Ressalva: "ainda recebe
  cobrança em 2025" é ter guia com competência de 2025, e o snapshot só tem guias de janeiro a
  março desse ano — parte das "que saíram" pode só não ter tido guia emitida ainda.
- **Insolvência geral.** Duas medidas do DIOPS. Margem operacional: correlação com a carga quase
  nula (−0,09), e a carga se sustenta em cada terço de margem (5,12×, 3,72× e 7,25×). Endividamento
  (passivo exigível ÷ ativo): correlação baixa (0,15); ele sozinho discrimina (3,72× entre seus
  quintis extremos), mas a carga se sustenta dentro de cada terço dele (9,24×, 2,72× e 4,56×). A
  carga não é insolvência geral com outro nome (`variavel-omitida-insolvencia.csv`).
- **Litigiosidade.** Excluindo toda cobrança suspensa por decisão judicial, a razão cai de 5,70×
  para 4,15× — 27% do efeito bruto. Não derruba o achado; reduz o que se pode atribuir só à carga.
- **Estabilidade no tempo e por porte.** Ano a ano, de 3,83× (2015) a 9,17× (2018)
  (`gradiente-por-ano.csv`). Por terço de porte, 5,52×, 6,44× e 5,67×, todos com intervalo acima
  de 2,6 (`estratificacao-porte.csv`).
- **Variável que permanece aberta.** O perfil de uso do SUS pela carteira de cada operadora. Se a
  propensão da carteira a usar a rede pública também se relacionar com a disposição a pagar, parte
  do gradiente é composição de carteira. Nenhuma base pública no grão de operadora permite testar.

## Limitações

- **Associação, não causalidade.** Receita cai quando a operadora está em dificuldade; carga alta
  pode ser sintoma do mesmo colapso que leva ao não pagamento.
- **A medida é retrospectiva.** A guia é emitida anos depois do atendimento: das guias da janela,
  5,8% saíram em até um ano, 38,7% em até dois e 85,0% em até quatro
  (`defasagem-de-emissao.csv`). A carga de um ano, como medida aqui, usa todas as guias daquela
  competência — só fica completa anos depois. A versão calculável na data da decisão, só com as
  guias já emitidas, **não foi medida**; é o primeiro passo antes de qualquer uso operacional.
- **Não vale igual em toda modalidade.** Em Cooperativa Médica — 40,8% do painel — a razão é 1,73×
  com intervalo 0,93–3,19: abaixo do limiar de 2× e sem se distinguir de 1. Com os cortes da coorte
  inteira (a faixa em que a operadora cairia numa fila única) a razão é 2,15×, sobre células
  desiguais (252 e 113 operadora-anos). Em Medicina de Grupo, 5,75× (3,49–14,0). Em Autogestão, o
  quintil de menor carga não teve nenhum caso, e a razão é indefinida.
- **O desfecho é por presença.** "Ao menos uma guia do ano inscrita" trata igual quem teve uma guia
  inscrita e quem teve todas. A leitura em valor, acima, é o contrapeso.
- **O teste de validade externa não foi feito.** O painel de fluxo, construído para verificar se o
  achado vale no período recente, tem cobertura de receita de 35,95% (limiar de 70%): cerca de
  metade das operadoras do índice de pagamento não tem demonstração contábil de 4º trimestre
  (`cobertura-dos-paineis.csv`). Com essa cobertura ele não sustenta o teste, e nenhum número
  deste relatório vem dele. A pergunta "vale depois de 2019?" fica aberta.
- **R$ 629,5 milhões sem causa identificada.** Em 34.409 das 148.468 guias (23,2%), o valor da
  guia excede a soma dos valores cobrados dos atendimentos que a compõem — R$ 629.480.805,08, 4,85%
  de tudo o que foi cobrado desde 2001. A diferença é de sentido único (só 5 guias no sentido
  oposto), o que a distingue de arredondamento. A medição preliminar da fase de seleção já a tinha
  encontrado, com o mesmo valor; a causa continua desconhecida (`excedente-sem-causa.csv`). Os
  agregados deste projeto usam o valor da guia, que é o que reconcilia com o total oficial.
- **A razão observado/ruído compara, não testa.** Ela é usada para pôr carga e porte na mesma
  escala (7,03 contra 1,65). Seu denominador supõe observações independentes, o que o painel não
  tem; não deve ser lida contra o valor 1 ([ADR-006](decisoes/ADR-006-metodo-estatistico.md)).
- **Nenhuma operadora é nomeada**, por decisão de projeto — os resultados são sempre agregados.

## Transposição para carteira privada

A leitura não é específica de saúde pública. Vale para qualquer credor com devedores recorrentes
e alguma medida da receita de cada um: **a exposição do devedor à minha cobrança, dividida pela
receita dele, ordena o risco melhor que o valor absoluto do que ele deve.**

**Exemplo hipotético, para fixar a ideia.** Um distribuidor com 500 clientes pessoa jurídica, cada
um com um valor em aberto e um faturamento conhecido. Dois clientes devem os mesmos R$ 200 mil.
Para um, isso é 2% do faturamento do ano; para o outro, 40%. Uma fila ordenada só por valor trata
os dois como iguais. O que este projeto mediu, em outra carteira, é que eles não são: dentro da
mesma faixa de valor, o risco muda várias vezes conforme a carga. O exemplo é ilustrativo — os
números dele não vêm de dado nenhum; o que vem de dado é a relação, medida nas operadoras de saúde.

## Recomendação

**Usar a carga relativa (valor cobrado ÷ receita anual) como critério de risco na priorização da
cobrança do ressarcimento, combinada com o valor — não no lugar dele.**

- **O valor decide onde olhar primeiro.** O quinto de maiores cobranças reúne 81,8% do valor
  cobrado (R$ 3.024,5 milhões no painel) e 90,6% do que ficou em aberto. Nenhum critério de risco
  muda isso.
- **A carga decide em quem agir, e quando.** Dentro do terço de maiores cobranças, a inscrição em
  dívida ativa vai de 18,1% (menor carga) a 42,1% (maior carga). É ali que a carga separa, entre
  dívidas de tamanho parecido, a que tende a ser paga da que tende a não ser.
- **A carga também aponta um risco que o valor não vê.** O quinto de maior carga tem só 24,9% do
  valor cobrado (R$ 920,1 milhões), mas 40,1% dos casos de dívida ativa e 50,4% do valor em aberto
  (R$ 543,5 milhões).
- **O porte não serve de critério.** A fração do valor que fica em aberto não tem ordem nenhuma
  entre as faixas de receita.

**Dono da decisão:** a área da ANS a quem cabe priorizar a cobrança do ressarcimento. A mudança é
de critério de ordenação, não de processo.

**Condições de uso, na ordem:** (1) recalcular a carga só com as guias emitidas até a data da
decisão e medir de novo — a versão deste relatório é retrospectiva; (2) usar 3,64×, e não 5,70×,
como referência para operadoras ativas; (3) não aplicar em Cooperativa Médica sem critério
complementar.

## Conclusões

1. Entre o que se observa de uma operadora, a carga da dívida sobre a receita é o que melhor
   antecipa a inscrição em dívida ativa; o porte não antecipa.
2. O valor da dívida também antecipa, mais fraco, e continua sendo o que diz onde está o dinheiro.
   Os dois critérios se complementam.
3. O achado resistiu a cinco ataques, perdeu um terço da magnitude quando restrito a operadoras
   que permanecem, e não vale em uma das modalidades — as três coisas estão medidas e publicadas.
4. Falta, antes de qualquer uso, a versão prospectiva da medida e o teste no período recente.
