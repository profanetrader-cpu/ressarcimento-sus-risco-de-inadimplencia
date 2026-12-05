# Dashboard

RE5. O painel é organizado em torno de uma pergunta: **por qual critério ordenar a cobrança do
ressarcimento — carga, valor da dívida ou porte — e onde o melhor deles deixa de valer?** A
especificação técnica (conector, esquema de cada tabela, texto fixo de cada seção) está em
[`painel/esquema.md`](../painel/esquema.md); este documento é a leitura e a recomendação.

**Painel publicado:** <https://datastudio.google.com/reporting/53ed09c0-4ef7-4db6-9e26-dad22b58f937>
— três páginas, aberto sem login. Capturas de tela em [`painel/capturas/`](../painel/capturas/).

As cinco tabelas que o alimentam estão versionadas em `dados/processados/4-publicacao/`, derivadas
por código de `relatorios/tabelas/`.

## O que o painel mostra, página a página

**1. O achado.** Os três critérios lado a lado: a razão da taxa de inscrição em dívida ativa
entre os quintis extremos — 5,70× pela carga (IC 95% 3,89–8,95), 2,68× pelo valor absoluto
(1,84–4,06) e 1,05× pelo porte (0,71–1,49) — e a taxa em cada quintil de cada critério.

![Página 1 do painel](../painel/capturas/pagina-1-o-achado.png)

**2. O que cada ordenação alcança.** No quintil de topo: 40,1% dos casos de dívida ativa pela
carga, 31,1% pelo valor, 21,9% pelo porte; e 24,9%, 81,8% e 76,2% do valor cobrado. O valor chega
ao dinheiro; a carga chega ao risco. Na mesma página, a discriminação de cada critério (AUC 0,70 ·
0,63 · 0,49) e **o efeito entre as operadoras que permanecem**: 3,64× (2,13–7,97), restrito a quem
ainda recebe cobrança em 2025. Esse segundo número é a referência para uma fila de operadoras
ativas, e não corrige o primeiro: condiciona em permanecer no programa, que é posterior ao
desfecho, e responde a outra pergunta.

![Página 2 do painel](../painel/capturas/pagina-2-o-que-cada-ordenacao-alcanca.png)

**3. Limites e proveniência.** A **composição do desfecho** por faixa de carga — por que "não
pagou" não é uma coisa só: pagamento integral, parcelamento, suspensão judicial, pendência e
dívida ativa aparecem separados (ADR-007), e se sobrepõem. O **limite de escopo**, em seção
própria e não em nota de rodapé: em **Cooperativa Médica**, 40,79% do painel, a razão é **1,73×**
com intervalo 0,93–3,19 — abaixo do limiar de 2× e sem se distinguir de 1; em Medicina de Grupo,
5,75× (3,49–14,0). E o **volume processado**: quatro fontes, 131 arquivos, 757 MiB.

![Página 3 do painel](../painel/capturas/pagina-3-limites-e-proveniencia.png)

## Interpretação

O painel não entrega um modelo: entrega uma **ordenação de fila** e o que ela alcança. A leitura
que os dados sustentam é que valor e carga respondem a perguntas diferentes. O valor diz onde está
o dinheiro — e nenhum critério de risco muda o fato de que quatro quintos do valor cobrado estão
no quinto de maiores cobranças. A carga diz, entre cobranças de tamanho parecido, qual tende a não
ser paga: dentro do terço de maiores cobranças, a inscrição em dívida ativa vai de 18,1% a 42,1%
conforme a carga. O porte, que é o critério mais intuitivo de todos, não ordena nada.

## Sugestões de ação

- **Usar a carga como critério de risco dentro de faixas de valor**, em vez de ordenar só por
  valor ou só por carga.
- **Tratar o quinto de maior carga como grupo de atenção antecipada**: tem 24,9% do valor cobrado,
  mas 40,1% dos casos de dívida ativa e 50,4% do valor que ficou em aberto.
- **Não usar o porte como critério de prioridade.**
- **Não aplicar a carga sozinha em Cooperativa Médica** — critério complementar ou revisão manual.
- **Ler todo número com o intervalo ao lado.** Uma razão de 3,64× com intervalo de 2,13 a 7,97 é
  um efeito real cuja magnitude ainda é incerta; a largura do intervalo é parte da informação.
- **Antes de qualquer uso operacional, recalcular a carga só com as guias já emitidas na data da
  decisão.** A medida deste painel é retrospectiva
  ([limitações](05-relatorio-de-insights.md#limitações)).

## Construção e conferência

A montagem é um passo manual, feito na conta da ferramenta: as cinco tabelas foram importadas para
uma planilha (uma aba por tabela), cada aba virou uma fonte de dados pelo conector Google Sheets,
e o conteúdo foi arranjado em três páginas. A definição de cada elemento — fonte, campos, filtro e
texto fixo — está em [`painel/esquema.md`](../painel/esquema.md#3-o-painel-como-foi-montado), porque
a ferramenta não exporta a própria definição.

**Conferência.** Em 05/12/2026 o endereço público foi aberto num navegador sem sessão (perfil
vazio, sem conta) e cada número exibido foi comparado com as tabelas publicadas: 5,70 · 2,68 ·
1,05 e seus intervalos; 40,1 / 24,9 / 50,4% no quinto de topo de carga; AUC 0,70 / 0,63 / 0,49;
3,64 entre sobreviventes; 1,73 [0,93–3,19] em Cooperativa Médica; 757,12 MiB em 131 arquivos.
Todos coincidem. A primeira passada achou quatro defeitos de montagem, nenhum de valor, corrigidos
no mesmo dia ([`painel/esquema.md`](../painel/esquema.md#4-construção-e-conferência), §4).

**O que o painel não mostra.** A ferramenta não desenha barra de erro: o intervalo da razão está
em tabela, e o intervalo da taxa de cada quintil não aparece. A lista completa está em
`painel/esquema.md`, §4.

**Atualização.** O painel lê a planilha, não o repositório: se as tabelas forem regeradas com
outros números, a planilha precisa ser atualizada à mão.
