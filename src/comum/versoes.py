"""Versões das bibliotecas dentro do contêiner. Alvo `make versoes`."""
from __future__ import annotations

import importlib
import platform

BIBLIOTECAS = ["pandas", "numpy", "pyarrow", "matplotlib", "yaml"]


def coletar() -> dict[str, str]:
    versoes = {"python": platform.python_version()}
    for nome in BIBLIOTECAS:
        try:
            modulo = importlib.import_module(nome)
            versoes[nome] = getattr(modulo, "__version__", "desconhecida")
        except ImportError:
            versoes[nome] = "ausente"
    return versoes


if __name__ == "__main__":
    for nome, versao in coletar().items():
        print(f"{nome:12} {versao}")
