# Esquema do painel — conector, tabelas e seções

**Iteração:** I5 · **Portão:** G6 · **Ferramenta:** Looker Studio

Este documento é o contrato entre `dados/processados/4-publicacao/` e o painel. Ele existe
porque a ferramenta de dashboard não exporta a própria definição em texto — o conector, o
esquema de cada tabela e o papel de cada seção precisam estar registrados aqui, em vez de
existirem só dentro da conta que hospeda o painel.

**Painel publicado:** <https://datastudio.google.com/reporting/53ed09c0-4ef7-4db6-9e26-dad22b58f937>
· capturas de tela em [`capturas/`](capturas/) · definição de cada elemento, como foi montado, na §3.

## 1. Origem dos dados e conector

**Origem única.** Toda tabela abaixo é gerada por `src/transformacao/publicar_tabelas.py`,
que lê exclusivamente de `relatorios/tabelas/` — nunca um número digitado à mão (plano
§7, "origem única do número"). Reexecutar `./tarefa publicar-tabelas` reproduz as cinco
tabelas de forma determinística a partir do mesmo `relatorios/tabelas/`. As cinco são versionadas.

**Conector Looker Studio: Google Sheets.** O Looker Studio não lê arquivo local em disco;
o caminho usado é:

1. Usar os cinco CSVs versionados em `dados/processados/4-publicacao/` (ou regerá-los com
   `./tarefa publicar-tabelas`).
2. Importar cada CSV como uma aba de uma única planilha Google Sheets (uma aba por
   tabela, nome da aba = nome do arquivo sem extensão).
3. Conectar o Looker Studio à planilha com o conector nativo **Google Sheets**, uma fonte
   de dados por aba.

**Atualização — deliberadamente manual.** O projeto opera sobre um instantâneo congelado
(plano §3, "fora: atualização contínua") — não há razão para conector ao vivo sobre fonte
que muda. Atualizar o painel depois de uma nova execução do pipeline é: rodar
`./tarefa publicar-tabelas` de novo, re-exportar os cinco CSVs, colar por cima das
mesmas abas da planilha (mesmo intervalo, mesmo cabeçalho) e clicar em "atualizar dados"
no Looker Studio. Nenhum campo calculado do painel deve refazer conta que já vem pronta
do CSV — o painel visualiza, não recalcula.

## 2. Esquema das tabelas

### 2.1 `painel_gradiente.csv` — a comparação central: carga, valor absoluto e porte

A tabela de origem da comparação entre critérios e de todo intervalo de confiança exibido. Uma
linha por combinação (estimando × quintil do próprio critério).

| Coluna | Tipo | Descrição |
|---|---|---|
| `estimando` | texto | `carga_coorte_inteira`, `carga_sobreviventes`, `valor_absoluto_coorte_inteira` ou `porte_coorte_inteira` |
| `criterio` | texto | O critério que ordena os quintis: `carga`, `valor_absoluto` ou `porte` |
| `rotulo_estimando` | texto | Rótulo legível para legenda/eixo |
| `pergunta_respondida` | texto | A pergunta que aquele estimando responde — texto de apoio do estimando |
| `estimativa_causal` | booleano | Sempre `False` — nenhuma série é causal |
| `quintil` | texto | `Q1` (menor) a `Q5` (maior) **do próprio critério** — eixo X |
| `n` | inteiro | Operadora-anos na célula |
| `taxa_pct` | número (%) | Taxa do desfecho na célula — altura da coluna |
| `ic_baixo_pct`, `ic_alto_pct` | número (%) | Intervalo de 95% da taxa de cada célula (não exibido no painel — ver §4) |
| `razao_extremos` | número | Razão Q5/Q1 do estimando (repetida nas 5 linhas) — o número da manchete |
| `razao_ic_baixo`, `razao_ic_alto` | número | Intervalo de 95% da razão |
| `razao_observado_ruido`, `eta_quadrado` | número | Medidas de comparação entre fatores (ADR-006) |
| `replicas` | inteiro | Réplicas do bootstrap |

