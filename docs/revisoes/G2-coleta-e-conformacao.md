# Ata do portão G2 — Coleta, congelamento e conformação

**Iteração:** I1 · **Data:** 02/09/2026 · **Resultado: APROVADO**

## Critérios (plano §5)

| Critério | Situação | Evidência |
|---|---|---|
| `MANIFESTO.md` completo | ✅ | `dados/brutos/MANIFESTO.md` — 131 arquivos nas 4 fontes + 1 de referência de reconciliação |
| Snapshot publicado em destino durável (ADR-003 item 3) | ✅ | `dados/instantaneo/` — versionado no próprio repositório, não em serviço externo (decisão registrada em ADR-003, revisada nesta iteração). Único arquivo acima de 100 MiB (o ZIP do ressarcimento, ≈408 MiB) fatiado em 5 pedaços por `src/comum/fatiar.py`; os outros 130 cabem inteiros. **Testado de verdade**: o ZIP original foi apagado de `dados/brutos/` e restaurado por `./tarefa restaurar-instantaneo` com hash SHA-256 idêntico ao byte |
| CRC-32 por membro contra o diretório central | ✅ | `zipfile.testzip()` em todo ZIP (ressarcimento + 43 DIOPS); zero falhas |
| Tipo do membro validado (não é outro formato disfarçado) | ✅ | `comum.zipseguro.assinatura_suspeita()` — checado nos 4 coletores; defeito real encontrado e corrigido nesta iteração (§ desafios técnicos #4 é sobre esquema, este é sobre conteúdo — ambos vêm da mesma auditoria) |
| `0xFFFFFFFF` tratado como marcador de ZIP64, nunca tamanho | ✅ | Resolvido pela biblioteca padrão `zipfile`, não por parser manual — decisão justificada em `comum/zipseguro.py` |
| Download em série, resumível, tamanho exato como parada | ✅ | `comum/rede.py::baixar_arquivo` — paralelismo 1, `Range` HTTP, sem uso do status HTTP como prova |
| Banda medida contra host neutro antes de culpar a fonte | ✅ (mecanismo pronto; não acionado) | `comum/rede.py::medir_banda_referencia()` — dispara automaticamente se o throughput cair abaixo de 200 KB/s; não disparou nesta coleta (throughput real ficou acima do limiar o tempo todo) |
| Header de todos os arquivos da série varrido | ✅ | 25 + 43 + 85 + 2 cabeçalhos lidos individualmente, não só as pontas — foi assim que o schema drift real do DIOPS e do IEP apareceu |
| Nenhum CSV lido por ferramenta de texto simples | ✅ | `pandas.read_csv` / `csv` da biblioteca padrão em todo lugar; nenhum `awk`/`cut` |
| Encoding com queda declarada em tempo de execução | ✅ | `comum/csvseguro.py` — cadeia `utf-8-sig → utf-8 → cp1252 → latin-1`; ressarcimento e IEP antigos caem para `cp1252`, registrado no log da conformação |
| Deduplicação pela chave da cobrança concluída | ✅ | `NUMERO_GRU` — 10.507.502 linhas de atendimento → 148.468 GRUs; verificado (não suposto) que nenhuma mistura operadora, 69 (0,046%) cruzam ano — ADR-004 corrigido |
| Reconciliação acumulada, cobrado e pago, contra oficial | ✅ | Cobrado: −0,0203%. Pago: −0,0112%. `relatorios/tabelas/reconciliacao.csv` |
| Tabela de volume por fonte publicada | ✅ | `relatorios/tabelas/volume-por-fonte.csv` — bytes brutos; contagem de linhas conformadas no log de execução e em `docs/03-fontes-e-coleta.md` §5 |
| Parcela do valor cobrado que excede a soma dos atendimentos, declarada com destaque | ⏭️ **adiado para I3** | Requer a métrica por GRU vs. soma de `VALOR_ATENDIMENTO` por GRU — cálculo de negócio, fora do escopo de "tipo, chave e deduplicação" da I1; registrado aqui para não ser esquecido (RQ11) |
| Quebras de monotonicidade do IEP, tratamento definido e registrado | ✅ | 6.099 quebras em 1.256 operadoras — contadas e marcadas em `1-conformado/iep/indice.parquet`, política registrada em `docs/03-fontes-e-coleta.md` §4 e ADR-005 |

## Catorze critérios passam, um é adiado

Catorze dos quinze passam com evidência real, contra dado baixado agora do portal da ANS — não
reaproveitado de fase anterior. O décimo quinto (parcela do valor cobrado acima da
soma dos atendimentos, declarada com destaque) é adiado para a I3 por decisão de escopo, não por
lacuna de execução: a I1 entrega tipo, chave e deduplicação; o cálculo em si é métrica, e fica
registrado na tabela acima para não ser esquecido (RQ11).

## Como a publicação do snapshot foi resolvida

A redação original do ADR-003 previa "armazenamento de objetos ou release de arquivos grandes" —
um destino externo, que exigiria conta e credencial em outro serviço.
Decisão tomada nesta iteração: publicar dentro do próprio repositório, em
`dados/instantaneo/`, fatiando em pedaços de até ~86 MiB o único arquivo que passa do limite de
100 MiB do GitHub (o ZIP do ressarcimento, ≈408 MiB → 5 pedaços; os outros 130 arquivos cabem
inteiros). `./tarefa restaurar-instantaneo` remonta e confere o SHA-256 contra o registrado em
`dados/instantaneo/indice.json`, falhando alto se divergir — o mesmo comportamento de queda que o
ADR já previa. **Testado de verdade, não só implementado**: o ZIP original foi apagado de
`dados/brutos/` e a restauração produziu um arquivo com hash idêntico ao original, byte a byte.
Detalhe completo em ADR-003, revisado nesta iteração.

## Quatro defeitos encontrados e corrigidos nesta iteração

Detalhados em [`../08-desafios-tecnicos.md`](../08-desafios-tecnicos.md): uma lacuna real de fonte
(HTTP 404 tratado como ausência, não como falha), um formato de data que muda no meio da série
(corrigido para converter por arquivo, antes de concatenar — pego **antes** de rodar contra o dado
real, por inspeção direta do ZIP baixado), uma invariante do ADR-004 que era quase, não
totalmente, verdadeira (corrigida para declarar a exceção medida), e um artefato de aspas que
inflava a contagem de safras do DIOPS de 2 para 4 (a checagem de assinatura de conteúdo binário
disfarçado, RQ2, tinha o mesmo problema — implementada mas nunca chamada pelos coletores; corrigido
e revalidado contra o dado real antes desta ata).

## Validação cruzada com a fase de seleção

Números reconstruídos do zero nesta iteração batem, ao centavo em alguns casos, com os já
registrados na fase de seleção (linha de base em `docs/07-selecao-do-problema.md` §6):
10.507.502 linhas de atendimento, 148.468 GRUs distintas, 227.406 linhas de IEP, reconciliação do
cobrado em −0,02%. É evidência de que o pipeline de produção reconstrói o achado em vez de
reencená-lo — a garantia que `docs/07-selecao-do-problema.md` §6 promete e que só se prova rodando.

## Pendências levadas para a I2

- Parcela do valor cobrado acima da soma dos atendimentos — cálculo de negócio, entra com a métrica na I3, mas a **declaração com destaque** é obrigação de I1/I3 conforme RQ11; registrada aqui para rastreio.
- `dados/catalogo/linhagem.md` (RQ16) — de qual arquivo bruto vem cada campo do **painel**, que só existe a partir da I2; o dicionário de dados desta iteração (`dados/catalogo/dicionario-de-dados.md`) já cobre a linhagem das quatro fontes conformadas.

---

*Nota de 04/12/2026.* Esta ata registra o que foi medido em 02/09/2026. A revisão de 04/12/2026
([`R7`](R7-revisao-de-dezembro.md)) refez parte dos números com definições corrigidas; onde os dois diferem, vale o da revisão — em particular a contagem de quebras do IEP, as linhas do DIOPS e o encoding por arquivo.
