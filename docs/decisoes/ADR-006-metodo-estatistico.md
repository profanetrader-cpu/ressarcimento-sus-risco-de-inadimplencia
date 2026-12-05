# ADR-006 — Como a incerteza é declarada

**Status:** aceito · **Data:** 01/09/2026

## Contexto

O painel tem milhares de observações e as fontes brutas, milhões. Nessa escala **qualquer diferença
é estatisticamente significativa**, e o valor-p deixa de informar: ele mede se a diferença é
distinguível de zero, quando a pergunta é se ela é **grande o bastante para mudar uma decisão**.

Há um segundo problema, e ele é mais sério que o primeiro. **As observações não são independentes:**
a mesma operadora aparece em até cinco anos do painel. Qualquer método que suponha independência
subestima a incerteza — e produziria um intervalo mais estreito do que o dado permite.

## Decisão

Todo efeito publicado vem com três coisas, e nenhuma delas é valor-p.

1. **A magnitude, na unidade da decisão.** Diferença em pontos percentuais entre faixas, e a razão
   entre extremos. É o que o dono da decisão usa.

2. **Intervalo de confiança de 95% por *bootstrap* com reamostragem agrupada na operadora.**
   Reamostram-se **operadoras inteiras**, com todos os seus anos, e não observações soltas — é o que
   respeita a dependência dentro da operadora. Número de réplicas declarado junto do resultado.
   Este é o método padrão do projeto, inclusive para a **razão entre extremos**, que não é uma
   proporção e para a qual fórmulas de proporção não valem.

   *Exceção declarada:* para uma proporção de célula única em que cada unidade aparece uma só vez,
   usa-se o intervalo de Wilson, que se comporta bem em taxas próximas de zero. Fora desse caso, não.

   **Os cortes de quintil são recalculados dentro de cada réplica**, e não fixados na amostra
   completa. Fixá-los trataria como conhecida uma quantidade que também é estimada, e produziria um
   intervalo estreito demais. A consequência é um intervalo mais largo, e ele é o honesto.

3. **Razão observado/ruído.** A dispersão observada entre as células dividida pela dispersão que o
   próprio tamanho de cada célula produziria por acaso — responde diretamente "isto é sinal ou é o
   tamanho da amostra falando". Ao lado, **η²**, a fração da variância do desfecho atribuível ao
   fator, para pôr fatores concorrentes na mesma escala.

**Regra de célula pequena:** faixas abaixo do mínimo declarado em `config/parametros.yml` saem do
cálculo de dispersão, e a massa descartada é reportada.

## Alternativas consideradas

- **Teste de hipótese com valor-p.** Descartado pelos dois motivos acima, e porque induz leitura
  binária de um resultado que é de grau.
- **Intervalo de Wilson como método principal.** Descartado: supõe independência, que o painel viola.
  Mantido apenas no caso restrito acima.
- **Erro-padrão agrupado por fórmula fechada.** Seria mais barato que reamostragem, mas exige
  suposição de forma funcional que a razão entre extremos não satisfaz.

## Consequências

O intervalo fica mais largo do que o de um método ingênuo — e é essa a intenção: intervalo estreito
obtido por suposição errada é pior que nenhum. O custo computacional da reamostragem é irrelevante
nesta escala.

A comparação entre fatores passa a ser possível na mesma escala, que é o que permite responder se o
preditor proposto se distingue do preditor óbvio. **Qual dos dois prevalece é resultado da medição,
não desta decisão** — um registro de método que já anuncia o achado deixa de ser método.

## Notas de 04/12/2026

- **Réplica com faixa de base sem evento.** A razão é infinita, e entra no intervalo como tal; a
  primeira versão descartava a réplica, o que estreitaria o intervalo por cima. Nos estimandos
  publicados nenhuma réplica cai nesse caso (coluna `replicas_com_base_zero` da tabela de efeito);
  em estrato pequeno, cai.
- **Intervalo por estrato.** As razões por modalidade e por faixa de porte passaram a sair com o
  intervalo do mesmo bootstrap, reamostrando dentro do estrato. Sem ele não havia como dizer se um
  efeito menor num estrato se distingue de efeito nenhum.
- **A exceção de Wilson não foi usada.** Nenhuma taxa publicada é de célula única com unidades
  independentes; todas vêm do painel operadora-ano.
- **Leitura da razão observado/ruído.** O ruído do denominador é binomial e supõe observações
  independentes — a mesma suposição que este ADR recusa para o intervalo. A razão serve para
  **comparar fatores entre si** no mesmo painel, que é o uso que os critérios de fracasso fazem
  dela; não deve ser lida contra o valor 1 como se fosse um teste. Para a pergunta "discrimina ou
  não", valem o intervalo da razão entre quintis e a AUC (`ordenacoes-resumo.csv`).
