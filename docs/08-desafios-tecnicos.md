# Desafios técnicos

Documento incremental: cada iteração acrescenta o que resolveu, com o defeito real e a correção —
não o que o plano previa encontrar, o que apareceu quando o código rodou de verdade.

---

## Iteração 0 — Fundação

**1. `make` não existe em toda máquina.** O ponto de entrada previsto era `make tudo`; a máquina de
desenvolvimento não tem `make` instalado. Exigi-lo acrescentaria dependência de hospedeiro sem
ganho — tudo roda no contêiner de qualquer forma. Corrigido: `./tarefa`, em bash, é o ponto de
entrada; o `Makefile` ficou como encaminhamento para quem prefere `make`.

**2. Mapeamento de usuário não pode ser fixo.** Rodar o contêiner com `--user 1000:1000` falhou com
erro de permissão ao gravar no volume. Sob Podman sem privilégio de root, o usuário do hospedeiro
já é remapeado para a raiz do espaço de nomes — pedir o identificador do hospedeiro cria um processo
que não é dono de nada. Sob Docker seria o oposto. Corrigido: o usuário é escolhido conforme o motor.

**3. O registro de execução mascarava a exceção original.** Gravar o log dentro do `__exit__` do
contexto fazia uma falha ali **substituir** a exceção do corpo — foi o que aconteceu quando um erro
de permissão no log escondeu que nada havia sido gravado. Corrigido: a gravação do log é tolerante a
falha, avisando em vez de propagar.

**4. Dois defeitos no próprio teste de ambiente.** A memória total saía nula porque
`/etc/os-release` usa `=` e `/proc/meminfo` usa `:`, com separador fixo no código. E o deslocamento
de fuso saía sempre `+0000`, porque o contêiner roda em UTC de propósito e não enxerga o fuso do
hospedeiro. Corrigido: separador por parâmetro; deslocamento recebido por variável de ambiente.

Detalhe e evidência em [`revisoes/G1-fundacao.md`](revisoes/G1-fundacao.md).

---

## Iteração 1 — Coleta, congelamento e conformação

**1. Uma lacuna real na fonte, não um defeito de coleta.** `demonstracoes_contabeis/2017/3T2017.zip`
devolve HTTP 404 do próprio portal da ANS — confirmado por `HEAD` isolado e repetido. A primeira
versão do coletor tratava qualquer erro como falha e abortava a coleta inteira depois de já ter
baixado 408 MB do ressarcimento e 10 dos 44 arquivos do DIOPS. Corrigido: um 404 é tratado como
lacuna declarada — registrada no manifesto, coleta segue para o próximo trimestre — e qualquer
outro código de erro continua interrompendo, porque só o 404 tem leitura inequívoca de "não existe".

**2. O formato de data muda no meio da série.** O DIOPS usa `DD/MM/AAAA` na maior parte dos
arquivos e `AAAA-MM-DD` em outros. *(Na época a mudança de formato foi lida como coincidente com
a mudança de 5 para 6 colunas; a revisão de dezembro mostrou que não coincide e que há um
terceiro formato — item 4 da última seção.)* A primeira versão do conformador concatenava as 43
safras **antes** de converter a coluna de data, detectando o formato só pela primeira amostra da
série já concatenada — o que teria malformado silenciosamente todos os anos do formato minoritário
em `NaT`. Corrigido antes de rodar contra o dado real: a conversão de tipo passou a acontecer
**por arquivo**, dentro do laço de leitura, nunca depois da concatenação. Mesma correção aplicada
por precaução ao ressarcimento (25 anos), mesmo sem evidência de que ali o formato varie.

