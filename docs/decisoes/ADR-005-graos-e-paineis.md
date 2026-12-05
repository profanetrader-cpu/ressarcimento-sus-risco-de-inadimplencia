# ADR-005 — Grãos e painéis

**Status:** aceito · **Data:** 01/09/2026

## Contexto

O projeto tem **duas perguntas com horizontes diferentes**, e elas não cabem na mesma tabela:

1. *O que prediz o não pagamento?* — exige desfecho **observado**, portanto coorte antiga o
   bastante para ter maturado.
2. *O achado vale no regime de cobrança atual?* — exige série que atravesse a mudança de regime.

Havia a tentação de usar um painel só. Ela precisa ser recusada explicitamente: as duas populações
não são a mesma, e misturá-las produziria um número que não responde a nenhuma das perguntas.

## Decisão

**Dois painéis, com contratos de esquema separados e pastas separadas.**

| | `painel-maduro` | `painel-fluxo` |
|---|---|---|
| **Pergunta** | O que prediz o não pagamento | O efeito atravessa a mudança de regime |
| **Grão** | operadora × ano de competência | operadora × ano |
| **Fonte do alvo** | cobrança individual, com desfecho observado | índice de pagamento acumulado, **diferenciado entre competências** |
| **Cobertura de porte** | alta | menor, e declarada |
| **Janela** | **2015–2019**, fixada aqui: é a coorte com desfecho maturado, e é o que sustenta a afirmação de que a mesma operadora aparece em até cinco anos | de 2016 em diante, atravessando a mudança de regime |
| **Uso** | medir o efeito | testar validade externa |

**Regra dura:** nenhum número é calculado sobre a união dos dois. Toda tabela declara sobre qual
painel foi construída, e o dashboard idem.

## Consequências

Duplica o trabalho de contrato e de verificação — custo aceito, porque a alternativa é um número
ambíguo.

O painel de fluxo depende de uma série acumulada que apresenta **quebras de monotonicidade** —
impossíveis por definição num acumulado. O tratamento é definido na I1 e registrado; sem isso, a
diferenciação entre competências produz fluxos negativos espúrios.
