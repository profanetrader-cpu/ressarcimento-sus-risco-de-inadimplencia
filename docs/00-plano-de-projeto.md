# Plano de projeto — Ressarcimento ao SUS: carga de dívida e risco de inadimplência

**Versão 5.2 — 05/12/2026** (5.0 em 02/09/2026; 5.1 em 04/12/2026; as duas últimas acrescentam
as notas datadas abaixo e corrigem descrições de fonte e de estrutura — o plano em si não foi
reescrito). Autoria: Eliane Oliveira.
Decisões técnicas em [`decisoes/`](decisoes/) · requisitos e verificação em
[`01-requisitos-e-rastreabilidade.md`](01-requisitos-e-rastreabilidade.md) · siglas e termos em
[`10-glossario.md`](10-glossario.md).

---

## 1. Objetivo

A ANS cobra das operadoras de planos de saúde o custo dos atendimentos que seus beneficiários
fizeram na rede pública, por meio de uma **guia de recolhimento (GRU)** que consolida vários
atendimentos. Parte relevante dessa cobrança não é paga e termina inscrita em dívida ativa. A régua
que a intuição sugere — perseguir primeiro os maiores valores — privilegia as operadoras grandes,
que são justamente as que pagam.

> **Nota de 04/12/2026.** A frase acima é a premissa com que o projeto começou, e fica como
> estava. Medida, **não se confirmou como escrita**: ordenar por valor também discrimina (2,68×
> entre quintis extremos, contra 5,70× da carga), e as operadoras grandes não pagam mais que as
> pequenas. A hipótese abaixo — carga, não porte — sobreviveu; a decisão pretendida foi refinada
> para "carga junto do valor". Ver `05-relatorio-de-insights.md`.

**Pergunta.** O que, no comportamento observável de uma operadora, antecipa que ela não vai pagar?

**Hipótese.** Não é o porte; é a **carga** — quanto a dívida cobrada representa da receita da
operadora. Numerador, denominador, alinhamento temporal e população estão especificados em
[`ADR-004`](decisoes/ADR-004-metrica-de-carga.md); o desfecho, em
[`ADR-007`](decisoes/ADR-007-definicao-do-desfecho.md). Sem esses dois documentos, "carga" e "não
pagamento" seriam rótulos, não definições.

**Origem da hipótese, declarada.** Ela não nasceu aqui. A fase de **seleção do problema** comparou
fontes candidatas sob critério declarado antes de escolher esta, e produziu uma **medição
preliminar** que a sustenta. Este projeto a **reconstrói do zero** e pode refutá-la. A linha de base
preliminar é registrada em `07-selecao-do-problema.md` **na I1**, antes de qualquer portão que
dependa dela.

**Critérios de fracasso, fixados antes de medir.** A hipótese cai se qualquer um ocorrer:

- o gradiente de inadimplência entre os quintis extremos de carga ficar **abaixo de 2×**, ou o
  limite inferior do intervalo cair abaixo de **1,5×**;
- o porte apresentar razão observado/ruído igual ou superior à da carga;
- o efeito inverter de sinal em qualquer estrato acima da massa mínima de `config/parametros.yml`.

**Origem dos limiares**, porque limiar sem origem é número escolhido depois: uma fila de cobrança só
compensa reordenar se o topo tiver risco de pelo menos **o dobro** do da base — abaixo disso o ganho
não paga o custo de mudar o processo. O 1,5× no limite inferior impede declarar vitória com um efeito
que o próprio intervalo admite ser fraco. Os dois ficam em `config/parametros.yml`.

Se cair, o relatório diz que caiu e explica o quê: a entrega não depende de a hipótese se confirmar.

**Dois números, duas perguntas — e nenhum é estimativa causal.** O gradiente sobre a coorte histórica
inteira e o gradiente restrito a operadoras que permanecem ativas **não são uma estimativa e sua
correção**: são estimandos diferentes. O primeiro descreve a associação na população que existiu. O
segundo descreve a discriminação que a régua entrega ao ser aplicada a uma carteira ativa — que é o
uso operacional —, mas **condiciona em permanecer ativa, que é posterior ao desfecho e possivelmente
consequência dele**. Condicionar em variável posterior ao desfecho não corrige viés de seleção:
introduz outro. Por isso os dois são publicados, rotulados pela pergunta que respondem, e o critério
de fracasso é avaliado **nos dois**.

