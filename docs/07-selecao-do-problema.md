# Como o problema e a fonte foram escolhidos

Escolher a base é parte da análise, não um passo anterior a ela. Este documento registra o
critério, os candidatos, as perguntas que os eliminaram e o porquê do escolhido — porque uma
escolha sem critério registrado é indistinguível de sorte.

---

## 1. O critério, fixado antes de olhar os dados

A rubrica foi escrita **antes** de qualquer medição, e os pesos não mudaram depois:

| Critério | Peso | O que mede |
|---|---:|---|
| Sobrevivência do achado à refutação | 30% | O achado resiste quando se tenta destruí-lo? |
| Valor de negócio | 25% | Há decisão com dono nomeável e valor estimável? |
| Custo de execução medido | 20% | Horas reais até o achado — probabilidade de concluir |
| Qualidade do dado encontrada | 15% | O que o dado real entrega, contra o que o catálogo promete |
| Legibilidade | 10% | Explica-se em três minutos, sem diagrama de arquitetura? |

Fixar o critério antes é o que impede o vício mais comum desta etapa: ver o resultado e depois
escolher a régua que o favorece.

**Por que essa hierarquia de pesos, e não pesos iguais.** Sobrevivência à refutação pesa o dobro de
qualidade do dado e o triplo de legibilidade porque é o critério mais difícil de simular depois do
fato — um achado pode parecer bem lido e bem documentado e ainda assim não resistir a um ataque
sério, e é exatamente esse risco que o processo deste projeto trata como o mais caro (a I4 existe
para atacar o próprio achado antes de publicá-lo). Valor de negócio vem em segundo porque uma trilha
tecnicamente impecável sem decisão acionável no fim não gera nada além de um exercício. Custo de
execução pesa mais que qualidade do dado porque o orçamento do projeto é finito e medido em horas
reais, não estimadas — uma trilha com dado melhor mas custo inviável não termina. Legibilidade vem
por último, com o menor peso, porque é a mais fácil de corrigir depois de ter o achado certo — o
inverso não é verdade.

## 2. Os candidatos

De uma lista mais longa de bases públicas brasileiras, três chegaram à comparação por evidência:

| Trilha | Problema proposto | Fonte |
|---|---|---|
| **Contratação pública** | Prever a baixa de fornecedor do setor público a partir do comportamento contratual | Portal Nacional de Contratações Públicas + base CNPJ da Receita |
| **Reclamação de consumidor** | O que prediz a resolução de uma reclamação | Plataforma federal de reclamações |
| **Ressarcimento ao SUS** | Prever a inadimplência de operadora de saúde na dívida de ressarcimento | Dados abertos da ANS |

## 3. Os portões, e o que cada um matou

Cada rodada teve **uma pergunta eliminatória declarada antes da medição**, com critério numérico.
Trilha que não respondesse seria encerrada.

| Rodada | Pergunta | O que se aprendeu |
|---|---|---|
| **Viabilidade** | O dado existe, abre, e tem as colunas que o projeto pressupõe? | As três passaram, mas **duas mudaram de escopo**: uma perdeu a hipótese central, porque as colunas de data que ela exigia não existem na fonte viva |
| **Tamanho do alvo** | Há eventos suficientes para sustentar a análise? | Todas passaram. Na trilha da ANS o alvo mostrou-se **uma ordem de grandeza maior** do que o catálogo sugeria |
| **O que o dado diz** | O padrão se sustenta na série inteira? | Na trilha do consumidor, os limites sem suposição mostraram que **a ordem entre segmentos não é identificável** — teto da fonte, não da análise |
| **Refutação** | O achado sobrevive ao ataque? | Os dois finalistas saíram **feridos**, e é isso que dá confiança no vencedor |

**A trilha do consumidor foi encerrada** por teto estrutural: sem identificador de reclamação nem
de empresa, é fonte única; e o achado mais forte dependia de um denominador que a base não possui.
Era a de menor custo — e ainda assim foi encerrada, porque o limite era da fonte.

## 4. O que decidiu

**Sobrevivência do achado**, que é o critério de maior peso. Na trilha vencedora o achado manteve
**dois terços da magnitude** depois de um ataque sério, é positivo em todos os estratos testados sem
inversão de sinal, e a variável omitida mais provável foi testada e descartada. Na trilha
concorrente o achado perdeu **três quartos** da magnitude quando comparado à população geral — a
maior parte do que parecia efeito era demografia empresarial brasileira.

Pesou também o **custo medido**: a trilha escolhida custou cerca de **2,5 vezes menos** horas até o
achado, e custo aqui não é conforto — é probabilidade de terminar.

**O argumento contrário, registrado porque não foi refutado:** a trilha vencedora transfere
*narrativa*, e a concorrente transfere *artefato* — uma tabela chaveada por CNPJ sobre dezenas de
milhões de estabelecimentos vale mais como peça reutilizável. Isso não inverteu a escolha, mas
definiu duas obrigações do entregável: **demonstrar** a transposição para carteira privada em vez de
afirmá-la, e **documentar o volume processado** em vez de escondê-lo atrás da tabela final.

## 5. O que essa etapa custou, e o que comprou

Custou algumas horas de medição antes de qualquer construção. Comprou três coisas que a intuição
não daria:

1. **Duas hipóteses centrais caíram por medição, não por opinião** — uma por coluna inexistente,
   outra porque o preditor óbvio se revelou ruído.
2. **A ordem inicial dos candidatos mudou.** O favorito por catálogo não foi o eleito.
3. **O custo real ficou conhecido antes do compromisso**, e ele divergiu das estimativas em fator de
   três a quatro — sempre para menos, mas com a ordem relativa preservada.

> A lição que fica, e vale para qualquer projeto de dados: **catálogo não é dado**. As três trilhas
> mudaram materialmente quando bytes reais foram tocados. Uma decisão tomada sobre descrições de
> dataset teria sido errada nos três casos.

## 6. A linha de base preliminar, para confronto na I3

A hipótese deste projeto — carga, não porte, prediz o não pagamento — não nasceu na construção:
nasceu nesta etapa de seleção, com uma medição preliminar sobre a janela 2015–2019. Registro aqui,
**antes** de qualquer portão que dependa dela, porque a I3 (G4) confronta o número recomputado do
zero contra este e publica a divergência ([`ADR-004`](decisoes/ADR-004-metrica-de-carga.md)).

| Quantidade | Valor preliminar | Onde foi medido |
|---|---:|---|
| Inscrição em dívida ativa — quintil de maior carga | 35,8% | medição preliminar da fase de seleção |
| Inscrição em dívida ativa — quintil de menor carga | 6,3% | idem |
| Gradiente entre quintis extremos, coorte inteira | 5,67× | idem |
| Gradiente entre quintis extremos, restrito a operadoras ativas | 3,73× | idem |
| Reconciliação do cobrado contra o total oficial da ANS | −0,02% | idem |

**Isto não é o resultado do projeto — é o número que o projeto tenta reproduzir ou refutar.** A
métrica é reconstruída do zero a partir do instantâneo congelado na I1, com o pipeline de produção,
e pode divergir: safra de dado diferente, tratamento de encoding diferente, e o próprio ataque da
I4 podem mudar o número. Confiar cegamente na medição preliminar sem reconstruí-la tornaria o
projeto uma reencenação de resultado conhecido; reconstruí-la e poder derrubá-la é o que sustenta
a afirmação de que o achado é do projeto, não da exploração.
