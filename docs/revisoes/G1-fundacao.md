# Ata do portão G1 — Fundação

**Iteração:** I0 · **Data:** 02/09/2026 · **Resultado: APROVADO**

## Critérios

| Critério | Situação | Evidência |
|---|---|---|
| De clone limpo, um comando reconstrói a figura | ✅ | `./tarefa tudo` → `relatorios/figuras/i0-fatia-vertical.png` |
| Nenhum caminho absoluto no código | ✅ | Tudo derivado de `src/comum/config.RAIZ`; verificação `caminho_relativo_nao_vaza` |
| Contêiner sobe sem intervenção manual | ✅ | Imagem construída sozinha na primeira execução, etiquetada pelo resumo da receita |
| A verificação falha alto com dado inválido | ✅ | 6 de 6 verificações, incluindo `assercao_falha_alto` |
| Reexecução não refaz trabalho concluído | ✅ | Segunda chamada de `./tarefa fatia` responde "saída atualizada; nada a fazer" |
| `logs/` registra versões, resumos, semente e duração | ✅ | `logs/*.json`, com SHA-256 de entrada e saída |
| Execução simultânea na mesma pasta é impedida | ✅ | Segunda execução recusada com código 75 |
| Teste de ambiente roda e grava relatório | ✅ | `relatorios/ambiente/20260902T044953.476Z__3d621a71.md`, 7 de 7 passos |

## Quatro defeitos encontrados e corrigidos nesta iteração

Registrados porque são matéria-prima de `08-desafios-tecnicos.md`, e porque três deles só
aparecem quando o código roda de verdade.

**1. `make` não existe em toda máquina.** O plano previa `make tudo` como ponto de entrada. A
máquina de desenvolvimento não tem `make` instalado. Exigi-lo acrescentaria dependência de
hospedeiro sem ganho: tudo roda no contêiner de qualquer forma. O ponto de entrada passou a ser
`./tarefa`, em bash, e o `Makefile` ficou como encaminhamento para quem prefere `make`.

**2. Mapeamento de usuário não pode ser fixo.** Rodar o contêiner com `--user 1000:1000` falhou com
erro de permissão ao gravar no volume. Sob Podman sem privilégio de root, o usuário do hospedeiro
**já é remapeado** para a raiz do espaço de nomes — pedir o identificador do hospedeiro cria um
processo que não é dono de nada. Sob Docker o oposto seria verdadeiro. O usuário passou a ser
escolhido conforme o motor.

**3. O registro de execução mascarava a exceção original.** Ao gravar o log dentro do `__exit__`
do contexto, uma falha ali **substituía** a exceção do corpo. Foi exatamente o que aconteceu: o erro
de permissão no log escondeu que nada havia sido gravado. A gravação do registro passou a ser
tolerante a falha, avisando em vez de propagar — um instrumento de observação não pode destruir o
que observa.

**4. Dois defeitos no próprio teste de ambiente.** A memória total saía nula, porque
`/etc/os-release` usa `=` e `/proc/meminfo` usa `:`, e o separador estava fixo. E o deslocamento de
fuso saía sempre `+0000`, porque o contêiner roda em UTC de propósito e não enxerga o fuso do
hospedeiro — passou a ser recebido por variável de ambiente.

## Decisão de rótulo SELinux

O volume é montado com `:z` (compartilhado) e não `:Z` (exclusivo). Com `:Z`, o segundo contêiner
que monta a mesma pasta a reetiqueta com suas próprias categorias e o primeiro perde acesso no meio
da execução. A trava de execução única continua existindo, porque ela resolve outro problema:
corrida entre dois pipelines gravando as mesmas saídas.

## Pendências levadas para a I1

- `config/fontes.yml` tem URL e resumo nulos de propósito: são preenchidos no congelamento.
- `dados/brutos/MANIFESTO.md` não existe até haver instantâneo.
- O teste de ambiente tem **uma** máquina registrada; a promessa de reprodutibilidade exige mais.

---

*Nota de 04/12/2026.* Nesta data `./tarefa tudo` passou a reproduzir o projeto inteiro; a fatia
vertical desta iteração roda por `./tarefa fatia`. O critério "de clone limpo" foi testado de fato
só na revisão de dezembro, e falhava: ver [`R7`](R7-revisao-de-dezembro.md).