**3. "Nenhuma cobrança cruza ano" era quase verdade, e o ADR dizia que era.** ADR-004 afirmava a
invariante como fato verificado. A verificação real (I1) encontrou 69 GRUs (0,046% das 148.468)
que consolidam atendimentos de dois anos-competência — 65 entre 2001 e 2002 e 4 entre 2002 e
2003, o início do programa de ressarcimento, antes de o ciclo de consolidação de guias se alinhar ao ano
civil. O ADR foi corrigido para declarar a exceção medida em vez de repetir uma afirmação que a
própria medição desmentiu em parte — pequena o bastante para não mudar a métrica, grande o
bastante para não ser varrida para debaixo do tapete.

**4. Um artefato de aspas duplicava safras que eram a mesma.** O escaneamento de cabeçalho do
DIOPS não removia aspas do nome de cada coluna antes de comparar; como parte dos 43 arquivos tem
cabeçalho `"DATA";"REG_ANS";...` e parte tem `DATA;REG_ANS;...` (a própria ANS não é consistente
na formatação do cabeçalho, mesmo dentro do mesmo layout de colunas), o contrato de esquema
registrou 4 safras onde só existem 2 de verdade. `pandas` já lida com isso ao ler o arquivo — o
bug era só na geração do *contrato*, não no dado. Corrigido para espelhar o tratamento que
`iep.py` e `cadastro.py` já faziam.

**Validação cruzada com a fase de seleção.** A reconstrução independente desta iteração reproduziu,
a partir do zero, números já publicados na fase de seleção: 10.507.502 linhas de atendimento,
148.468 GRUs distintas, 227.406 linhas de IEP e reconciliação do cobrado em −0,0203% contra o
oficial da ANS — o mesmo valor, ao centavo, que o relatório da fase de seleção já registrava. É
prova de que o pipeline de produção reproduz o achado por reconstrução, não por reencenação
(meta do projeto declarada em `07-selecao-do-problema.md` §6).

Ata completa em [`revisoes/G2-coleta-e-conformacao.md`](revisoes/G2-coleta-e-conformacao.md).

---

## Iteração 2 — Integração e painéis

**1. Duas definições plausíveis do mesmo alvo, e só uma reproduz o número conhecido.** A primeira
versão do script do gradiente preliminar media "dívida ativa" pela **média da taxa intra-operadora**
(`n_divida_ativa / n_gru`, depois `mean()` entre operadoras) — plausível, mas não é o que ADR-007
define. A tabela de composição do desfecho, escrita em paralelo com a definição correta (**presença**
— ao menos uma GRU do ano em dívida ativa), reproduziu a linha de base preliminar quase exatamente
(6,30% e 35,92%, contra 6,3% e 35,8% já registrados); o gradiente com a definição errada não batia
com nada. A causa da divergência entre os dois scripts foi encontrada comparando os números um
contra o outro **antes** de aceitar qualquer um como certo — o script errado foi corrigido para usar
a mesma definição de presença, e o número final reproduz o conhecido em duas casas decimais.

**2. Cobertura de junção 36%, quando o limiar era 70% — investigado antes de aceitar ou descartar.**
`painel-fluxo` mediu cobertura de receita muito abaixo do limiar declarado em
`config/parametros.yml`. Em vez de assumir bug ou assumir "é assim mesmo", a causa foi isolada por
interseção de conjuntos: das operadoras que aparecem no índice de pagamento (fonte do
`painel-fluxo`), só cerca de metade tem demonstração contábil de 4º trimestre em algum ano — 803
de 1.687 na contagem publicada hoje em `cobertura-dos-paineis.csv`. O gargalo é o próprio DIOPS
não cobrir as operadoras pequenas, não um defeito da junção. Registrado com número, não
com "provavelmente" — detalhe em `docs/04-analise-exploratoria.md` §2 e na ata do G3.

**3. `config/esquemas/` guarda dois formatos de contrato, e a verificação genérica só conhecia um.**
Os contratos de painel (`painel-maduro.yml`, `painel-fluxo.yml`) usam `colunas_obrigatorias`; os de
fonte bruta usam `safras`. A verificação escrita na I1 assumia que todo arquivo do diretório tinha
`safras` e falhava alto — corretamente, é a verificação fazendo o que devia — ao encontrar o
primeiro contrato de painel. Corrigida para reconhecer os dois formatos pela chave presente, sem
perder a checagem de nenhum dos dois.

