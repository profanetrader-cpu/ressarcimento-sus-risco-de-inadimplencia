"""Executa todo notebook de `notebooks/` e grava o resultado de volta no arquivo — RE3 e
G3 exigem notebook **executado**, não apenas presente. Sem interface do Jupyter: `nbclient`
roda o kernel registrado em tempo de construção (Containerfile) e grava as saídas no
próprio `.ipynb`, para que quem abrir o arquivo veja o resultado sem precisar rodar nada.
"""
from __future__ import annotations

from pathlib import Path

import nbformat
from nbclient import NotebookClient

from src.comum.config import RAIZ
from src.comum.registro import Execucao

NOTEBOOKS_DIR = RAIZ / "notebooks"


def executar(caminho: Path) -> None:
    nb = nbformat.read(caminho, as_version=4)
    # record_timing=False: sem carimbo de hora por célula, o arquivo reexecutado sobre
    # as mesmas tabelas sai idêntico — o notebook é versionado com as saídas.
    cliente = NotebookClient(nb, kernel_name="python3", timeout=600, record_timing=False,
                              resources={"metadata": {"path": str(RAIZ)}})
    cliente.execute()
    nbformat.write(nb, caminho)


def main() -> int:
    notebooks = sorted(NOTEBOOKS_DIR.glob("*.ipynb"))
    if not notebooks:
        print("[notebooks] nenhum notebook em notebooks/")
        return 0
    with Execucao("notebooks_executados") as execucao:
        for caminho in notebooks:
            execucao.entrada(caminho)
            executar(caminho)
            execucao.saida(caminho)
            execucao.evento("notebook executado", arquivo=caminho.name)
            print(f"[notebooks] executado: {caminho.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
