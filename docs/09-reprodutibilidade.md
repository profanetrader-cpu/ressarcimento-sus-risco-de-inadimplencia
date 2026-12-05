# Reprodutibilidade

RQ1. O caminho entre um clone do repositório e os números publicados: o que a máquina precisa ter,
o comando, como saber que deu certo, quanto tempo e memória leva — e o que **não** foi testado.

---

## 1. O que a máquina precisa ter

`bash` e `podman`. Nenhuma biblioteca de análise nem gerenciador de pacotes Python fora do
contêiner — é a razão do contêiner ([`ADR-002`](decisoes/ADR-002-motor-de-execucao.md), restrição
RT4): a máquina em que o projeto foi construído não tinha nenhum dos dois.

- **Memória:** cerca de 3 GB livres para o contêiner (pico medido na etapa mais pesada).
- **Disco:** cerca de 2 GB além do clone (bruto restaurado, camadas processadas).
- **Rede:** só na primeira execução, para construir a imagem (imagem-base e pacotes Python). Os
  dados não vêm da rede: vêm do snapshot versionado.

A imagem é construída sozinha na primeira chamada de `./tarefa` — `container/executar.sh` calcula
um resumo de `Containerfile` + `requisitos.txt` e só reconstrói quando a receita muda. Os oito
pacotes de análise têm versão fixada em `container/requisitos.txt`.

**O que a fixação não cobre.** A imagem-base é referida por etiqueta (`python:3.13-slim-bookworm`),
que pode ser republicada, e as dependências transitivas dos oito pacotes não são travadas. Uma
imagem construída em outra data pode diferir da usada aqui — em 05/12/2026 diferiu na versão de
correção do Python, sem efeito nos números (§4). As versões de fato usadas em cada execução ficam
registradas em `logs/`.

**Podman sem privilégio de root.** O usuário do hospedeiro é remapeado para a raiz dentro do
contêiner; pedir `--user <uid>:<gid>` criaria um processo que não é dono de nada no volume. O
volume é montado com rótulo SELinux `:z` (compartilhado) — com `:Z`, um segundo contêiner sobre a
mesma pasta reetiqueta os arquivos e o primeiro perde acesso no meio da execução. Execução
simultânea na mesma pasta é recusada por trava (`.execucao.lock`, código de saída 75).

**Docker.** `executar.sh` tem o caminho previsto (`MOTOR_CONTAINER=docker ./tarefa ...`), mas ele
**nunca foi executado**: este projeto só rodou com Podman.

## 2. Um comando

```
./tarefa tudo
```

Em ordem: verifica a estrutura; restaura `dados/brutos/` a partir de `dados/instantaneo/`; conforma
as quatro fontes; mede a qualidade; reconcilia contra o total oficial; integra e monta os painéis;
roda a análise descritiva e o notebook; mede o efeito com incerteza, estratifica, avalia os
critérios de fracasso; executa os ataques ao achado; deriva as tabelas do painel; verifica de novo.
Se uma etapa falha, a cadeia para nela. Cada etapa também roda sozinha (`./tarefa` lista todas).

**O dado bruto.** O snapshot congelado em 02/09/2026 (757 MiB, 131 arquivos das quatro fontes, mais
o arquivo de referência da reconciliação) está versionado em `dados/instantaneo/`, com o ZIP do
ressarcimento fatiado em 5 pedaços ([`ADR-003`](decisoes/ADR-003-congelamento-do-snapshot.md)).
A restauração confere o SHA-256 de **todo** arquivo contra `dados/instantaneo/indice.json`,
inclusive dos que já estiverem em `dados/brutos/`; arquivo presente com outro conteúdo é
substituído e contado; remontagem que não confere **para a execução**.

## 3. Como saber que deu certo

- **A cadeia termina com código de saída 0** e a verificação final não acusa falha. Hoje ela
  termina com uma *ressalva declarada* (a cobertura do painel de fluxo, abaixo do limiar —
  [`04-analise-exploratoria.md`](04-analise-exploratoria.md) §5), contada à parte.
- **Os números batem com os publicados.** Tabelas, figuras, as tabelas do painel e o notebook são
  versionados. Depois de `./tarefa tudo`:

  ```
  git status --short relatorios dados/processados/4-publicacao notebooks
  ```

  vazio significa que a reprodução chegou, byte a byte, ao que está publicado. Diferença só nas
  últimas casas de um número é ponto flutuante de outra máquina ou de outra imagem; diferença maior
  merece ser reportada.

  **Uma exceção conhecida.** O notebook grava, nos metadados, a versão do Python do kernel. Se a
  imagem-base tiver sido republicada desde 02/09/2026, o `git status` mostra o notebook como
  modificado por causa dessa única linha (`"version": "3.13.15"` virou `"3.13.18"` no teste de
  05/12/2026). As saídas das células são as mesmas; tabelas e figuras não mudam.

## 4. Determinismo — o que foi de fato conferido

A única fonte de aleatoriedade é o bootstrap, governado por `projeto.semente` em
[`config/parametros.yml`](../config/parametros.yml) (2.000 réplicas, reamostragem de operadoras
inteiras, cortes recalculados em cada réplica). Evidência, de 04 e 05/12/2026, nesta máquina:

- **Duas execuções seguidas** das etapas de análise (`i2`, `i3`, `i4`, `publicar-tabelas`): as 43
  saídas — tabelas, figuras, tabelas do painel e o notebook — saíram byte a byte idênticas.
- **Três meses de intervalo.** Os estimandos que já existiam em 02/09/2026 (carga, carga entre
  sobreviventes, porte: razões e intervalos) saíram idênticos em todas as casas, depois de o
  código que os alimenta ter sido reescrito.
