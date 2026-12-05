"""Publicação e restauração do instantâneo bruto — o "destino durável" do ADR-003.

`dados/instantaneo/` fica dentro do próprio repositório, e não em serviço externo, com o
único arquivo acima de 100 MiB fatiado em pedaços (`comum/fatiar.py`) para caber no
limite do GitHub. `dados/brutos/` continua sendo a cópia de trabalho, fora do
versionamento — o que muda é que existe uma cópia versionada para restaurar dela em vez
de sempre recoletar da fonte viva, que pode reescrever os arquivos no lugar.

    ./tarefa publicar-instantaneo    dados/brutos/ -> dados/instantaneo/ (fatiado)
    ./tarefa restaurar-instantaneo   dados/instantaneo/ -> dados/brutos/ (com hash conferido)

A restauração confere o SHA-256 de **todo** arquivo contra `indice.json` — inclusive dos
que já estão em `dados/brutos/`. Tamanho igual não é prova de conteúdo igual: um arquivo
local corrompido ou de outra coleta, com o mesmo número de bytes, passaria por uma
conferência só de tamanho e produziria números de outro instantâneo em silêncio.
"""
from __future__ import annotations

import json

from src.comum.config import DADOS_BRUTOS, RAIZ
from src.comum.fatiar import fatiar, remontar
from src.comum.registro import Execucao, resumo_arquivo

INSTANTANEO_DIR = RAIZ / "dados" / "instantaneo"
INDICE = INSTANTANEO_DIR / "indice.json"
VOLUME_TABELA = RAIZ / "relatorios" / "tabelas" / "volume-por-fonte.csv"

FONTES_A_PUBLICAR = ["ressarcimento", "diops", "iep", "cadastro", "reconciliacao"]


def _arquivos_brutos() -> list:
    arquivos = []
    for fonte in FONTES_A_PUBLICAR:
        base = DADOS_BRUTOS / fonte
        if not base.is_dir():
            continue
        arquivos.extend(sorted(p for p in base.rglob("*") if p.is_file()))
    return arquivos


def publicar() -> dict:
    entradas = []
    for caminho in _arquivos_brutos():
        relativo = caminho.relative_to(DADOS_BRUTOS)
        destino_dir = INSTANTANEO_DIR / relativo.parent
        resultado = fatiar(caminho, destino_dir)
        entradas.append({
            "caminho_em_brutos": str(relativo),
            "sha256": resultado["sha256"],
            "bytes": resultado["bytes"],
            "fatiado": resultado["fatiado"],
        })

    INSTANTANEO_DIR.mkdir(parents=True, exist_ok=True)
    INDICE.write_text(json.dumps({"arquivos": entradas}, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    return {"arquivos_publicados": len(entradas),
            "bytes_totais": sum(e["bytes"] for e in entradas)}


def _escrever_tabela_de_volume(arquivos: list) -> None:
    """Reconstrói relatorios/tabelas/volume-por-fonte.csv a partir do índice.

    `congelar()` escreve essa tabela como efeito colateral da coleta viva; quem restaura do
    instantâneo (sem rede) nunca passa por `congelar()`, então sem isto a tabela fica ausente
    e `publicar-tabelas` recusa rodar. A fonte de cada entrada é o primeiro segmento de
    `caminho_em_brutos` (`dados/brutos/<fonte>/...`), o mesmo agrupamento de `FONTES_A_PUBLICAR`.
    """
    por_fonte = {}
    for entrada in arquivos:
        fonte = entrada["caminho_em_brutos"].split("/", 1)[0]
        grupo = por_fonte.setdefault(fonte, {"arquivos": 0, "bytes": 0})
        grupo["arquivos"] += 1
        grupo["bytes"] += entrada["bytes"]

    linhas = ["fonte,arquivos,bytes,mebibytes"]
    for fonte in FONTES_A_PUBLICAR:
        if fonte not in por_fonte:
            continue
        grupo = por_fonte[fonte]
        linhas.append(f"{fonte},{grupo['arquivos']},{grupo['bytes']},"
                       f"{grupo['bytes'] / 1_048_576:.2f}")
    VOLUME_TABELA.parent.mkdir(parents=True, exist_ok=True)
    VOLUME_TABELA.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def restaurar() -> dict:
    if not INDICE.exists():
        raise RuntimeError("dados/instantaneo/indice.json ausente — rode "
                            "'publicar-instantaneo' antes, ou recolete da fonte com 'congelar'")
    indice = json.loads(INDICE.read_text(encoding="utf-8"))

    restaurados, ja_presentes, substituidos = 0, 0, 0
    for entrada in indice["arquivos"]:
        destino = DADOS_BRUTOS / entrada["caminho_em_brutos"]
        if destino.exists():
            if resumo_arquivo(destino) == entrada["sha256"]:
                ja_presentes += 1
                continue
            # Presente, mas com outro conteúdo: é substituído pelo do instantâneo, e a
            # substituição é contada — nunca aceita em silêncio, nunca apagada em silêncio.
            substituidos += 1
        # Remonta ao lado e só troca de nome depois de o hash conferir: uma remontagem
        # divergente nunca chega a ocupar o lugar do arquivo bruto.
        temporario = destino.with_name(destino.name + ".remontando")
        sha_obtido = remontar(INSTANTANEO_DIR / destino.relative_to(DADOS_BRUTOS).parent,
                               destino.name, temporario)
        if sha_obtido != entrada["sha256"]:
            temporario.unlink(missing_ok=True)
            raise RuntimeError(
                f"{entrada['caminho_em_brutos']}: hash remontado ({sha_obtido[:16]}…) não "
                f"bate com o hash publicado ({entrada['sha256'][:16]}…) — instantâneo "
                "divergente, execução interrompida em vez de seguir com dado errado"
            )
        temporario.replace(destino)
        restaurados += 1
    _escrever_tabela_de_volume(indice["arquivos"])
    return {"restaurados": restaurados, "ja_presentes_com_hash_conferido": ja_presentes,
            "substituidos_por_hash_divergente": substituidos,
            "total": len(indice["arquivos"])}


def main() -> int:
    import sys
    modo = sys.argv[1] if len(sys.argv) > 1 else "publicar"
    with Execucao(f"i1_instantaneo_{modo}") as execucao:
        if modo == "publicar":
            resultado = publicar()
            execucao.saida(INDICE)
        elif modo == "restaurar":
            resultado = restaurar()
            execucao.saida(VOLUME_TABELA)
        else:
            raise SystemExit(f"modo desconhecido: {modo} (use 'publicar' ou 'restaurar')")
        execucao.evento({"publicar": "instantâneo publicado",
                         "restaurar": "instantâneo restaurado"}[modo], **resultado)
        print(f"[instantaneo] {modo}: {resultado}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