**Uso no painel:** colunas com `quintil` no eixo X, `taxa_pct` na altura, uma série por
`rotulo_estimando` — lado a lado, nunca somadas; `razao_extremos` e seu intervalo em números e em
tabela (páginas 1 e 2).

### 2.1b `painel_ordenacoes.csv` — o que cada ordenação da fila alcança

Uma linha por combinação (critério × quintil do próprio critério).

| Coluna | Tipo | Descrição |
|---|---|---|
| `criterio`, `rotulo_criterio` | texto | `carga`, `valor_absoluto`, `porte` e o rótulo legível |
| `quintil` | texto | `Q1` a `Q5` do próprio critério |
| `n` | inteiro | Operadora-anos no quintil |
| `taxa_divida_ativa_pct` | número (%) | Taxa do desfecho principal no quintil |
| `pct_dos_casos` | número (%) | Fração de todos os casos de dívida ativa que cai no quintil |
| `pct_do_cobrado` | número (%) | Fração de todo o valor cobrado que cai no quintil |
| `pct_do_em_aberto` | número (%) | Fração de todo o valor em aberto (sem pagamento nem parcelamento) |
| `em_aberto_sobre_cobrado_pct` | número (%) | Dentro do quintil: valor em aberto ÷ valor cobrado |
| `nao_pago_sobre_cobrado_pct` | número (%) | Dentro do quintil: valor sem pagamento registrado ÷ cobrado (leitura mais dura) |
| `razao_q5_q1`, `auc`, `ks` | número | Discriminação do critério (repetidas nas 5 linhas) |

**Uso no painel:** linhas de `em_aberto_sobre_cobrado_pct` por quintil, uma por critério; e, só
para `quintil = Q5`, colunas de `pct_dos_casos`, `pct_do_cobrado` e `pct_do_em_aberto` com uma
linha de referência em 20% (o que uma fila sem critério alcançaria) — página 2.

### 2.2 `painel_composicao.csv` — composição do desfecho por faixa de carga

Formato longo: uma linha por combinação (faixa de carga × indicador).

| Coluna | Tipo | Descrição |
|---|---|---|
| `faixa_carga` | texto | `C1` a `C5` |
| `n_operadora_anos` | inteiro | Tamanho da faixa |
| `massa_suficiente` | booleano | Sempre `True` nas cinco faixas do painel maduro |
| `carga_mediana` | número | Carga mediana da faixa (contexto, não para eixo principal) |
| `indicador` | texto | `divida_ativa`, `pago_integralmente`, `suspensao_judicial`, `parcelamento_deferido` (deferido ou quitado), `parcelamento_solicitado` (qualquer situação, inclui os deferidos), `pendente` |
| `tipo` | texto | `desfecho_principal`, `desfecho_secundario` ou `composicao` — controla estilo visual (o principal se destaca dos demais) |
| `descricao` | texto | Frase de apoio por indicador |
| `percentual` | número (%) | Valor do indicador naquela faixa |

**Uso no painel:** linhas com `faixa_carga` no eixo X e `percentual` na altura, uma por
`indicador` — página 3. Linhas, e não colunas empilhadas, porque **os indicadores não são
mutuamente exclusivos** (uma operadora-ano pode estar ao mesmo tempo em `suspensao_judicial` e
`pendente`): somados por faixa passam de 100%. Não é erro de dado, é sobreposição de estado, e é
por isso que ADR-007 exige abrir esta composição antes de usar o desfecho binário.

### 2.3 `painel_limite_de_escopo.csv` — a seção obrigatória do portão G6

Uma linha por modalidade de operadora.