Ata completa em [`revisoes/G3-integracao-e-paineis.md`](revisoes/G3-integracao-e-paineis.md).

---

## Iteração 3 — Métrica e efeito

**1. Uma fórmula derivada por raciocínio não bastava — precisou ser recuperada da fonte real.**
ADR-006 descreve "razão observado/ruído" em prosa. A primeira implementação derivou χ²/graus de
liberdade a partir só do texto — estatisticamente defensável, mas não é a fórmula que produziu os
números já publicados (12,45 para suspensão judicial, 1,25 para porte). Pesquisa nos scripts da
fase de seleção recuperou a fórmula exata (desvio-padrão sobre desvio-padrão, sem ponderar por
tamanho de célula) antes de qualquer número entrar na ata do G4. Verificada por unidade contra dado
sintético com efeito conhecido — `verificacao/unidade/estatistica.py` — antes de rodar contra dado
real: com efeito forte, o IC exclui 1 e a razão fica bem acima de 1; sem efeito, o IC inclui 1.

**2. Um piso de massa mínima diluído quase inverteu o veredito da hipótese central.** A
estratificação por UF usava `massa_minima_celula // faixas` como piso por célula, em vez do valor
direto de `config/parametros.yml`. Com o piso diluído, uma UF com 55 operadora-anos (bem abaixo do
piso real de 100) passou como "massa suficiente" e mostrou sinal invertido — e o veredito automático
dos critérios de fracasso saiu **"HIPÓTESE CAI"**, movido por uma única célula que nunca deveria ter
sido testada. Investigado antes de aceitar o resultado: corrigido o piso para o valor direto do
parâmetro, a UF saiu do cálculo por massa insuficiente, e o veredito real é **"HIPÓTESE SOBREVIVE"**,
6 de 6 critérios. É o mesmo padrão de defeito que a fase de seleção já havia nomeado —
"a verificação roda, retorna sucesso, e não prova o que se acredita provando" — desta vez quase
provando o oposto do que o dado sustenta.

**3. A definição de "operadora sobrevivente" precisava ser a mesma da linha de base, não uma
plausível.** O segundo estimando (recorte de operadoras ativas) podia ser operacionalizado de mais
de uma forma — status no cadastro da ANS, ou presença própria em cobrança de ressarcimento no ano
mais recente. As duas produzem números diferentes (a fase de seleção testou ambas: 4,84× para
"não cancelada no cadastro" contra 3,73× para "ainda cobra em 2025"). Usar uma definição plausível
mas diferente da que gerou a linha de base teria produzido um número não comparável, esvaziando o
confronto que o G4 exige. Recuperada a definição exata antes de implementar — presença em
`gru.parquet` com ano de competência 2025 —, o resultado (3,64×) confrontou de verdade com o
registrado (3,73×), com apenas 2,4% de divergência.

Ata completa em [`revisoes/G4-metrica-e-efeito.md`](revisoes/G4-metrica-e-efeito.md).

---

## Iteração 4 — Robustez e narrativa

**1. Reproduzir a metodologia de um ataque não garante reproduzir a magnitude exata — e
publicar a diferença é mais honesto que forçar o número a bater.** O teste de
litigiosidade (excluir GRU suspensa judicialmente e reconferir o gradiente) usou, aqui,
exclusão por linha (a GRU some, o operador-ano permanece se sobrar alguma outra GRU); a
fase de seleção excluía o operador-ano inteiro se ele tivesse qualquer GRU suspensa — um
filtro mais rigoroso. O resultado divergiu de verdade: aqui o gradiente cai 27% (5,70×→
4,15×) removendo SCPJ; na fase de seleção, só 5,5% (5,67×→5,36×). As duas metodologias são
defensáveis e nenhuma foi silenciosamente ajustada para bater com a outra — a divergência
entrou no relatório como achado, não como erro a esconder.