**Decisão pretendida.** Reordenar a priorização de cobrança por carga relativa em vez de valor
absoluto. **Unidade de análise:** operadora × ano de competência, em **dois painéis distintos**
([`ADR-005`](decisoes/ADR-005-graos-e-paineis.md)).

---

## 2. Fontes

Todas públicas, todas da ANS, nenhuma com dado de beneficiário. O cadastro de operadoras, como a
ANS o publica, traz endereço, contato e nome do representante legal de cada operadora — colunas
que o projeto não usa e não leva para as camadas processadas. Volume e período confirmados no
congelamento da I1 e registrados em `dados/brutos/MANIFESTO.md`.

| Fonte | O que traz | Grão | Período | Ordem de volume |
|---|---|---|---|---|
| **Ressarcimento ao SUS** (Dados Abertos) | atendimentos cobrados, guia de cobrança, pagamento, parcelamento, inscrição em dívida ativa, suspensão judicial | linha de atendimento | 2001–2025, um arquivo por ano | ~10,5 milhões de linhas |
| **DIOPS** — demonstrações contábeis trimestrais | receita de contraprestações e demais contas, por operadora | operadora × trimestre × conta | 2015–2025 | 43 arquivos trimestrais, ~29,9 milhões de lançamentos |
| **IEP** — Índice de Efetivo Pagamento | cobrado, pago e parcelado **acumulados** por operadora | operadora × competência | 2014-07 a 2026-07 | 141 competências em 85 arquivos |
| **Cadastro de operadoras** (ativas e canceladas) | razão social, modalidade, UF, data de cancelamento | operadora | atual | milhares de linhas |

## 3. Escopo

**Dentro:** coleta e congelamento; pipeline reprodutível até os painéis; construção da métrica e
medição do efeito; robustez (estratificação, variável omitida, viés de seleção); relatório de
insights; dashboard; documentação de reprodutibilidade e decisões.

**Fora, declarado:**

| Fora | Motivo |
|---|---|
| Modelo preditivo em produção | A decisão é de ordenação de fila; métrica auditável vence escore opaco perante quem vai usá-la |
| Identificação de operadora | Restrição permanente. O trabalho vai assinado |
| Dados de beneficiário | Nenhum dado pessoal é tocado |
| Rastreamento de operadora entre registros | Encadear por nome introduz mais erro do que corrige ([ADR-004](decisoes/ADR-004-metrica-de-carga.md)) |
| Atualização contínua | O snapshot é congelado de propósito |

---

## 4. Processo

**Iterativo e incremental, com portões.** Fases do Processo Unificado reduzido; conteúdo das
iterações pelas etapas do CRISP-DM; camadas de dado em refinamento progressivo; revisão formal antes
de cada avanço. A comparação com os demais candidatos está em
[`ADR-001`](decisoes/ADR-001-processo.md). O motivo em uma frase: **o risco deste projeto está no
dado, não no requisito**, e processo que só confronta o dado no fim descobre tarde.

Duas regras contra a cerimônia: **toda revisão produz documento escrito, ou não aconteceu**; **toda
iteração termina em resultado visível**.

**Quem revisa.** Projeto individual. A verificação de dado e de código é feita por **checklist
escrito**, não por par — e isso está declarado em vez de disfarçado de revisão. A verificação de
narrativa exige **um leitor externo**: uma pessoa não técnica lê o README e o relatório antes do G6,
e sua incompreensão é registrada como defeito.

---

## 5. Iterações e portões

Cada iteração declara resultado visível e critérios objetivos. Ata em `docs/revisoes/`, criada na I0.

### I0 — Fundação · *5 h* · **G1**

Estrutura, contêiner, `Makefile`, configuração externalizada, contratos de esquema, esqueleto de
verificação e `logs/`. Fatia mínima sobre `dados/brutos/amostra/` — uma competência, **fora do
congelamento**, descartável.

**Visível:** uma figura gerada do dado à imagem, mais **um relatório de teste de ambiente**.
**G1:** de clone limpo, um comando reconstrói a figura; nenhum caminho absoluto; a verificação
**falha alto** com dado inválido de propósito; reexecução não refaz trabalho concluído; `logs/`
registra versões, hashes de entrada e saída, semente e duração; **`container/executar.sh` impede
duas execuções simultâneas sobre a mesma pasta** — o rótulo SELinux do volume é reescrito pelo
segundo contêiner e o primeiro perde acesso no meio da execução; **o teste de ambiente roda e grava
relatório** ([`ADR-008`](decisoes/ADR-008-teste-de-ambiente.md)), com pelo menos uma máquina
registrada.

