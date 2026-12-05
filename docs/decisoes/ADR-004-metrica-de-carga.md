# ADR-004 — Definição da métrica de carga

**Status:** aceito; validado na I3 (G4) · **Data:** 01/09/2026 · notas de 04/12/2026 ao final

> Este é o documento mais importante do projeto. Sem ele, "carga" é um rótulo e não uma
> definição — e a única coisa que o trabalho afirma ficaria indefinida.

## Contexto

A hipótese é que a **carga** da dívida sobre a receita prediz inadimplência melhor que o porte.
Uma razão só é interpretável se numerador, denominador, alinhamento temporal e população estiverem
fixados **antes** de medir.

## Decisão

**carga(operadora, ano) = dívida cobrada no ano ÷ receita anual da operadora no mesmo ano**

### Numerador — dívida cobrada

- Origem: base de ressarcimento ao SUS.
- **Deduplicado pela chave da cobrança antes de qualquer soma.** O valor da cobrança se repete em
  cada linha de atendimento; somar por linha infla o total em três ordens de grandeza. Não existe
  fator de correção — existe deduplicação pela chave.
- Escopo: cobranças **emitidas** no ano de competência, independentemente do desfecho posterior.
  Cobrança suspensa judicialmente **entra** no numerador e é marcada, porque o objetivo é medir
  exposição, não resultado.
- Atribuição: a cobrança pertence ao ano de competência do atendimento — verificado, não suposto,
  na I1: nenhuma das 148.468 GRUs mistura operadora, e apenas **69 (0,046%)** consolidam
  atendimentos de dois anos-competência — 65 na fronteira 2001–2002 e 4 em 2002–2003, no início
  do programa, antes de o ciclo de consolidação se alinhar ao ano civil. A exceção é pequena,
  localizada e não afeta o painel maduro (2015–2019); tratada como população, não como erro
  ([`revisoes/G2-coleta-e-conformacao.md`](../revisoes/G2-coleta-e-conformacao.md)).

### Denominador — receita anual