**2. Uma contagem "óbvia" de atendimentos não bateu com a já publicada, e a causa
provável é um filtro nunca documentado em lugar consultável.** A decomposição do numerador
mediu 63–336 atendimentos por operadora-ano nos quintis C1–C5, contra 36–282 já
publicados — quase 2× maior em C1. O valor cobrado (que não depende de contagem de
atendimento) bateu quase exato (diferença < 0,3% em toda faixa), isolando a causa: a
regra de contagem de atendimento da fase de seleção não estava registrada fora do
script-fonte, e abrir esse script byte a byte para replicar exatamente ficou fora do
orçamento desta iteração. A conclusão qualitativa (volume domina preço) sobreviveu apesar
da diferença de magnitude — publicada como medida, com a divergência declarada, não
escondida atrás de uma tabela que parece bater.

Ata completa em [`revisoes/G5-robustez-e-narrativa.md`](revisoes/G5-robustez-e-narrativa.md).

---

## Revisão adversarial pós-publicação

Depois da I5, o projeto passou por uma revisão adversarial em três frentes — documentos, números
e código —, procurando erro em vez de confirmar que estava tudo certo. Encontrou seis problemas
reais — cinco corrigidos na hora, um (o sexto) fechado na revisão de dezembro:

**1. Um número errado na ata mais importante do projeto.** `G4-metrica-e-efeito.md` citava
n = 1.712 operadora-anos para o estimando "sobreviventes"; a tabela de origem e o log da
mesma execução registram 2.372. Erro de transcrição isolado — a razão e o intervalo ao
lado estavam certos. Corrigido.

**2. Um compromisso do ADR-004 nunca cumprido, nem declarado como adiado.** A conferência
de ordem de grandeza "dívida sobre ativo total", prometida para a I3 com o resultado
entrando na ata do G4, não aparecia em nenhum código, tabela ou ata. Executada agora
(`src/qualidade/conferencia_ativo_total.py`): correlação de 0,858 com a métrica primária e
razão C5/C1 de 5,81× — quase idêntica aos 5,70× da carga por receita. Confirma a métrica
escolhida, não a substitui.

**3. Um número no relatório final sem tabela, script ou log que o sustentasse.** "R$ 627,6
milhões cobrados excedem a soma dos atendimentos" tinha sido calculado num script
temporário, usado uma vez e apagado — quebrando a própria regra de origem única do número
que o resto do projeto segue. Publicado agora com script permanente
(`src/qualidade/excedente_sem_causa.py`), tabela e log — o valor não mudou (era o número
certo, só sem procedência registrada).

**4. Seis scripts da I3/I4 nunca gravavam log de execução**, apesar de
`docs/09-reprodutibilidade.md` afirmar, sem ressalva, que "toda execução grava o hash do
que leu e do que gravou": `estratificacao.py`, `ataque_numerador.py`,
`confronto_linha_base.py`, `criterios_de_fracasso.py`, `vies_de_selecao.py`,
`variavel_omitida.py`. Nenhum defeito de cálculo — as tabelas que produzem estavam
corretas —, mas a lacuna de rastreabilidade era real. Todos os seis agora usam o mesmo
padrão `Execucao` que todo outro script do pipeline já usava.

**5. Um número citado com a conta errada.** "Somar por linha de atendimento infla o total
em 72×" usava a razão simples entre contagem de linhas e de GRUs (70,8×) — mas essa não é
a mesma coisa que o fator de inflação do **valor** somado, que depende de quantos
atendimentos cada GRU tem, ponderados pelo próprio valor. Medido de verdade: **2.044,8×**
— e bate, ao ponto decimal, com o número já registrado na fase de seleção. A conta errada
tinha sobrevivido porque as duas grandezas (contagem e valor) nunca tinham sido
confrontadas lado a lado antes desta revisão.

