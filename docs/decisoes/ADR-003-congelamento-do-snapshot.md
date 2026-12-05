# ADR-003 — Congelamento e distribuição do snapshot

**Status:** aceito · **Data:** 01/09/2026

## Contexto

O portal da ANS **reescreve os arquivos no lugar**, sem versionamento upstream: o mesmo endereço
devolve conteúdo diferente conforme a data. O arquivo de ressarcimento sozinho tem centenas de
megabytes. *(Na data desta decisão a estimativa, herdada da fase de seleção, era de mais de
3 GB de bruto descompactado; o congelamento da I1 mediu **757 MiB** nos arquivos como a fonte os
serve — tamanho que cabe num repositório, e mudou o item 3 abaixo.)*

Isso cria uma contradição que precisa ser resolvida explicitamente, sob pena de a promessa de
reprodutibilidade ser falsa: **não é possível versionar o dado, e recoletá-lo não devolve os mesmos
bytes.**

## Decisão

1. **O snapshot é congelado uma vez**, na iteração I1, e `dados/brutos/` torna-se imutável.
2. **`MANIFESTO.md` é o contrato**: para cada arquivo, origem, data de coleta, tamanho em bytes e
   hash. Ele **é versionado**; os dados brutos de trabalho, em `dados/brutos/`, não.
3. **O snapshot é publicado em destino durável — dentro do próprio repositório**, em
   `dados/instantaneo/`, e não em serviço externo. Cada arquivo acima do limite de 100 MiB do
   GitHub é fatiado (`src/comum/fatiar.py`) em pedaços de até ~86 MiB — só o ZIP do
   ressarcimento passa disso (≈408 MiB → 5 pedaços); os outros arquivos cabem inteiros.
   `dados/instantaneo/indice.json` lista cada arquivo original com seu hash. A redação original
   previa "armazenamento de objetos ou release de arquivos grandes", que exigiria conta e
   credencial externas sem vantagem sobre versionar junto do código: quem clona recebe o dado
   que gerou os números, sem depender de um segundo serviço estar no ar.
4. **A reprodução confere o hash e para se divergir.** `./tarefa restaurar-instantaneo` remonta os
   pedaços, recalcula o SHA-256 do arquivo inteiro e compara contra `indice.json`; diverge, a
   execução para com mensagem explícita em vez de seguir e produzir outro número. A conferência
   vale também para arquivo que já esteja em `dados/brutos/`: tamanho igual não é prova de
   conteúdo igual. `./tarefa congelar` recusa sobrescrever um instantâneo já congelado sem
   `--recongelar`. Testado nesta iteração: o ZIP do ressarcimento foi apagado de `dados/brutos/` e restaurado a
   partir dos 5 pedaços com hash byte a byte idêntico ao original.
5. `dados/brutos/amostra/` contém a fatia mínima da I0, está **fora do congelamento** e é
   descartável — existe para provar a arquitetura antes de haver snapshot.

## Consequências

**A reprodutibilidade passa a ser verdadeira e verificável**, com uma condição declarada: reproduzir
exige o snapshot, e o caminho para obtê-lo está documentado em `09-reprodutibilidade.md`.

Se o destino durável ficar indisponível, a reprodução continua possível recoletando da fonte — e
**o manifesto avisará** que os bytes mudaram, o que é o comportamento correto: o resultado passa a
ser de outro snapshot, e isso precisa ser sabido, não descoberto.