| Coluna | Tipo | Descrição |
|---|---|---|
| `MODALIDADE_OPERADORA` | texto | Nome da modalidade |
| `n_total` | inteiro | Operadora-anos na modalidade |
| `fracao_do_painel_pct` | número (%) | Participação da modalidade no painel maduro |
| `massa_suficiente` | booleano | Se a modalidade teve massa para testar (piso de `config/parametros.yml`) |
| `c1_pct`, `c5_pct` | número (%) | Taxa do desfecho no quintil de menor e de maior carga, dentro da modalidade |
| `razao` | número | Razão C5/C1 dentro da modalidade (vazia se `c1_pct` = 0 ou massa insuficiente) |
| `razao_ic_baixo`, `razao_ic_alto` | número | Intervalo de 95% dessa razão (bootstrap dentro da modalidade) |
| `razao_cortes_globais` | número | A mesma razão usando os cortes de carga da coorte inteira |
| `limiar_gradiente_minimo` | número | O limiar do projeto (2,0), repetido para desenhar a linha de referência |
| `situacao` | texto | "critério discrimina" / "limite de escopo — efeito abaixo do limiar e intervalo inclui 1" / "limite de escopo — efeito menor que o limiar, mas distinguível de 1" / "sinal correto, razão indefinida (C1 = 0%)" / "massa insuficiente para testar" |
| `limite_de_escopo` | booleano | `True` quando há massa suficiente **e** a razão fica abaixo do limiar |

**Uso no painel:** barras com `MODALIDADE_OPERADORA` e `razao`, com linha de referência no limiar
(2,0), e uma tabela com as cinco modalidades, o intervalo e a `situacao` — página 3. A modalidade
com `limite_de_escopo = True` é, hoje, só **Cooperativa Médica** (1,73×, intervalo 0,93–3,19,
40,79% do painel). Autogestão (razão indefinida) e as modalidades sem massa aparecem na mesma
tabela com `limite_de_escopo = False`: não são "o critério falhou aqui", são "não há como testar
aqui", e a coluna `situacao` mantém essa distinção visível.

### 2.4 `painel_volume.csv` — volume processado por fonte

| Coluna | Tipo | Descrição |
|---|---|---|
| `fonte` | texto | Chave técnica da fonte (`ressarcimento`, `diops`, `iep`, `cadastro`) — só as quatro de modelagem; a referência de reconciliação não entra |
| `rotulo_fonte` | texto | Nome legível para o eixo/legenda |
| `arquivos` | inteiro | Quantidade de arquivos brutos daquela fonte |
| `bytes` | inteiro | Tamanho total em bytes |
| `mebibytes` | número | Tamanho total em MiB |
| `pct_do_volume_total` | número (%) | Participação da fonte no volume total processado |

**Uso no painel:** tabela com linha de total, ao pé da página 3 — não é o achado, é a
documentação de volume que RQ10 exige citada no painel, não escondida atrás da tabela final.

## 3. O painel como foi montado

Três páginas. Cada elemento abaixo traz a fonte de dados (a aba da planilha), os campos e o
filtro — o suficiente para remontar o painel em outra conta. Entre parênteses, o nome com que o
campo aparece na tela. **Agregação:** nos números em destaque e nas tabelas por critério a métrica
usa **média**, porque o valor se repete nas cinco linhas do critério e a média devolve o próprio
valor (a soma o multiplicaria por cinco). Nos demais elementos há uma linha por combinação, e a
agregação não altera o valor; a linha de total da tabela de volume é soma.

### Página 1 — "O achado" ([captura](capturas/pagina-1-o-achado.png))

| Elemento | Fonte | Campos | Filtro e ordem |
|---|---|---|---|
| Três números em destaque | `painel_gradiente` | métrica `razao_extremos` (Carga · Valor Absoluto · Porte) | um filtro por número: `estimando` = `carga_coorte_inteira`, `valor_absoluto_coorte_inteira`, `porte_coorte_inteira` |
| Tabela do intervalo | `painel_gradiente` | dimensão `rotulo_estimando` (Critério); métricas `razao_extremos` (Razão), `razao_ic_baixo` (IC 95% — de), `razao_ic_alto` (até) | exclui `estimando` = `carga_sobreviventes` |
| Colunas agrupadas | `painel_gradiente` | dimensão `quintil` (Quintil do próprio critério, Q1 = menor); detalhamento `rotulo_estimando`; métrica `taxa_pct` (% com dívida ativa) | exclui `carga_sobreviventes`; `quintil` crescente |