### I1 — Coleta, congelamento e conformação · *9 h* · **G2**

Coleta das quatro fontes; congelamento; conformação de tipos, encoding e chaves; **deduplicação pela
chave da cobrança**; perfil de qualidade por coluna; dicionário de dados; `07-selecao-do-problema.md`
como registro da linha de base preliminar.

**Visível:** figura da reconciliação — medido contra oficial, por ano.

> **Nota de 05/12/2026.** O resultado visível da I1 saiu como **tabela**, não como figura por ano.
> A referência oficial (`PDA_Cobranca_e_Arrecadacao_SUS`) tem uma linha só — o acumulado até a
> competência 2026/07 —, sem abertura por ano. `relatorios/tabelas/reconciliacao.csv` traz a soma
> própria contra esse acumulado: cobrado −0,0203%, pago −0,0112%.

**G2:**

- `MANIFESTO.md` completo e snapshot publicado conforme [`ADR-003`](decisoes/ADR-003-congelamento-do-snapshot.md).
- **CRC-32 por membro** contra o diretório central; **tipo e método de compressão do membro
  validados**; **`0xFFFFFFFF` tratado como marcador de ZIP64**, nunca como tamanho.
- **Download em série, resumível, com tamanho exato como critério de parada**; antes de atribuir
  lentidão à fonte, a banda é medida contra um host neutro.
- **Header de todos os arquivos da série varrido** — não das pontas: uma safra fora do padrão no meio
  da série é invisível a quem compara o primeiro com o último.
- **Nenhum CSV é lido por ferramenta de texto simples**; sempre analisador de CSV real.
- Encoding decodificado com **queda declarada em tempo de execução**, com o ponto da troca no log.
- **Deduplicação pela chave da cobrança concluída** — pré-requisito de tudo que soma valor.
- **Reconciliação acumulada** do cobrado e do pago contra o total publicado pela ANS, com a diferença
  registrada, inclusive se não fechar.
- **Tabela de volume por fonte publicada**: linhas, arquivos, período e safras de esquema.
- **A parcela do valor cobrado que excede a soma dos atendimentos que a compõe é declarada com
  destaque**, como pendência conhecida e não explicada.
- Tratamento das **quebras de monotonicidade** da série acumulada definido e registrado.

### I2 — Integração e painéis · *8 h* · **G3**

Junções com cobertura mínima em `config/parametros.yml`; construção dos **dois painéis** de
`ADR-005`, cada um com contrato próprio.

**Visível:** tabela do gradiente preliminar por faixa, ainda sem robustez — produzida **depois** da
tabela de composição do desfecho, que é pré-requisito interno da própria iteração.
**G3:** contratos satisfeitos nos dois painéis; cobertura de cada junção medida e acima do limiar, ou
justificada; nenhuma junção com lado vazio tolerada; **a composição do desfecho é publicada por faixa
de carga antes de o desfecho ser usado — suspensão judicial, parcelamento e pendente sem desfecho,
nomeadamente** ([`ADR-007`](decisoes/ADR-007-definicao-do-desfecho.md)); **nenhum número calculado
sobre a união dos painéis**; notebooks executados pelo `Makefile`.

### I3 — Métrica e efeito · *9 h* · **G4**

Métrica conforme `ADR-004`; efeito com incerteza; comparação com o porte na mesma escala;
estratificação por modalidade, UF e faixa de porte; **recorte de operadoras que permanecem ativas**.

**Visível:** o gradiente com intervalo, e o porte ao lado, no mesmo gráfico.
**G4:** os **dois estimandos da §1 são publicados lado a lado, cada um rotulado pela pergunta que
responde**, e nenhum apresentado como estimativa causal — o restrito a operadoras ativas é o de uso
operacional, e traz a ressalva de que condiciona em variável posterior ao desfecho; **a data em que
cada covariável publicada foi medida aparece ao lado dela**; incerteza pelo
método de [`ADR-006`](decisoes/ADR-006-metodo-estatistico.md); nenhuma agregação monetária sem mediana
e percentil 99 ao lado; **cada número é confrontado com a linha de base preliminar registrada na I1, e
a divergência é registrada** — é confronto com linha de base, não verificação independente, e está
declarado como tal; **nenhum número sobre a união dos painéis**; verificação de código executada;
**os critérios de fracasso da §1 são avaliados e o veredito registrado**.