**6. Uma definição de "GRU paga" divergia entre dois módulos** (`reconciliacao.py` usava só
`DATA_PAGAMENTO_GRU`; `integrar.py` também aceitava `SITUACAO_GRU == "Pago"`). Testado
contra o dado real antes de decidir o que fazer: as duas definições produzem exatamente o
mesmo resultado hoje (zero GRUs de diferença) — toda GRU com `SITUACAO_GRU == "Pago"` já
tem `DATA_PAGAMENTO_GRU` preenchida. Sem efeito prático; unificado na revisão de dezembro, que
pôs os estados da guia numa definição única (`src/comum/desfechos.py`).

Nenhum dos seis achados muda o veredito central do projeto — a revisão confirmou, de forma
independente, que o gradiente de carga é real e domina o de porte. O valor da revisão foi
achar exatamente o tipo de coisa que passa despercebido de quem já viu o número tantas
vezes que parou de olhar para ele.

## Simulação de máquina limpa, antes do teste real

Antes de testar em outro computador de verdade, o mesmo cenário foi simulado neste: apagar
tudo que o pipeline regera (`dados/processados/`, `relatorios/tabelas/`,
`relatorios/figuras/`, `logs/`, e as fontes brutas fora do versionamento, mantendo só a
`amostra/` e o `MANIFESTO.md` versionados) e rodar de novo a cadeia documentada como
caminho recomendado — `restaurar-instantaneo` em vez de `congelar`, ou seja, sem tocar rede
— até o fim.

**7. `restaurar-instantaneo` não regerava `relatorios/tabelas/volume-por-fonte.csv`.** Essa
tabela sempre foi um efeito colateral só de `congelar()`, a coleta viva; `restaurar()`
nunca a escrevia, porque só reconstrói `dados/brutos/`. Como `relatorios/tabelas/` não é
versionado, quem seguisse o caminho recomendado — o que qualquer avaliador rodando pela
primeira vez faria — chegaria a `publicar-tabelas` e seria recusado: `faltam tabelas de
origem em relatorios/tabelas/: ['volume-por-fonte.csv']`. Nenhuma linha da simulação chegou
a esse ponto antes; a lacuna só apareceu por não ter havido, até aqui, uma execução real do
caminho sem rede do início ao fim. Corrigido em `src/coleta/instantaneo.py`: `restaurar()`
agora reconstrói a mesma tabela a partir do próprio índice do instantâneo (`indice.json`),
sem precisar de rede — cada entrada já carrega a fonte (primeiro segmento do caminho) e o
tamanho em bytes, os mesmos dados que `congelar()` usa. Reexecutado do zero depois da
correção: as 19 verificações passam, e os números batem exatamente com a execução anterior
— confirma que a cadeia é determinística e que o caminho recomendado agora está completo.

Sete achados reais, todos vindos de tentar reproduzir o projeto de fora — nunca de reler o
próprio código em busca de erro óbvio.

---

## Revisão de dezembro (04/12/2026)

Revisão completa em três frentes — o repositório lido só pelo que um leitor de fora recebe, cada
número conferido contra as tabelas, o código revisado — e a execução da cadeia inteira de novo. O
que apareceu, do mais grave para o menos. Registro da revisão em
[`revisoes/R7-revisao-de-dezembro.md`](revisoes/R7-revisao-de-dezembro.md).

