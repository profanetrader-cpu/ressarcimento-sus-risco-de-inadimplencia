#!/usr/bin/env bash
# Ponto único de entrada. Nada roda no hospedeiro: toda tarefa de ./tarefa passa por aqui.
#
#   container/executar.sh <comando> [args...]
#   container/executar.sh python -m src.analise.metrica_efeito
#   container/executar.sh --shell
#
# Três decisões estão embutidas aqui, e cada uma custou um incidente na fase anterior:
#
#  1. Rótulo SELinux ":z" (compartilhado), e não ":Z" (exclusivo). Com ":Z" o segundo
#     contêiner que monta a mesma pasta a REETIQUETA com suas próprias categorias, e o
#     primeiro perde acesso no meio da execução — com sintoma enganoso: erro de permissão
#     numa leitura que funcionava, e listagem enxergando menos arquivos do que existem.
#  2. Trava de execução única por pasta. O ":z" resolve o rótulo, não a corrida: dois
#     pipelines gravando as mesmas saídas continuam sendo um problema de dado.
#  3. Mapeamento de usuário DEPENDENTE DO MOTOR, e não fixo. Sob Podman sem privilégio
#     de root, o usuário do hospedeiro já é remapeado para a raiz do espaço de nomes:
#     pedir "--user 1000:1000" cria um processo que não é dono de nada e falha ao
#     escrever no volume. Sob Docker, o oposto: rodar como raiz produz arquivos de dono
#     root no hospedeiro. Por isso o usuário é escolhido conforme o motor.
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGEM="${IMAGEM_PROJETO:-ressarcimento-sus:local}"
MOTOR="${MOTOR_CONTAINER:-podman}"
TRAVA="$RAIZ/.execucao.lock"

command -v "$MOTOR" >/dev/null 2>&1 || { echo "ERRO: motor de contêiner '$MOTOR' não encontrado." >&2; exit 127; }

# Reconstrói a imagem quando a receita muda. A etiqueta guarda o resumo da receita,
# então mudar o Containerfile ou os requisitos invalida a imagem sem intervenção manual.
RECEITA_HASH="$(cat "$RAIZ/container/Containerfile" "$RAIZ/container/requisitos.txt" | sha256sum | cut -c1-12)"
IMAGEM_TAG="${IMAGEM%%:*}:$RECEITA_HASH"
if ! "$MOTOR" image inspect "$IMAGEM_TAG" >/dev/null 2>&1; then
  echo "[ambiente] construindo $IMAGEM_TAG ..." >&2
  "$MOTOR" build -q -t "$IMAGEM_TAG" -f "$RAIZ/container/Containerfile" "$RAIZ/container" >&2
fi

if [ "${1:-}" = "--shell" ]; then set -- bash; fi
[ $# -eq 0 ] && { sed -n '2,20p' "$0" | sed 's/^# \?//'; exit 1; }

# Podman sem privilégio: a raiz do contêiner mapeia para o usuário do hospedeiro, e é
# assim que o arquivo gravado sai com o dono correto. Docker: usuário do hospedeiro.
if [ "$(basename "$MOTOR")" = "podman" ] && [ "$(id -u)" -ne 0 ]; then
  USUARIO="0:0"
else
  USUARIO="$(id -u):$(id -g)"
fi

executar() {
  exec "$MOTOR" run --rm -i \
    --user "$USUARIO" \
    --env HOME=/tmp --env PYTHONPATH=/trabalho --env TZ=UTC \
    --env DESLOCAMENTO_HOSPEDEIRO="$(date +%z)" \
    --volume "$RAIZ":/trabalho:z \
    --workdir /trabalho \
    "$IMAGEM_TAG" "$@"
}

if command -v flock >/dev/null 2>&1; then
  exec 9>"$TRAVA"
  if ! flock -n 9; then
    echo "ERRO: já existe uma execução em andamento nesta pasta." >&2
    echo "      Duas execuções simultâneas sobre o mesmo volume disputam as saídas." >&2
    exit 75
  fi
  executar "$@"
else
  echo "AVISO: 'flock' indisponível; seguindo sem trava de execução única." >&2
  executar "$@"
fi