### I4 — Robustez e narrativa · *8 h* · **G5**

Ataque ao próprio achado: decomposição do numerador, teste de viés de seleção, busca de variável
omitida. Redação do relatório de insights e da dissertação.

**Visível:** o achado antes e depois do ataque, lado a lado.
**Tarefa de calendário:** recrutar o leitor externo não técnico que fará a verificação de narrativa
no G6. Sem pessoa nomeada até o fim desta iteração, a verificação não existe e o G6 não passa.
**G5:** cada ataque executado e relatado, **inclusive quando o achado sai ferido**; efeito de seleção
publicado **como faixa**, com o que cada extremo pressupõe; **a variável omitida que permanece aberta
é nomeada**; a **transposição para carteira privada está escrita e defendida com caso concreto**; a
tabela de volume aparece no relatório; seção própria de limitações; **verificação textual de que
nenhuma operadora é nomeada** — feita aqui, e não só no portão final, porque é aqui que o texto nasce.

### I5 — Publicação · *9 h* · **G6**

Tabelas de publicação, dashboard, README, dissertação, autorização e revisão final.

**Visível:** o painel publicado.
**G6:** requisitos rastreados e verificados; o dashboard responde à pergunta declarada e **exibe o
limite de escopo** — a **modalidade de operadora** em que a régua não discrimina, que responde por
parcela substancial do painel e onde o efeito fica no nível do ruído; **README entrega o essencial em 60
segundos, verificado com leitor externo**; reprodução completa em máquina limpa registrada; duas
execuções produzem os mesmos números; nenhuma operadora nomeada; nenhum documento pessoal.

### Documentos, por iteração

| Documento | Produzido em |
|---|---|
| `03-fontes-e-coleta.md`, `07-selecao-do-problema.md` | I1 |
| `04-analise-exploratoria.md` | I2 |
| `02-dissertacao.md`, `05-relatorio-de-insights.md` | I4 |
| `README.md`, `06-dashboard.md`, `09-reprodutibilidade.md` | I5 |
| `08-desafios-tecnicos.md` | **incremental** — cada iteração acrescenta o que resolveu |

---

## 6. Estrutura do repositório

**Dado bruto é imutável · cada camada tem contrato · camada processada não é versionada; tabela e
figura de resultado, sim** — são pequenas, são para onde os documentos apontam, e é contra elas
que uma reprodução se confere.

```
.
├── README.md · tarefa · Makefile · AUTORIZACAO.md
├── container/          Containerfile, requisitos.txt, executar.sh (trava de execução única)
├── config/             fontes.yml · parametros.yml · esquemas/ (por FONTE × SAFRA e por camada)
├── dados/
│   ├── brutos/         cópia de trabalho do bruto, não versionada, IMUTÁVEL após o congelamento · MANIFESTO.md (versionado)
│   │   └── amostra/    fatia da I0, fora do congelamento, descartável
│   ├── instantaneo/    o bruto congelado, versionado (fatiado onde passa de 100 MiB) · indice.json
│   ├── processados/
│   │   ├── 1-conformado/   tipos, encoding, chaves, deduplicação; sem regra de negócio
│   │   ├── 2-integrado/    junções, com cobertura declarada
│   │   ├── 3-analitico/    painel-maduro/ · painel-fluxo/
│   │   └── 4-publicacao/   tabelas do dashboard, DERIVADAS de relatorios/tabelas
│   └── catalogo/       dicionario-de-dados.md · linhagem.md
├── src/                comum/ · coleta/ · qualidade/ · transformacao/ · analise/
├── notebooks/          narrativa executável; sem lógica de negócio
├── verificacao/        unidade/ · dados/ · ambiente/ (teste de contêiner multimáquina)
├── logs/               um registro por execução
├── docs/               00..10 · decisoes/ · revisoes/
├── relatorios/         figuras/ · tabelas/ (ORIGEM ÚNICA de todo número de resultado)
│                       · ambiente/ (relatórios de teste de contêiner, um por execução)
└── painel/             esquema.md (conector, tabelas e definição do painel montado) · capturas/
```

---

## 7. Convenções e qualidade

- **Nenhum caminho absoluto**; tudo vem de `config/`.
- **Idempotência:** cada alvo declara entradas e saídas e é pulado quando a saída está atualizada.
  Cada etapa grava antes de a seguinte começar — reexecução parcial é o padrão.