Textos fixos:

> **Por qual critério ordenar a cobrança do ressarcimento ao SUS?** A carga da dívida sobre a
> receita ordena o risco melhor que o valor da dívida; o porte não ordena nada. Painel: 3.408
> operadora-anos, 2015–2019.

> Razão da taxa de dívida ativa entre o quinto de maior e o de menor valor de cada critério.

> Do menor ao maior quintil de carga, a inscrição em dívida ativa vai de 6,3% a 35,9%. Pelo valor
> da dívida, de 10,4% a 27,9%. Pelo porte, não há ordem. O intervalo de 95% vem de reamostragem de
> operadoras inteiras (2.000 réplicas). Nenhuma das três medidas é estimativa causal.

### Página 2 — "O que cada ordenação alcança" ([captura](capturas/pagina-2-o-que-cada-ordenacao-alcanca.png))

| Elemento | Fonte | Campos | Filtro e ordem |
|---|---|---|---|
| Colunas agrupadas, quintil de topo | `painel_ordenacoes` | dimensão `rotulo_criterio`; métricas `pct_dos_casos` (% dos casos de dívida ativa), `pct_do_cobrado` (% do valor cobrado), `pct_do_em_aberto` (% do valor em aberto) | `quintil` = `Q5`; eixo de 0 a 100; linha de referência em 20 ("20% = sem concentração") |
| Linhas | `painel_ordenacoes` | dimensão `quintil`; detalhamento `rotulo_criterio`; métrica `em_aberto_sobre_cobrado_pct` (% do cobrado que ficou em aberto) | `quintil` crescente |
| Tabela de discriminação | `painel_ordenacoes` | dimensão `rotulo_criterio`; métricas `razao_q5_q1` (Razão Q5/Q1), `auc` (AUC), `ks` (KS) | `auc` decrescente |
| Número em destaque | `painel_gradiente` | métrica `razao_extremos` (Carga, só operadoras ainda cobradas em 2025) | `estimando` = `carga_sobreviventes` |

Textos fixos:

> **Casos ou dinheiro? Cada critério alcança uma coisa.** A carga encontra os casos de dívida
> ativa; o valor encontra o dinheiro. O quinto de topo de cada critério é 20% das operadora-anos.

> Ordenar pela carga põe 40,1% dos casos de dívida ativa no quinto de topo, mas só 24,9% do
> dinheiro cobrado. Ordenar pelo valor põe 81,8% do dinheiro e 31,1% dos casos. Os dois critérios
> se complementam: o valor diz onde está o dinheiro, a carga diz qual dele está em risco. Entre as
> operadoras que seguem sendo cobradas em 2025, a razão da carga cai de 5,70 para 3,64 (IC 95%:
> 2,13 a 7,97): parte do achado vem de operadoras que saíram do mercado. AUC 0,50 equivale a
> sorteio. Esse recorte condiciona em continuar sendo cobrada, que é posterior ao desfecho: não
> corrige o primeiro número, responde a outra pergunta.

### Página 3 — "Limites e proveniência" ([captura](capturas/pagina-3-limites-e-proveniencia.png))

