# Dissertação — o problema e por que dados resolvem parte dele

## O problema

Quando o beneficiário de um plano de saúde é atendido na rede pública num procedimento que o
plano cobre, a lei obriga a operadora a ressarcir o SUS (Lei 9.656/1998, art. 32). A ANS
identifica esses atendimentos, notifica a operadora, julga as contestações e emite uma guia de
recolhimento (GRU) que consolida vários atendimentos. O dinheiro recolhido volta para o Fundo
Nacional de Saúde.

Desde 2001 foram emitidas **148.468** guias, somando **R$ 12,98 bilhões** cobrados — e menos da
metade foi paga: **R$ 6,06 bilhões** (`relatorios/tabelas/reconciliacao.csv`). O resto está
parcelado, pendente, suspenso por decisão judicial ou inscrito em dívida ativa. A inscrição em
dívida ativa é o ponto em que a cobrança administrativa se esgota.

A pergunta deste projeto é prática: **o que, no que se observa de uma operadora, antecipa que a
cobrança vai terminar em dívida ativa?** Quem prioriza a cobrança precisa de um critério, e os
dois mais à mão são o valor da dívida e o tamanho da operadora.

## Por que isso importa

**É dinheiro da saúde pública.** O que não é ressarcido é custo de atendimento que o SUS absorveu
no lugar de um plano privado. Só nas competências de 2015 a 2019, entre as operadoras com
demonstração contábil, foram cobrados R$ 3,70 bilhões, e R$ 1,08 bilhão ficou em aberto — sem
pagamento e sem parcelamento (`relatorios/tabelas/ordenacoes-da-fila.csv`).

**A cobrança é lenta, então a ordem importa.** A guia sai anos depois do atendimento, e a
inscrição em dívida ativa vem depois ainda. Quando o desfecho aparece, a janela para agir já
passou. Um critério que antecipe o risco vale mais quanto mais cedo puder ser aplicado.

**Os critérios intuitivos não são equivalentes, e um deles não funciona.** Medidos pelo mesmo
método, no mesmo painel: entre o quinto de maior e o de menor **carga** — dívida do ano dividida
pela receita do ano —, a inscrição em dívida ativa muda **5,70 vezes**; pelo **valor absoluto** da
dívida, 2,68 vezes; pelo **porte** da operadora, 1,05 vez, o que não se distingue de nada. Tamanho
não informa sobre o risco; valor informa pouco; a relação entre os dois informa mais.

O volume em jogo: **10.507.502 linhas de atendimento** de 1.739 operadoras, entre 2001 e 2025, e
**29,9 milhões de lançamentos contábeis** de 1.580 operadoras, entre 2015 e 2025.

## Como a análise de dados ajuda

O problema não se resolve com mais cobrança, e sim com melhor priorização — e priorização exige
uma medida que se possa conferir. O que a análise entrega aqui:

1. **Uma medida com definição verificável.** carga(operadora, ano) = valor cobrado no ano ÷ receita
   da operadora no mesmo ano, com a conta contábil usada registrada observação a observação e o
   fallback declarado para quando a conta preferida não existe.
2. **Um valor que só existe depois de tratar o dado.** O valor da guia se repete em cada linha de
   atendimento; somado sem cuidado, dá 2.044,8 vezes o valor certo. A soma deduplicada fecha com o
   total oficial da ANS em −0,02%.
3. **Incerteza declarada.** O intervalo de 95% vem de reamostragem que sorteia operadoras
   inteiras, porque a mesma operadora aparece em até cinco anos do painel; sortear linhas soltas
   daria um intervalo estreito demais.
4. **O achado atacado antes de ser aceito.** Cinco ataques: o critério rival (valor absoluto),
   a decomposição do numerador, o viés de quem sai do mercado, a insolvência geral e a
   judicialização. O achado sobrevive a todos, menor do que entrou — de 5,70 para 3,64 vezes entre
   as operadoras que permanecem.
5. **Duas respostas em vez de uma.** Em casos, a carga é o melhor critério. Em dinheiro, o valor
   continua mandando: o quinto de maiores cobranças tem 81,8% do valor cobrado. A recomendação que
   sai dos dados é combinar os dois — o que a intuição sozinha não daria.

## O que os dados não permitem afirmar

A carga é dívida sobre receita, e receita cai quando a operadora vai mal: a medida mostra
ordenação, não causa. Ela é também retrospectiva — usa todas as guias de uma competência,
inclusive as emitidas anos depois —, e a versão que se poderia calcular na data da decisão não foi
medida. Não vale em Cooperativa Médica, que é 40,8% do painel. E existe uma variável que nenhuma
base pública permite testar: o quanto a carteira de cada operadora recorre ao SUS. Essas
fronteiras estão em [`05-relatorio-de-insights.md`](05-relatorio-de-insights.md#limitações), com
os números de cada uma.