- **Determinismo:** semente fixa e declarada.
- **Todo alvo do `Makefile` delega a `container/executar.sh`**; nada roda no hospedeiro.
- **Origem única do número:** todo **número de resultado** vem de `relatorios/tabelas/`, e
  `4-publicacao/` é derivada dessas por código. *Exceção declarada:* cifras de contexto herdadas da
  fase de seleção aparecem **rotuladas como tal**, com a fonte citada — nunca misturadas a resultado.

| Camada de defesa | Portões |
|---|---|
| Contrato de esquema por fonte × safra | G2, G3 |
| Asserção que falha alto (junção vazia, contagem, domínio) | G2, G3 |
| Integridade na origem (CRC por membro, tipo do membro, ZIP64) | G2 |
| Reconciliação contra total oficial, com diferença registrada | G2, G4 |
| Confronto com a linha de base preliminar | G4 |
| Reprodução em máquina limpa | G1, G6 |

**Pronto** (toda iteração): roda pelo `Makefile` de clone limpo; contratos passam; números vêm de
tabelas geradas; ata escrita; retrospectiva registra o que muda na próxima.
**Preparado** (para começar): portão anterior passou; entradas verificadas; critérios de aceitação
escritos **antes** do trabalho.

---

## 8. Riscos

| # | Risco | Grav. | Mitigação |
|---|---|---|---|
| R1 | A fonte é reescrita no lugar | Alta | Snapshot congelado com hash em destino durável; a execução **para** se divergir |
| R2 | Agregação pela chave errada infla o valor | Alta | Deduplicação pela chave da cobrança na I1, antes de qualquer soma; reconciliação |
| R3 | Viés de seleção — a porta de saída da amostra imita o desfecho | Alta | I4; efeito publicado como faixa. **Restringir a operadoras ativas não corrige o viés** — condiciona em variável posterior ao desfecho e introduz outro. Publicam-se os dois estimandos, rotulados (§1) |
| R4 | Cobertura parcial de junção tratada como total | Média | Limiar por junção; junção com lado vazio interrompe |
| R5 | Variância de esquema entre safras | Média | Contrato por fonte × safra; header de todos os arquivos varrido |
| R6 | O painel do dashboard não reproduz | Média | A ferramenta não exporta definição: conector, esquema e capturas versionados, e a limitação declarada em `06-dashboard.md` |
| R7 | Excesso de processo consumir a análise | Média | Teto por iteração; linha própria no orçamento; ata de uma página |
| R9 | Ambiente que funciona numa máquina e falha em outra | Média | Teste de ambiente com relatório por máquina ([ADR-008](decisoes/ADR-008-teste-de-ambiente.md)); o contêiner é o contrato, e o relatório é a evidência de que ele se sustenta |
| R8 | Escopo crescer | Média | §3 declara o que está fora; ampliação exige ADR |

---

## 9. Orçamento e calendário

**Base declarada.** A medição preliminar da fase de seleção custou 3,15 h de relógio para esta
base, reaproveitando artefatos — investigação, não entrega. A construção reconstrói o pipeline sob
padrão de entrega, documenta e publica; **o recálculo do que já foi medido é deliberado**, e é o que
torna o resultado auditável por terceiro. Os tetos derivam dessa diferença.

| Item | Teto |
|---|---:|
| I0 Fundação · I1 Coleta e conformação | 5 h · 9 h |
| I2 Integração · **I3 Métrica e efeito** | 8 h · **9 h** |
| I4 Robustez e narrativa · I5 Publicação | 8 h · 9 h |
| Processo (atas, ADRs, retrospectivas) | 4 h |
| Reserva (15%) | 8 h |
| **Total** | **60 h** |

Uma versão anterior deste orçamento dava à I3 o menor teto do projeto — a etapa que responde à
pergunta era a mais barata, sintoma de plano escrito olhando para a coleta em vez de para o
resultado. Corrigido: a métrica, o intervalo por reamostragem, a comparação com o porte e a
estratificação tripla custam tanto quanto a ingestão.

**Calendário.** Início em 02/09/2026, sem data de entrega fixada; o calendário é teto de segurança.

| Semana | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| | I0 + I1 | I1 → G2 | I2 → G3 | I3 → G4 | I4 → G5 | I5 → G6 | reserva |

Estouro de 30% em uma iteração dispara revisão de escopo na seguinte, e o corte sai do que é
opcional — nunca dos entregáveis obrigatórios.
