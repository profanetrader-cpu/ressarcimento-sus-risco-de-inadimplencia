# Requisitos e rastreabilidade

**Versão 4.1 — 04/12/2026** (4.0 em 01/09/2026; a 4.1 retira um requisito que não era verificável a partir do repositório e alinha RE3 e RQ12 ao que o projeto faz).

> A tabela da §4 é a autoridade sobre em qual portão cada requisito é cobrado; as tabelas de §1 e
> §2 a espelham.

Este documento existe para que **qualquer avaliador verifique, sem procurar, que todo requisito foi
atendido e onde**. A matriz da §4 é o roteiro de conferência.

---

## 1. Requisitos de entrega (RE)

Derivados do briefing. São **eliminatórios**: a ausência de qualquer um invalida a entrega,
independentemente da qualidade do restante.

| # | Requisito | Critério de aceitação | Produzido em |
|---|---|---|---|
| **RE1** | Dissertação sobre o problema: descrição, relevância no contexto e como a análise de dados ajuda | Problema quantificado; relevância sustentada por número de fonte pública | I4 |
| **RE2** | Levantamento das fontes públicas, com descrição, tipo de dado e método de coleta | Cada fonte com URL, formato, volume, período e data do snapshot; manifesto completo | I1 |
| **RE3** | Análise exploratória: limpeza, pré-processamento, análise descritiva (distribuições, tendências, padrões) e variáveis relevantes e suas correlações | Notebook **executado pelo executor de tarefas**, não apenas presente; perfil de qualidade, série anual, distribuições e correlações publicados | I2 |
| **RE4** | Relatório de insights: achados, relevância e sugestão de ações | Termina em recomendação com número e dono da decisão; **inclui a transposição para carteira privada, defendida com caso concreto** | I4 |
| **RE5** | Visualização no Looker Studio, com interpretação e sugestões | Painel organizado em torno de uma pergunta; **exibe o limite de escopo** — onde a régua não discrimina | I5 |
| **RE6** | Entrega via repositório, com documentação cobrindo coleta, modelagem e conclusões | README como porta de entrada; os três tópicos localizáveis | I5 |
| **RE7** | Declaração de cessão e autorização de contato | Presente, **sem documentos pessoais**; a via assinada segue pelo canal formal de entrega | I5 |

## 2. Requisitos de qualidade (RQ)

Não vêm do briefing. Vêm do projeto: são o que torna os números conferíveis por terceiros.

| # | Requisito | Como se verifica | Portão |
|---|---|---|---|
| **RQ1** | **Reprodutibilidade verificável.** Um terceiro reproduz a partir de clone limpo e do snapshot publicado, com um comando. A execução **confere o hash e para se divergir** | Execução registrada em máquina limpa | G1, G6 |
| **RQ2** | **Integridade na origem**: CRC-32 por membro, tipo e método do membro validados, sentinela de ZIP64 tratada | `MANIFESTO.md` completo e log da coleta | G2 |
| **RQ3** | **Reconciliação contra fonte oficial**, com a diferença registrada inclusive quando não fecha | Tabela de reconciliação publicada | G2, G4 |
| **RQ4** | **Origem única do número de resultado.** Todo número de resultado vem de `relatorios/tabelas/`; `4-publicacao/` é derivada dessas por código. **Exceção declarada:** cifras de contexto herdadas da fase de seleção aparecem rotuladas como tal, com a fonte citada, nunca misturadas a resultado | Nenhum número de resultado órfão; toda cifra de contexto rotulada com a fonte | G4, G5 |
| **RQ5** | **Incerteza declarada** pelo método de [ADR-006](decisoes/ADR-006-metodo-estatistico.md) — intervalo por reamostragem **agrupada na operadora**, porque a mesma operadora aparece em vários anos; nunca valor-p | Todo efeito com magnitude, intervalo, razão observado/ruído e **η²** | G4 |
| **RQ6** | **Limitações declaradas**, incluindo **a variável omitida que permanece aberta** e a **modalidade de operadora** em que a régua não discrimina | Seção própria; revisão adversarial registrada | G5 |
| **RQ7** | **Anonimato preservado**: nenhuma operadora nomeada | Verificação textual em G5, onde o texto nasce, e de novo em G6 | G5, G6 |
| **RQ8** | **Determinismo e rastreabilidade de execução**: duas execuções produzem os mesmos números, e `logs/` registra versões, hashes, semente e duração | Comparação entre execuções | G6 |
| **RQ9** | **Legibilidade verificada por terceiro**: um **leitor externo não técnico, nomeado até o fim da I4**, lê o README e o relatório antes do portão final; sua incompreensão é registrada como defeito. Sem pessoa nomeada, a verificação não existe e o portão não passa | Registro da leitura externa, com o nome de quem leu e o que não foi entendido | G6 |
| **RQ16** | **Linhagem publicada**: de qual arquivo bruto veio cada campo dos painéis | `dados/catalogo/linhagem.md` completo | G3 |
| **RQ10** | **Volume processado documentado**, não escondido atrás da tabela final: linhas, arquivos, período e safras por fonte | Tabela de volume publicada e citada no README | G2, G5 |
| **RQ11** | **Pendências conhecidas declaradas com destaque**, e não descobertas por quem lê — a começar pela parcela do valor cobrado que excede a soma dos atendimentos que a compõem | Seção própria no relatório | G2, G5 |
| **RQ12** | **Reexecução segura**: cada etapa pode ser rodada de novo, sozinha, e chega ao mesmo resultado (as etapas de análise recalculam sempre; só a fatia da I0 pula quando a saída está atualizada) | Execução repetida produz as mesmas saídas | G1, G6 |
| **RQ13** | **Desfecho definido antes de usado**, com a composição aberta por faixa — suspensão judicial, parcelamento e pendente sem desfecho nomeados ([ADR-007](decisoes/ADR-007-definicao-do-desfecho.md)) | Tabela de composição publicada antes do uso do desfecho | G3 |
| **RQ14** | **Critérios de fracasso avaliados e o veredito registrado**, mesmo quando a hipótese se confirma | Ata do portão | G4 |