- Origem: demonstrações contábeis trimestrais da ANS.
- **Contraprestações líquidas do 4º trimestre** (conta 311, "Contraprestações líquidas / prêmios
  retidos"), que no plano de contas acumula o exercício.
- **Cadeia de fallback declarada**, nesta ordem, quando a conta preferida não existir na operadora
  ou no arquivo: contraprestações líquidas (311) → receitas com operações de assistência à saúde
  (31) → receitas (3). **A queda usada é
  registrada por observação**, não aplicada em silêncio — e a diferença de população entre usar e
  não usar a cadeia é publicada.
- **Receita nula ou negativa:** fora do painel, contada e declarada. Razão com denominador nulo não
  é número grande: é ausência de número.

### Alinhamento temporal — e a distinção que evita um erro grave

Duas regras diferentes, que uma redação descuidada já confundiu numa versão anterior deste
documento:

1. **A carga é contemporânea.** carga(operadora, *t*) usa a dívida do ano *t* e a receita do ano
   *t*. Numa operadora presente em cinco anos, há **cinco cargas**, uma por ano — e não uma carga
   fixa medida na entrada.
2. **Nenhuma covariável é medida depois do desfecho.** A receita de *t* é anterior ao desfecho de
   *t*, e o instantâneo mais recente **nunca** é usado para caracterizar um ano antigo. Receita
   medida depois do desfecho é contaminada por ele: a operadora que quebrou tem receita baixa
   **porque** quebrou.

A regra 2 é o que a fase anterior aprendeu ao descobrir que medir uma característica na foto final,
e não na entrada, inflava um efeito em mais de 50%. Ela vale para caracterizações **de coorte**; a
regra 1 vale para a métrica, que é anual por construção.

### Chave de junção

- Registro da operadora, **com preenchimento à esquerda para seis dígitos nos dois lados**, antes
  de qualquer junção.
- Junção com qualquer lado vazio é erro, não zero.
- Cobertura medida e declarada; abaixo do limiar de `config/parametros.yml`, o portão não passa.

### População e exclusões, declaradas

| Situação | Tratamento |
|---|---|
| Operadora sem demonstração contábil no ano | **Fora do painel**, e a fração é declarada, não estimada |
| Operadora cancelada depois do ano de competência | **Permanece** no painel maduro; é o objeto do teste de viés de seleção da I4 |
| Operadora que muda de registro, cinde ou incorpora | **Não é rastreada entre registros.** O efeito aparece como perda de cobertura, e é medido e declarado — a alternativa, encadear registros por nome, introduz erro maior que o que corrige |
| Operadora com receita nula ou negativa | Fora do painel; contada e declarada |
| Divergência entre publicar com e sem a cadeia de queda | **Publica-se a versão com a cadeia**, e a diferença de observações é declarada em nota |

### Faixas

Quintis da carga, com **os cortes publicados em `relatorios/tabelas/`**. Quintil, e não corte
absoluto, porque o interesse é ordenação relativa e a escala de receita atravessa várias ordens de
grandeza.

## Alternativas consideradas

- **Dívida sobre número de beneficiários.** Descartada: mede tamanho da carteira, não capacidade de
  pagamento, e a base de beneficiários não cobre o período do painel maduro.
- **Dívida absoluta.** É o critério que o projeto contesta; entra como **comparador**, medido
  pelo mesmo motor (nota de 04/12/2026, abaixo).
- **Dívida sobre ativo total.** Descartada como métrica primária: ativo é estoque e a dívida do ano é
  fluxo. Fica como **conferência de ordem de grandeza executada na I3**, cujo resultado entra na ata
  do G4 — uma segunda via que ninguém roda não é segunda via.

## Consequências e riscos

**O risco principal está no denominador**, e é preciso dizê-lo antes de alguém perguntar: receita
cai quando a operadora está em dificuldade, então carga alta pode ser **sintoma** do mesmo colapso
que causa o não pagamento, e não sua causa. Três defesas, todas na I4:

1. Usar a receita **do próprio ano da dívida**, nunca um instantâneo posterior ao desfecho — que é
   a regra 2 do alinhamento temporal, e não a de entrada na coorte.
2. **Estratificar por faixa de porte** — se a carga fosse apenas tamanho disfarçado, o gradiente
   desapareceria dentro de cada faixa.
3. **Decompor o numerador** — separar "cobrança alta por volume de atendimentos" de "cobrança alta
   por um evento caro", que são histórias diferentes com implicações diferentes.

A validação desta definição é critério do portão G4. Se ela não sobreviver, o ADR é substituído —
não emendado em silêncio.

## Notas de 04/12/2026 — o que a revisão mediu e esta decisão prometia

- **O comparador de dívida absoluta foi medido só na revisão.** A I3 comparou a carga com o porte
  (receita), não com o valor absoluto da dívida, que é o critério contestado. Medido agora, pelo
  mesmo motor: o valor absoluto **também discrimina**, menos que a carga
  (`relatorios/tabelas/efeito-carga-vs-porte.csv`, `ordenacoes-da-fila.csv`). A premissa do plano
  de que ordenar por valor "privilegia as que pagam" não se confirmou como estava escrita; o
  relatório de insights traz a leitura corrigida.
- **Os cortes dos quintis** estão publicados em `relatorios/tabelas/cortes-das-faixas.csv`.
- **A diferença de população da cadeia de fallback** está em
  `relatorios/tabelas/cobertura-dos-paineis.csv`: quantas operadora-anos usam cada conta.
- **Em que data a carga de um ano fica conhecida.** A GRU é emitida anos depois da competência do
  atendimento (`relatorios/tabelas/defasagem-de-emissao.csv`). A carga(operadora, *t*) medida aqui
  usa todas as guias da competência *t*, inclusive as emitidas depois — é uma medida
  **retrospectiva**. Para uso prospectivo, a carga teria de ser calculada só com as guias já
  emitidas na data da decisão; essa versão não foi medida, e é limitação declarada no relatório.
- **Rótulo das contas.** A conta 311 chama-se, no arquivo da ANS, "Contraprestações líquidas /
  prêmios retidos"; a redação original dizia "contraprestações efetivas". O número não muda.
