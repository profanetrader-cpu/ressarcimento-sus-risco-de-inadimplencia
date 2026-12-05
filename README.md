# Ressarcimento ao SUS — carga da dívida e risco de inadimplência

**Autoria:** Eliane Oliveira · projeto de análise de dados sobre dados abertos da ANS.

A ANS cobra das operadoras de plano de saúde o custo dos atendimentos que seus beneficiários
fizeram na rede pública. Parte dessa cobrança não é paga e termina inscrita em dívida ativa. A
pergunta: **o que, no que se observa de uma operadora, antecipa que ela não vai pagar?**

Entre 2015 e 2019, o quinto das operadoras com maior **carga** — dívida cobrada no ano ÷ receita
do mesmo ano — teve inscrição em dívida ativa **5,70 vezes** mais frequente que o quinto de menor
carga (IC 95% 3,89–8,95; 3.408 operadora-anos, 770 operadoras). Ordenar pelo **valor absoluto** da
dívida, que é o critério intuitivo, também separa, mas menos: **2,68×** (IC 1,84–4,06). O **porte**
da operadora não separa nada: **1,05×**, com intervalo que inclui 1.

**A decisão que isso informa.** Valor e carga respondem a perguntas diferentes, e a fila de
cobrança precisa das duas. O valor diz **onde está o dinheiro**: o quinto de maiores cobranças
concentra 81,8% do valor cobrado. A carga diz **qual dinheiro está em risco**: no quinto de maior
carga, 59,1% do valor cobrado ficou em aberto — sem pagamento nem parcelamento —, contra 2,5% no
de menor carga; e dentro do terço de maiores cobranças a inscrição em dívida ativa vai de 18,1% a
42,1% conforme a carga. A recomendação é usar a carga como critério de risco **junto** do valor,
não no lugar dele ([relatório de insights](docs/05-relatorio-de-insights.md)).