**1. A premissa central estava errada como escrita, e ninguém tinha medido.** O plano afirmava
que ordenar a fila por valor absoluto "privilegia as operadoras grandes, que são justamente as que
pagam", e o ADR-004 prometia medir a dívida absoluta como comparador. A I3 comparou a carga só com
o porte. Medido pelo mesmo motor: o valor absoluto **também discrimina** (2,68×, intervalo
1,84–4,06), menos que a carga (5,70×); e as grandes não pagam mais que as pequenas (19,65% contra
18,77% de inscrição). A conclusão foi reescrita: carga e valor respondem a perguntas diferentes, e
a recomendação passou a ser usar os dois. *Ferramenta:* o mesmo bootstrap, mais um módulo que mede
o que cada ordenação alcança em casos e em valor (`src/analise/ordenacoes_da_fila.py`).

**2. A conformação consumia 12,5 GB de memória, e o ADR dizia que lia em streaming.** Cada fonte
era lida inteira e concatenada antes de gravar. Numa máquina de 8 GB a reprodução morreria sem
mensagem útil. *Ferramenta:* medição do pico de memória do processo; reescrita para um arquivo por
vez com `pyarrow.ParquetWriter` e esquema declarado; leituras posteriores com projeção de coluna e
filtro no Parquet. Pico depois: cerca de 3 GB, mesmas saídas.

**3. 8.390 valores viravam nulo sem erro nenhum.** O arquivo de 2014 do índice de pagamento usa
separador de milhar (`12.134.038,85`); a conversão supunha que a fonte nunca usa e descartava o
valor com `errors="coerce"`. O perfil de qualidade mostrava os nulos como se fossem da fonte.
*Ferramenta:* toda conversão de tipo passou a contar quantos valores não nulos viram nulo; foi a
contagem que acusou. A convenção de decimal agora é decidida por coluna em cada arquivo.

**4. A mesma coluna em quatro notações embaralhava a série.** A competência do índice de pagamento
vem como `2014/07`, `2015//04`, `201601` e `2021-08`. A conformação só trocava a barra por hífen, e
a série era ordenada como texto: as "6.099 quebras de monotonicidade em 1.256 operadoras" eram, em
dois terços, artefato de ordenação (são 2.049 em 756), e a "última competência do ano" virava
março em um ano e janeiro em outros. No DIOPS, três formatos de data, um deles convertido por um
caminho que o próprio código dizia nunca usar. *Ferramenta:* normalização que aproveita só os
dígitos e recusa o que não reconhece; formato de data desconhecido derruba a execução.

**5. Um clone de verdade não rodava.** As pastas das camadas processadas só existiam na máquina de
construção: a regra do `.gitignore` não versionava os marcadores de pasta, e a primeira
verificação falhava num clone. A "simulação de máquina limpa" de setembro apagava os arquivos mas
mantinha as pastas — por isso não pegou. *Ferramenta:* `git clone` para outra pasta e
`./tarefa tudo` dentro dela.

**6. Um comando não reproduzia o projeto.** `./tarefa tudo` rodava só a verificação e a fatia da
I0; reproduzir exigia sete comandos, e nenhum gerava as tabelas do painel. Agora `tudo` é a cadeia
inteira, a partir do snapshot versionado.

**7. A restauração do snapshot conferia tamanho, não conteúdo.** Arquivo já presente em
`dados/brutos/` com o mesmo número de bytes era aceito sem hash — contra a regra do próprio projeto
de que tamanho não é prova de integridade. Agora todo arquivo tem o SHA-256 conferido, e a
remontagem só ocupa o lugar do arquivo depois de conferir.

**8. O "excedente sem causa" somava a coluna errada.** O módulo comparava o valor da guia com a
soma de `VALOR_ATENDIMENTO`, sem tolerância de centavos: 38.696 guias, R$ 627,6 milhões, e uma
frase no relatório atribuindo a diferença para a medição preliminar a "provável diferença de
instantâneo". Contra `VALOR_COBRADO`, com tolerância de R$ 0,50, o número é o da medição
preliminar ao centavo — 34.409 guias, R$ 629.480.805,08 — e a diferença é de sentido único.

