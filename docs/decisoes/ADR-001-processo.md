# ADR-001 — Processo de desenvolvimento

**Status:** aceito · **Data:** 01/09/2026

## Contexto

Projeto individual de análise de dados, com entregáveis fixos e prazo elástico. O risco dominante
não é o requisito — ele está escrito e não muda — e sim **o dado**: fontes públicas com esquema
variável entre safras, chaves que se repetem, e desfecho dependente de tempo.

## Decisão

**Iterativo e incremental, com portões de fase.** Fases do Processo Unificado reduzido; conteúdo
das iterações organizado pelas etapas do CRISP-DM; estrutura de repositório no padrão consagrado
para projetos de dados; camadas de dado em refinamento progressivo; revisão formal antes de cada
avanço, herdada da prática de portões da cascata.

## Alternativas consideradas

**Cascata com portões** foi a alternativa séria, e o motivo de recusá-la é específico: ela pressupõe
requisito estável e pouca descoberta, e **neste projeto o risco está no dado**. Um processo que só
confronta o dado depois de planejar tudo descobre tarde. Dela vieram os portões.

**CRISP-DM** sozinho não diz nada sobre artefatos de engenharia, estrutura de repositório ou critério
objetivo de conclusão de fase — entrou como organização do conteúdo de cada iteração, não como
processo. **KDD** e **SEMMA** foram descartados por serem, respectivamente, superado no mesmo terreno
e centrado em modelagem, começando na amostragem quando aqui o entendimento do negócio é o núcleo.
As convenções de estrutura de projeto de dados e a arquitetura em camadas entraram como padrão de
pastas e de refinamento, não como ciclo de vida.

## Consequências

**Boas:** cada iteração termina em resultado visível, o que permite parar a qualquer momento com
algo apresentável; a descoberta no dado não obriga a replanejar tudo; os portões dão critério
objetivo de avanço.

**Ruins, e assumidas:** há custo de processo, e ele foi orçado em linha própria. Para que não vire
cerimônia valem duas regras: **toda revisão produz documento escrito, ou não aconteceu**, e
**nenhum artefato de processo custa mais que o trabalho que organiza**.

**Descartado deliberadamente:** processo ágil. As técnicas são adotadas — definição de pronto,
delimitação de tempo, integração contínua, retrospectiva escrita —, o processo não: com um único
executor, cerimônia de coordenação não coordena nada.