## 3. Restrições (RT)

| # | Restrição | Origem |
|---|---|---|
| **RT1** | Somente dados públicos e não confidenciais | Briefing |
| **RT2** | Nenhum dado pessoal de beneficiário | Decisão de projeto |
| **RT3** | Resultados sempre agregados, nunca por operadora nomeada | Decisão de projeto; o trabalho vai assinado |
| **RT4** | Execução em contêiner — **porque a máquina hospedeira não tem biblioteca de análise nem gerenciador de pacotes**, e o ambiente precisa ser reprodutível em máquina de terceiros ([ADR-002](decisoes/ADR-002-motor-de-execucao.md)) | Restrição de ambiente |
| **RT5** | Nenhum documento pessoal no repositório | Proteção de dados pessoais |
| **RT6** | `dados/brutos/` imutável após o congelamento; `dados/brutos/amostra/` fora do congelamento | [ADR-003](decisoes/ADR-003-congelamento-do-snapshot.md) |
| **RT7** | Nenhum número calculado sobre a união dos dois painéis — **conferido em G3 e G4**, onde os números nascem, e não só no portão final | [ADR-005](decisoes/ADR-005-graos-e-paineis.md) |

---

## 4. Matriz de rastreabilidade

| Req. | Artefato | Verificação | Portão |
|---|---|---|---|
| RE1 | `docs/02-dissertacao.md` | Problema quantificado com fonte | G5 |
| RE2 | `docs/03-fontes-e-coleta.md`, `config/fontes.yml`, `dados/brutos/MANIFESTO.md` | Fonte a fonte, com snapshot datado | G2 |
| RE3 | `docs/04-analise-exploratoria.md`, `notebooks/`, `src/analise/descritiva.py`, `src/qualidade/` | `./tarefa notebooks` executa tudo | G3 |
| RE4 | `docs/05-relatorio-de-insights.md` | Recomendação com número, dono e transposição defendida com caso concreto | G5 |
| RE5 | Painel publicado (endereço em `docs/06-dashboard.md`) + `painel/esquema.md` + `painel/capturas/` + `dados/processados/4-publicacao/` | Painel responde à pergunta e mostra o limite de escopo; números conferidos contra as tabelas | G6 |
| RE6 | `README.md`, `docs/` | Coleta, modelagem e conclusões localizáveis | G6 |
| RE7 | `AUTORIZACAO.md` | Presente e sem documento pessoal | G6 |
| RQ1 | `tarefa`, `container/`, `docs/09-reprodutibilidade.md` | Clone limpo + snapshot; `./tarefa tudo`; hash confere ou para | G1, G6 |
| RQ2 | `src/coleta/`, `MANIFESTO.md` | CRC por membro, tipo do membro, ZIP64 | G2 |
| RQ16 | `dados/catalogo/linhagem.md` | De qual arquivo bruto veio cada campo publicado — escrito na I2, conferido no portão | G3 |
| RQ3 | `src/qualidade/reconciliacao.py` | Diferença contra total oficial registrada | G2, G4 |
| RQ4 | `relatorios/tabelas/` | Publicação derivada por código; cifra de contexto rotulada com a fonte | G4, G5 |
| RQ5 | `src/analise/` | Magnitude, intervalo, razão e η² em todo efeito | G4 |
| RQ6 | `docs/05`, seção de limitações | Variável omitida nomeada; modalidade sem discriminação declarada | G5 |
| RQ7 | Todos os documentos | Verificação textual — **em G5, onde o texto nasce, e de novo em G6** | G5, G6 |
| RQ8 | `logs/`, `config/parametros.yml` | Duas execuções comparadas | G6 |
| RQ9 | `README.md`, `docs/05` | Leitura externa registrada, com o que não foi entendido | G6 |
| RQ13 | `docs/decisoes/ADR-007…`, `relatorios/tabelas/` | Composição do desfecho publicada por faixa | G3 |
| RQ14 | `docs/revisoes/` | Veredito dos critérios de fracasso na ata | G4 |
| RQ10 | `relatorios/tabelas/volume-por-fonte.csv` | Tabela publicada e citada | G2, G5 |
| RQ11 | `docs/05`, seção de pendências | Declarada com destaque | G2, G5 |
| RQ12 | `tarefa` | Reexecução chega às mesmas saídas | G1, G6 |
| RT1–RT7 | Plano §2 e §5; ADRs | Conferência final | G6 |

---

## 5. O que **não** é requisito, e por quê

Declarado para que a ausência não seja lida como esquecimento.

| Não é requisito | Motivo |
|---|---|
| Modelo preditivo em produção | A decisão pretendida é de ordenação de fila; métrica auditável serve melhor que escore opaco, e é defensável perante quem vai usá-la |
| Cobertura de todas as operadoras do mercado | A análise é sobre quem tem cobrança formada e demonstração contábil; a fração ausente é **declarada**, não estimada |
| Rastreamento de operadora entre registros | Encadear registros por nome introduz erro maior do que corrige; o efeito aparece como perda de cobertura e é medido ([ADR-004](decisoes/ADR-004-metrica-de-carga.md)) |
| Série em tempo real | O snapshot é congelado de propósito |
| Reprodutibilidade do painel do dashboard | A ferramenta não exporta definição; conector, esquema e capturas são versionados, e a limitação está declarada |
