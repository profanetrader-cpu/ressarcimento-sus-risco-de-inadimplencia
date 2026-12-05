# Ata do portão G6 — Publicação

**Iteração:** I5 · **Data:** 02/09/2026 · **Resultado: TRÊS PENDÊNCIAS DECLARADAS — portão ainda aberto** (a primeira foi resolvida em 05/12/2026; ver nota ao final)

## Critérios (plano §5)

| Critério | Situação | Evidência |
|---|---|---|
| Requisitos rastreados e verificados | ✅ | Auditoria linha a linha desta iteração contra `docs/01-requisitos-e-rastreabilidade.md` §4 — ver §"Auditoria" abaixo |
| O dashboard responde à pergunta declarada e exibe o limite de escopo | ⚠️ **conteúdo pronto, montagem pendente** | `docs/06-dashboard.md`, `painel/esquema.md`, `dados/processados/4-publicacao/painel_limite_de_escopo.csv` — dados e contrato completos; a montagem manual dentro do Looker Studio não está feita, ver §"Pendência 1" |
| README entrega o essencial em 60 segundos, verificado com leitor externo | ⚠️ **README pronto, verificação pendente** | `README.md` — achado com número no primeiro parágrafo; a verificação com leitor externo depende da Pendência 2 (RQ9), herdada do G5 |
| Reprodução completa em máquina limpa registrada | ⚠️ **pendente** | `docs/09-reprodutibilidade.md` completo; um único relatório de ambiente registrado (`relatorios/ambiente/`), da máquina de construção — a reprodução em segunda máquina ainda não foi feita (Pendência 3) |
| Duas execuções produzem os mesmos números | ✅ | Testado nesta iteração: `publicar-tabelas` rodado duas vezes, as 4 tabelas saíram byte a byte idênticas. O mecanismo geral (semente fixa, hashes de entrada/saída em `logs/`) está documentado em `09-reprodutibilidade.md` §3 |
| Nenhuma operadora nomeada | ✅ | Auditado nesta iteração por busca ampla (não só pela declaração das atas anteriores) — ver §"Auditoria" |
| Nenhum documento pessoal | ✅ | `AUTORIZACAO.md` — sem RG, CPF ou equivalente; verificado por busca em todo o repositório |

## Auditoria dos requisitos — feita depois da construção, artefato por artefato

Auditoria linha a linha de `docs/01-requisitos-e-rastreabilidade.md` §4, abrindo cada artefato
citado em vez de confiar na existência do arquivo. Resultado:

**Sólidos, conferidos de verdade:** RE1–RE4, RQ2, RQ3, RQ5, RQ6, RQ7, RQ10, RQ11, RQ13, RQ14,
RQ16, RT1–RT7.

**Finos ou incompletos no momento da auditoria, resolvidos nesta mesma iteração:** RQ1 (faltava
`09-reprodutibilidade.md` — escrito), RQ4 (faltava `4-publicacao/` populado — populado e
verificado), RE5 (faltavam `06-dashboard.md` e o schema do painel — escritos), RE6 (faltava
`README.md` — escrito).

**Pendências reais, não resolvidas nesta iteração** — ver abaixo.

**RQ7/RT3 (nenhuma operadora nomeada) foi auditado de novo**, não apenas herdado das atas
anteriores: busca por nomes de operadoras conhecidas, por padrões societários (`S.A.`, `Ltda`)
e por toda frase capitalizada de múltiplas palavras em `docs/` — nenhuma ocorrência além de nomes
de ferramenta e do nome da autora. Desde 04/12/2026 essa conferência é automática
(`./tarefa verificar`, checagem `nenhuma_operadora_nomeada`).

## Pendência 1 — montagem do dashboard no Looker Studio

O conteúdo está completo e determinístico: quatro tabelas em `dados/processados/4-publicacao/`,
derivadas por código de `relatorios/tabelas/` (nunca digitadas à mão), com um contrato de conector
e esquema em `painel/esquema.md` detalhado o bastante para qualquer pessoa montar o painel sem
precisar da conta original. **A montagem manual dentro do Looker Studio — login, criação das fontes
de dados, arranjo visual — não está feita**. Não é um problema de dado nem de pipeline: é um
passo manual, feito na conta da ferramenta, e documentado para ser reproduzível.

## Pendência 2 — leitor externo nomeado (RQ9, herdada do G5)

Segue sem resolução: o G6 exige um leitor não técnico,
nomeado, que leia o `README.md` e o relatório de insights antes da entrega, com a incompreensão
dele registrada como defeito. Sem essa pessoa identificada, a verificação de narrativa não existe.
**Esta ata não pode declarar o portão totalmente fechado enquanto essa pendência estiver aberta** —
o restante dos critérios do G6 está satisfeito, e o projeto está pronto para essa última etapa
assim que a pessoa for indicada.

## Pendência 3 — reprodução em segunda máquina

O critério do portão é "reprodução completa em máquina limpa registrada". O que existe é a
execução na máquina de construção e, desde 04/12/2026, a reprodução a partir de um clone novo do
repositório na mesma máquina. Falta rodar `./tarefa tudo` e `./tarefa teste-ambiente` num segundo
computador e versionar o relatório.

## O que fica pronto para a entrega, assim que as pendências forem resolvidas

- `README.md` — achado no primeiro parágrafo, mapa de documentação completo, limitações e o que
  ficou aberto.
- `docs/09-reprodutibilidade.md` — passo a passo real, com tempos medidos e o que uma divergência
  de hash significa.
- `docs/06-dashboard.md` + `painel/esquema.md` — conteúdo e contrato do painel, prontos para
  montagem.
- `AUTORIZACAO.md` — cessão, sem documento pessoal.
- `dados/processados/4-publicacao/` — quatro tabelas, determinísticas, testadas.

---

*Nota de 04/12/2026.* Esta ata registra o que foi medido em 02/09/2026. A revisão de 04/12/2026
([`R7`](R7-revisao-de-dezembro.md)) refez parte dos números com definições corrigidas; onde os dois diferem, vale o da revisão.

*Nota de 05/12/2026 — Pendência 1 resolvida.* O painel foi montado no Looker Studio, em três
páginas, e está público em
<https://datastudio.google.com/reporting/53ed09c0-4ef7-4db6-9e26-dad22b58f937>. Conferido sem
login, número a número, contra `dados/processados/4-publicacao/`; a definição de cada elemento
está em `painel/esquema.md` e as capturas em `painel/capturas/`. O critério "o dashboard responde
à pergunta declarada e exibe o limite de escopo" passa a ✅: a página 3 traz Cooperativa Médica
com 1,73× [0,93–3,19] abaixo da linha do limiar. Seguem abertas as pendências 2 (leitor externo)
e 3 (segunda máquina).