**9. A contagem de atendimentos dividia pelo denominador errado.** O ataque ao numerador contava
todas as linhas de atendimento da operadora-ano, inclusive as que não têm guia e não compõem o
valor cobrado. Contando só as que compõem as guias, a fração da variação explicada por volume
passa de 83,6% para 89,0% — e a divergência com a medição preliminar, que em setembro "ficou fora
do orçamento" investigar, desaparece.

**10. Parcelamento quitado contava como não pago.** A guia parcelada não tem data de pagamento na
base. Na leitura em valor isso é quase um quinto do cobrado no painel; passou a ser separado
(`valor em aberto` = sem pagamento **nem** parcelamento).

**11. "Alavancagem" não testava nada.** A conta usada como passivo inclui o patrimônio líquido e
iguala o ativo em 85% das operadoras. Trocada por passivo exigível ÷ ativo, e o teste passou a
existir: o endividamento discrimina sozinho (3,72×), e a carga sobrevive dentro de cada terço dele.

**12. "No nível do ruído" era afirmado sem intervalo.** O limite de escopo em Cooperativa Médica
saía de uma comparação de ponto contra o limiar. Com o intervalo por estrato: 1,73×, de 0,93 a
3,19 — a afirmação se sustenta, e agora está medida.

**13. Verificações que não podiam falhar.** A que "provava" que dado inválido derruba a execução
testava `1/0`; a de cobertura aprovava o painel abaixo do limiar com um texto fixo; a de
reconciliação aceitaria uma soma 2.000 vezes maior. Trocadas por dado inválido fabricado contra as
funções reais, por uma terceira situação ("ressalva declarada", contada à parte) e por tolerância
em configuração. A checagem de que nenhuma operadora é nomeada passou a ser automática.

**Não corrigido, declarado:** a retomada de download por `Range` não usa `If-Range` (um arquivo
trocado na fonte entre duas tentativas poderia ser emendado); a imagem de contêiner parte de uma
etiqueta de base que pode ser republicada e não trava as dependências transitivas; o caminho com
Docker nunca foi executado; a medida de carga calculável na data da decisão não foi construída; o
teste de validade externa com o painel de fluxo não foi feito.

---

## Montagem do painel (05/12/2026)

**1. A ferramenta não desenha barra de erro.** A especificação previa colunas com o intervalo de
95% sobre cada uma. O Looker Studio não tem esse recurso em gráfico de colunas. O intervalo da
razão foi para uma tabela ao lado do gráfico; o intervalo da taxa de cada quintil ficou de fora do
painel e continua em `relatorios/tabelas/efeito-carga-vs-porte.csv` e na figura do README.
*Ferramenta:* nenhuma — é limite do produto, declarado em `painel/esquema.md`.

**2. O painel abria, com os números certos e um gráfico errado.** A conferência foi feita abrindo
o endereço público num navegador sem sessão e comparando cada número com o CSV de origem. Os
valores coincidiam todos; quatro defeitos eram de montagem. O que distorcia a leitura: o gráfico de
valor em aberto por quintil saía com o eixo na ordem Q1, Q3, Q2, Q4, Q5, porque estava ordenado
pelo valor da métrica, e não pelo quintil — a curva da carga, que sobe de 2,5% a 59,1%, aparecia
em ziguezague. Os outros três: cabeçalhos trocados numa tabela, a linha do limiar
de 2× ausente no gráfico de modalidades, e a chave técnica da fonte no lugar do nome legível.
Corrigidos e conferidos de novo no mesmo dia. *Ferramenta:* navegador em modo sem interface, com
perfil vazio, capturando cada página; as capturas estão em `painel/capturas/`.

**3. A definição do painel só existe dentro da conta.** A ferramenta não exporta o relatório em
texto. Para que a montagem possa ser refeita e auditada, cada elemento foi registrado em
`painel/esquema.md` — fonte de dados, dimensão, métrica, filtro, ordem e o texto fixo de cada
página.