| Elemento | Fonte | Campos | Filtro e ordem |
|---|---|---|---|
| Linhas, composição do desfecho | `painel_composicao` | dimensão `faixa_carga`; detalhamento `indicador` (seis séries); métrica `percentual` (% dos operadora-anos) | `faixa_carga` crescente |
| Barras, razão por modalidade | `painel_limite_de_escopo` | dimensão `MODALIDADE_OPERADORA`; métrica `razao` (Razão C5/C1 da carga) | exclui `razao` nula — ficam Medicina de Grupo e Cooperativa Médica; linha de referência em 2 ("limiar mínimo fixado antes de medir") |
| Tabela das modalidades | `painel_limite_de_escopo` | dimensões `MODALIDADE_OPERADORA` (Modalidade), `situacao` (Situação); métricas `n_total`, `fracao_do_painel_pct`, `c1_pct`, `c5_pct`, `razao`, `razao_ic_baixo`, `razao_ic_alto` | `n_total` decrescente; as cinco modalidades, com `null` onde a razão não se calcula |
| Tabela de volume | `painel_volume` | dimensão `rotulo_fonte` (Fonte); métricas `arquivos`, `mebibytes` (MiB), `pct_do_volume_total` (% do volume) | `mebibytes` decrescente; linha de total |

Textos fixos:

> **Onde o critério vale, onde não vale, e de onde vêm os dados.** A carga não discrimina em
> Cooperativa Médica, que é 40,8% do painel.

> Os estados se sobrepõem: uma operadora-ano pode ter parcelamento e dívida ativa. Por isso as
> linhas somam mais de 100%.

> **Sugestões de ação.** Ordenar a fila de cobrança pelo valor para alcançar o dinheiro e, dentro
> dela, usar a carga para apontar o que está em risco. Não aplicar a carga sozinha em Cooperativa
> Médica: ali a razão é 1,73 e o intervalo (0,93 a 3,19) inclui 1. **Limites.** A medida mostra
> ordenação, não causa. É retrospectiva: usa todas as cobranças de cada ano, inclusive as emitidas
> depois. Painel de 2015 a 2019, 3.408 operadora-anos. Fonte: Dados Abertos da ANS.

## 4. Construção e conferência

A montagem é trabalho manual, na conta da ferramenta; a §3 é o que a torna reproduzível por
qualquer pessoa com acesso ao Looker Studio. Na data da conferência a ferramenta exibia o aviso
"O Looker Studio agora se chama Data Studio", e o endereço do painel usa o domínio
`datastudio.google.com`: é a mesma ferramenta.

**Conferência, em 05/12/2026.** O endereço público foi aberto num navegador sem sessão (perfil
vazio, sem conta), página por página, e cada número exibido foi comparado com o CSV de
`dados/processados/4-publicacao/`. A primeira passada encontrou quatro defeitos de montagem —
nenhum de valor: o eixo do gráfico de linhas da página 2 fora de ordem (Q1, Q3, Q2, Q4, Q5),
cabeçalhos trocados na tabela do intervalo, a linha do limiar ausente no gráfico de modalidades e
a chave técnica da fonte no lugar do rótulo na tabela de volume. Corrigidos e conferidos de novo
no mesmo dia. Uma terceira passada, depois de ajustes nos textos fixos, é a das capturas em
`capturas/`.

**O que o painel não mostra, em relação ao que as tabelas permitem.**

- **Barra de erro.** A ferramenta não desenha. O intervalo de 95% da razão aparece em tabela, ao
  lado do gráfico; o intervalo da taxa de cada quintil (`ic_baixo_pct`, `ic_alto_pct`) não é
  exibido.
- **Uma linha da tabela de modalidades.** Na página 3, a tabela de volume encobre a quinta linha
  (Seguradora Especializada em Saúde: 45 operadora-anos, 1,32% do painel, sem massa para testar).
  O dado está em `painel_limite_de_escopo.csv`.
- **Cor de alerta na modalidade fora do escopo.** As duas barras têm a mesma cor; o que marca
  Cooperativa Médica é a linha do limiar, a coluna `Situação` da tabela e o cabeçalho da página.

**Atualização.** O painel lê a planilha, não o repositório. Se as tabelas forem regeradas com
outros números, as cinco abas precisam ser substituídas à mão (§1), e os textos fixos acima, que
citam números, conferidos de novo.
