# ADR-007 — Definição do desfecho

**Status:** aceito · **Data:** 01/09/2026

> Companheiro obrigatório do [`ADR-004`](ADR-004-metrica-de-carga.md). Uma versão anterior do plano
> especificava o denominador da métrica em detalhe e **deixava "não pagamento" indefinido** — o que é
> o erro mais fácil de cometer e o mais caro, porque desloca a atenção do que se está medindo para o
> como se está medindo.

## Contexto

"A operadora não pagou" parece uma afirmação simples e não é. Uma cobrança pode estar paga
integralmente, paga em parte, parcelada, suspensa por decisão judicial, inscrita em dívida ativa, ou
simplesmente **ainda sem desfecho** porque é recente. Tratar todos os não-pagos como a mesma coisa
mistura insolvência com litígio e com o calendário.

## Decisão

### Desfecho principal — inscrição em dívida ativa

Binário, por operadora-ano: **houve ao menos uma cobrança do ano inscrita em dívida ativa**.

Escolhido porque é **terminal e administrativamente registrado**: não depende de interpretação, é o
ponto em que o credor desiste da via administrativa, e é exatamente o evento que a decisão de negócio
pretende antecipar.

### Desfechos secundários, publicados ao lado

| Desfecho | Definição | Para que serve |
|---|---|---|
| **Pagou integralmente** | todas as cobranças do ano com pagamento registrado | Leitura otimista, e a mais legível para quem não é da área |
| **Adimplência em valor** | valor pago ÷ valor cobrado no ano | Contínua; revela a massa intermediária que o binário esconde |

### A composição que precisa ser aberta antes do uso

O desfecho é construído a partir de códigos de estado, e **código de estado agregado esconde
histórias diferentes**. Antes de o desfecho ser usado, publica-se a sua composição **por faixa de
carga**, com estes três estados nomeados:

1. **Suspensão judicial** — não pagar por liminar não é insolvência. Entra no numerador da carga
   (é exposição), é **marcada**, e **o efeito de excluí-la é medido e registrado em ata** (foi
   feito na I4, ata do G5) — exigência de portão, não intenção. Na medição preliminar da fase de seleção ela foi um dos
   fatores mais fortes, e confundi-la com inadimplência faria a métrica medir litigiosidade.
2. **Parcelamento** — é acordo, não calote; muda o desfecho de "não pagou" para "renegociou".
3. **Pendente sem desfecho** — a cobrança ainda não maturou.

### Maturação — a armadilha do calendário

A inscrição em dívida ativa leva tempo. Nas competências recentes ela tende a zero **não porque as
operadoras passaram a pagar, mas porque ainda não houve tempo de inscrever**. Consequência: o
desfecho principal só é usado em coortes com tempo decorrido suficiente, e a janela usada é
declarada. Ler a queda recente como melhora de comportamento seria confundir o relógio com o
resultado.

## O que **não** é desfecho

- **Valor parcelado como grandeza monetária.** Diverge do total oficial por definição — o oficial é a
  parcela, o dado bruto traz o valor integral da cobrança marcada. Vale como sinalizador binário,
  nunca como cifra.
- **Valor inscrito em dívida ativa como grandeza monetária.** O oficial é valor atualizado com juros
  e multa; o bruto é valor original. Mesma regra: binário sim, cifra não.

## Consequências

O desfecho principal é conservador — exige o evento terminal — e por isso a taxa é menor do que
qualquer definição frouxa produziria. É o preço de um alvo que não se pode contestar.

E fica registrada a razão de abrir a composição antes de usar: na fase de seleção, uma trilha
descobriu que seu alvo binário misturava **empresas que fecharam com empresas que foram compradas**,
em proporção que crescia com a idade — um defeito invisível a qualquer verificação de integridade,
que só aparece quando se abre o submotivo. Esta é a aplicação daquela lição.

## Nota de 04/12/2026 — parcelamento quitado e a leitura em valor

Na base, a guia com parcelamento deferido ou quitado fica com situação "Parcelado" e **sem data de
pagamento**. Pela definição acima ela não conta como paga — e, só no painel 2015–2019, isso é quase
um quinto do valor cobrado. Para a leitura em valor publicam-se, por isso, duas medidas lado a lado
(`relatorios/tabelas/ordenacoes-da-fila.csv`):

- **valor em aberto** = cobrado − pago − parcelado (deferido ou quitado). É a leitura coerente com
  o índice de efetivo pagamento da própria ANS, que conta o parcelado como adimplido, e é a usada
  nas conclusões;
- **valor sem pagamento registrado** = cobrado − pago, o complemento da adimplência em valor
  definida acima, que trata todo parcelamento como não pago.

O desfecho principal (inscrição em dívida ativa, por presença) não muda.