- **Conformação.** A versão de setembro, reexecutada em dezembro sobre o mesmo snapshot, gerou
  arquivos byte a byte idênticos aos de setembro. A versão atual grava por blocos; suas tabelas
  conformadas não são versionadas, e o que se confere é o que sai delas.
- **Clone novo.** `git clone` para outra pasta da mesma máquina, com as alterações da revisão
  aplicadas: a verificação inicial passa e a restauração remonta os 132 arquivos a partir do
  snapshot versionado, com hash conferido. `./tarefa tudo` rodou do zero até o fim (código de saída 0, 39 min) e as
  43 saídas saíram byte a byte idênticas às publicadas.
- **Imagem reconstruída em outra data.** Em 05/12/2026, clone novo e imagem construída do zero
  sobre a imagem-base do dia — Python 3.13.18, contra 3.13.15 da imagem original; os oito pacotes
  nas versões fixadas. `./tarefa tudo` terminou com código de saída 0 e as 42 tabelas e figuras
  saíram byte a byte idênticas às publicadas. A única diferença foi a linha de metadado do
  notebook descrita em §3.
- **Clone pela rede, sem credencial.** Na mesma data, o repositório publicado foi clonado sem
  nenhuma autenticação: mesma árvore de arquivos, e a restauração remontou os 132 arquivos brutos
  com o SHA-256 conferido.

## 5. Tempo e memória

Medidos na execução completa de 04/12/2026 (`logs/`), numa máquina de 14 núcleos e 23,5 GB.

| Etapa | Tempo | O que domina |
|---|---:|---|
| `restaurar-instantaneo` | 4 s | conferência de hash de 132 arquivos já presentes; a remontagem inteira leva mais |
| `conformar` | 26 min | 10,5 milhões de linhas de atendimento e 29,9 milhões de lançamentos, um arquivo por vez |
| `qualidade` | 4 min 20 s | perfil coluna a coluna |
| `reconciliar` | 4 s | soma deduplicada e fator de inflação por linha |
| `integrar` | 30 s | três agregações operadora-ano |
| `paineis`, `composicao`, `gradiente` | 4 s | painéis cabem em memória |
| `descritiva` | 10 s | série anual, distribuições, correlações, três figuras |
| `notebooks` | 26 s | execução real do kernel |
| `metrica-efeito` | 31 s | quatro bootstraps de 2.000 réplicas |
| `estratificacao` | 35 s | bootstrap dentro de cada estrato |
| demais etapas da I3 e I4 | 1 min 20 s | — |
| `publicar-tabelas` | < 1 s | — |
| **Cadeia inteira** | **43 min** | |

**Sobre esses tempos.** Em 02/09/2026, na mesma máquina, as etapas que não mudaram desde então
rodaram de três a dez vezes mais rápido (`integrar` em 10 s, por exemplo), e a cadeia de então
levou menos de oito minutos. A causa da diferença de velocidade da máquina entre as duas datas não
foi investigada; os números acima são os de 04/12, sem ajuste. Em 05/12/2026 a cadeia inteira
levou 19 minutos.

**Memória.** A etapa mais pesada é `conformar`. A primeira versão lia cada fonte inteira antes de
gravar e chegava a **12,5 GB**; a atual processa um arquivo por vez e fica em cerca de **3 GB**
([`08-desafios-tecnicos.md`](08-desafios-tecnicos.md)). As demais etapas leem só as colunas que
usam.

## 6. Recoletar da fonte, em vez de restaurar

`./tarefa congelar --recongelar` baixa as quatro fontes do portal da ANS, em série, com retomada e
com o tamanho declarado pelo servidor como critério de parada, e reescreve o manifesto, os
contratos de esquema e `config/fontes.yml`. **Não reproduz os números publicados**: o portal
reescreve os arquivos no lugar, e uma coleta de outra data é outro snapshot. Por isso o comando
recusa rodar sobre um snapshot já congelado sem a opção explícita. Uma lacuna conhecida da fonte —
`3T2017.zip` do DIOPS devolve HTTP 404 — é tratada como lacuna declarada, não como falha.

## 7. O que não foi testado

- **Outra máquina.** Toda execução registrada é do computador em que o projeto foi construído. O
  teste em clone novo (§4) elimina a dependência de arquivos que só existiam na pasta de trabalho,
  mas não a de sistema, de versão de Podman ou de arquitetura. Rodar `./tarefa tudo` e
  `./tarefa teste-ambiente --titulo "..." --descricao "..."` num segundo computador, e versionar o
  relatório de `relatorios/ambiente/`, é a pendência aberta.
- **Docker**, como dito em §1.
- **Dependências transitivas diferentes.** A reconstrução da imagem em outra data foi testada uma
  vez (§4) e não mudou nenhum número, mas as dependências transitivas continuam sem trava: outra
  data pode trazer outra combinação.
- **A coleta ao vivo** não foi repetida depois de 02/09/2026.

## 8. O que uma divergência pode significar

- **Hash do snapshot não confere.** O arquivo em `dados/instantaneo/` não é o que o índice espera;
  a restauração para antes de gerar qualquer número. Um clone novo resolve, se for corrupção local.
- **Números diferentes dos publicados com o snapshot conferido.** Não deveria acontecer além das
  últimas casas decimais. Se acontecer, vale reportar com o conteúdo de `logs/`, que registra as
  versões das bibliotecas.
- **Execução recusada com código 75.** Outra execução está em andamento na mesma pasta.
- **`conformar` para com "layout fora do contrato" ou "formato de data não reconhecido".** O
  arquivo de origem não é um dos layouts conhecidos — o que só acontece com dado recoletado.

---

Ver também: [`README.md`](../README.md); [`01-requisitos-e-rastreabilidade.md`](01-requisitos-e-rastreabilidade.md);
[`decisoes/`](decisoes/).