**Painel:** [abrir no Looker Studio](https://datastudio.google.com/reporting/53ed09c0-4ef7-4db6-9e26-dad22b58f937) — três páginas, sem login.

![Inscrição em dívida ativa por quintil de carga, de valor absoluto e de porte, com intervalo de 95%](relatorios/figuras/efeito-carga-vs-porte.png)

![O que cada ordenação da fila alcança: valor em aberto por quintil e participação do quintil de topo](relatorios/figuras/ordenacoes-da-fila.png)

## Onde está cada entregável

| Entregável | Onde | Situação |
|---|---|---|
| Dissertação sobre o problema e por que dados ajudam | [`docs/02-dissertacao.md`](docs/02-dissertacao.md) | pronto |
| Fontes de dados e método de coleta | [`docs/03-fontes-e-coleta.md`](docs/03-fontes-e-coleta.md) · [`config/fontes.yml`](config/fontes.yml) · [`dados/brutos/MANIFESTO.md`](dados/brutos/MANIFESTO.md) | pronto |
| Análise exploratória — scripts e notebook | [`notebooks/04-analise-exploratoria.ipynb`](notebooks/04-analise-exploratoria.ipynb) (executado, com saídas) · [`docs/04-analise-exploratoria.md`](docs/04-analise-exploratoria.md) · `src/` | pronto |
| Relatório de insights e recomendação | [`docs/05-relatorio-de-insights.md`](docs/05-relatorio-de-insights.md) | pronto |
| Dashboard no Looker Studio | [`docs/06-dashboard.md`](docs/06-dashboard.md) · [`painel/esquema.md`](painel/esquema.md) · dados em [`dados/processados/4-publicacao/`](dados/processados/4-publicacao/) | publicado: [abrir o painel](https://datastudio.google.com/reporting/53ed09c0-4ef7-4db6-9e26-dad22b58f937) · capturas em [`painel/capturas/`](painel/capturas/) · conferido sem login em 05/12/2026 |
| Autorização de cessão e contato | [`AUTORIZACAO.md`](AUTORIZACAO.md) | pronto (sem documento pessoal no repositório) |

Os três tópicos de documentação pedidos: **coleta de dados** em `docs/03`; **modelagem** em
[Modelo de dados](#modelo-de-dados), no [dicionário de dados](dados/catalogo/dicionario-de-dados.md)
e nas decisões sobre [a métrica](docs/decisoes/ADR-004-metrica-de-carga.md), [o
desfecho](docs/decisoes/ADR-007-definicao-do-desfecho.md) e [os
painéis](docs/decisoes/ADR-005-graos-e-paineis.md); **conclusões** em `docs/05`.

## Números que sustentam a leitura

Todo número abaixo sai de uma tabela versionada em `relatorios/tabelas/`, gerada pelo pipeline.

| Quantidade | Valor | Tabela |
|---|---:|---|
| Carga — razão entre quintis extremos, coorte inteira | **5,70×** [3,89–8,95] · AUC 0,70 | `efeito-carga-vs-porte.csv`, `ordenacoes-resumo.csv` |
| Valor absoluto da dívida — mesma medida | 2,68× [1,84–4,06] · AUC 0,63 | idem |
| Porte (receita) — mesma medida | 1,05× [0,71–1,49] · AUC 0,49 | idem |
| Carga, só operadoras que ainda recebem cobrança em 2025 | 3,64× [2,13–7,97] | `efeito-carga-vs-porte.csv` |
| Casos de dívida ativa no quintil de topo: carga · valor · porte | 40,1% · 31,1% · 21,9% | `ordenacoes-resumo.csv` |
| Valor cobrado no quintil de topo: carga · valor · porte | 24,9% · 81,8% · 76,2% | idem |
| Valor em aberto ÷ cobrado, do 1º ao 5º quintil de carga | 2,5% → 59,1% | `ordenacoes-da-fila.csv` |
| Carga dentro de cada terço de valor absoluto | 6,97× · 7,96× · 2,33× | `ordenacoes-cruzadas.csv` |
| Reconciliação do cobrado contra o total oficial da ANS | −0,02% | `reconciliacao.csv` |
| Critérios de fracasso fixados no plano | 6 de 6 passaram | `criterios-de-fracasso.csv` |

## Volume processado

| Fonte | Linhas conformadas | Arquivos de origem | Volume bruto |
|---|---:|---:|---:|
| Ressarcimento ao SUS — atendimentos | 10.507.502 | 1 ZIP (25 CSV anuais) | 407,9 MiB |
| Ressarcimento ao SUS — GRUs (cobranças, deduplicadas) | 148.468 | — | — |
| DIOPS — lançamentos contábeis | 29.865.300 | 43 ZIP | 321,7 MiB |
| IEP — índice de pagamento por operadora e competência | 227.406 | 85 CSV | 26,3 MiB |
| Cadastro de operadoras | 4.182 | 2 CSV | 1,3 MiB |
| **Quatro fontes** | — | **131** | **757 MiB** |

Período: 2001–2025 (ressarcimento), 2015–2025 (DIOPS), 2014-07 a 2026-07 (IEP). Somar o valor
cobrado por linha de atendimento, sem deduplicar pela guia, dá R$ 26,5 trilhões em vez de
R$ 12,98 bilhões — **2.044,8 vezes** o valor certo (`deduplicacao-por-gru.csv`).

## Como reproduzir

Requer `bash` e `podman` no computador; nenhuma biblioteca de análise fora do contêiner.

```
./tarefa tudo
```

Restaura o dado bruto do snapshot versionado (SHA-256 conferido arquivo a arquivo), roda a cadeia
inteira — conformação, qualidade, reconciliação, painéis, métrica, ataques ao achado, tabelas do
painel — e verifica antes e depois. Não usa rede. Pico de memória medido: cerca de 3 GB. Ao final,
`git status --short relatorios dados/processados/4-publicacao` vazio significa que a reprodução
chegou, byte a byte, às tabelas e figuras publicadas. Tempo por etapa, o que uma divergência
significa e o que ainda não foi testado (segunda máquina, Docker):
[`docs/09-reprodutibilidade.md`](docs/09-reprodutibilidade.md).

## Modelo de dados

Cada camada tem um grão declarado; a soma de valor só acontece depois da deduplicação pela guia.

```
dados/brutos/            como a ANS publica (imutável, conferido por hash)
   │  tipagem, chaves, deduplicação
   ▼
1-conformado/   atendimentos  (linha de atendimento ........ 10,5 milhões)
                gru           (guia de cobrança ............ 148 mil)   ← chave do valor
                diops         (operadora × trimestre × conta  29,9 milhões)
                iep · cadastro
   │  agregação por operadora × ano
   ▼
2-integrado/    numerador (GRU → operadora-ano) · receita (DIOPS, 4º tri) · fluxo (IEP)
   │  junção pelo registro da operadora, cobertura medida
   ▼
3-analitico/    painel-maduro  operadora × ano, 2015–2019 ..... 3.685 → 3.408 com carga
                painel-fluxo   operadora × ano, 2016 em diante
   │  métrica, incerteza, ataques
   ▼
relatorios/tabelas/  →  dados/processados/4-publicacao/   (tabelas do painel)
```

Definição de cada coluna: [`dados/catalogo/dicionario-de-dados.md`](dados/catalogo/dicionario-de-dados.md);
de onde vem cada campo: [`dados/catalogo/linhagem.md`](dados/catalogo/linhagem.md).

## Limitações

- **Associação, não causa.** Receita cai quando a operadora vai mal; carga alta pode ser sintoma
  do mesmo problema que leva ao não pagamento.
- **A medida é retrospectiva.** A guia é emitida anos depois do atendimento — só 38,7% das guias
  da janela saíram em até dois anos. A carga de um ano só fica completa depois disso; a versão
  calculável na data da decisão não foi medida.
- **Não vale igual em toda modalidade.** Em Cooperativa Médica (40,8% do painel) a razão cai para
  1,73×, com intervalo 0,93–3,19, que inclui 1.
- **O efeito cai entre quem permanece.** De 5,70× para 3,64× restringindo às operadoras que ainda
  recebem cobrança em 2025; excluindo cobranças suspensas na Justiça, 4,15×.
- **Um painel ficou sem uso.** O painel de fluxo, previsto para testar se o achado vale no período
  recente, tem 36% de cobertura de receita e não sustenta o teste; a pergunta fica aberta.
- **R$ 629,5 milhões sem explicação.** Em 34.409 guias o valor cobrado excede a soma dos
  atendimentos que as compõem (4,85% do cobrado). A causa não foi encontrada.

Lista completa em [`docs/05-relatorio-de-insights.md#limitações`](docs/05-relatorio-de-insights.md#limitações).

## Como o problema foi escolhido

Três bases públicas foram comparadas por evidência — contratação pública, reclamação de consumidor
e esta —, sob critério com pesos fixados antes de medir. O que decidiu foi a sobrevivência do
achado a uma tentativa séria de derrubá-lo. Critérios, candidatas e o que eliminou cada uma:
[`docs/07-selecao-do-problema.md`](docs/07-selecao-do-problema.md).

## Mapa da documentação

| Documento | Responde a |
|---|---|
| [`docs/02-dissertacao.md`](docs/02-dissertacao.md) | O problema, por que importa, como a análise de dados ajuda |
| [`docs/03-fontes-e-coleta.md`](docs/03-fontes-e-coleta.md) | As quatro fontes, coleta, conformação, deduplicação, reconciliação |
| [`docs/04-analise-exploratoria.md`](docs/04-analise-exploratoria.md) | Tendência, distribuições, correlações, painéis, gradiente preliminar |
| [`docs/05-relatorio-de-insights.md`](docs/05-relatorio-de-insights.md) | O achado, o que sobreviveu ao ataque, limitações, recomendação |
| [`docs/06-dashboard.md`](docs/06-dashboard.md) | O painel: a pergunta, a leitura e as ações |
| [`docs/07-selecao-do-problema.md`](docs/07-selecao-do-problema.md) | Como a base foi escolhida entre candidatas |
| [`docs/08-desafios-tecnicos.md`](docs/08-desafios-tecnicos.md) | Defeitos reais encontrados e como foram resolvidos |
| [`docs/09-reprodutibilidade.md`](docs/09-reprodutibilidade.md) | Como rodar do zero, tempos, memória, o que não foi testado |
| [`docs/10-glossario.md`](docs/10-glossario.md) | Termos e siglas |
| Anexos de processo | [`docs/00-plano-de-projeto.md`](docs/00-plano-de-projeto.md) · [`docs/01-requisitos-e-rastreabilidade.md`](docs/01-requisitos-e-rastreabilidade.md) · [`docs/decisoes/`](docs/decisoes/) (uma decisão por escolha não óbvia) · [`docs/revisoes/`](docs/revisoes/) (atas) |

## Desafios e decisões técnicas

O que deu errado de verdade, e com o que foi resolvido — detalhe em
[`docs/08-desafios-tecnicos.md`](docs/08-desafios-tecnicos.md).

- **O valor da cobrança se repete em cada linha de atendimento.** Somar por linha infla o total em
  2.044,8×. Resolvido com deduplicação pela chave da guia antes de qualquer soma, e conferido
  contra o total que a própria ANS publica (−0,02%).
- **A conformação consumia 12,5 GB de RAM.** Lia cada fonte inteira antes de gravar. Reescrita para
  um arquivo por vez, com gravação incremental em Parquet e leitura por coluna: 3 GB, mesmas saídas.
- **8.390 valores viravam nulo sem erro.** Um arquivo do índice de pagamento usa separador de
  milhar; a conversão de tipo o descartava em silêncio. Só apareceu quando toda conversão passou a
  contar o que transforma em nulo.
- **A mesma coluna em quatro formatos.** A competência do índice de pagamento vem como `2014/07`,
  `2015//04`, `201601` e `2021-08`. Ordenada como texto, embaralhava a série acumulada e triplicava
  a contagem de quebras (6.099 em vez de 2.049).
- **Um clone novo não rodava.** Pastas vazias não eram versionadas e a primeira verificação
  falhava. Só um clone de verdade mostrou; hoje `./tarefa tudo` parte do clone.
- **A fonte reescreve os arquivos no lugar.** O dado bruto foi congelado com hash e versionado em
  pedaços; a reprodução confere o hash e para se divergir, e recoletar por engano é recusado.
- **A premissa central estava errada como escrita.** O plano supunha que ordenar por valor
  privilegia quem paga. Medido com o mesmo método, o valor absoluto também discrimina — menos que
  a carga. A conclusão foi reescrita com as três medidas lado a lado.
