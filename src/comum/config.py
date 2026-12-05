"""Acesso à configuração e aos caminhos do projeto.

Nenhum caminho absoluto no código: tudo é derivado da raiz do repositório, para que o
projeto funcione em qualquer máquina e para que nenhum caminho de máquina de
desenvolvimento vaze para relatório ou log.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]

DADOS_BRUTOS = RAIZ / "dados" / "brutos"
AMOSTRA = DADOS_BRUTOS / "amostra"
CONFORMADO = RAIZ / "dados" / "processados" / "1-conformado"
INTEGRADO = RAIZ / "dados" / "processados" / "2-integrado"
ANALITICO = RAIZ / "dados" / "processados" / "3-analitico"
PUBLICACAO = RAIZ / "dados" / "processados" / "4-publicacao"
FIGURAS = RAIZ / "relatorios" / "figuras"
TABELAS = RAIZ / "relatorios" / "tabelas"
AMBIENTE = RAIZ / "relatorios" / "ambiente"
LOGS = RAIZ / "logs"


@lru_cache(maxsize=None)
def parametros() -> dict:
    with (RAIZ / "config" / "parametros.yml").open(encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache(maxsize=None)
def fontes() -> dict:
    with (RAIZ / "config" / "fontes.yml").open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def relativo(caminho: Path | str) -> str:
    """Caminho relativo à raiz do projeto — o único formato que pode ir para log ou
    relatório, porque caminho absoluto carrega o nome do usuário da máquina."""
    try:
        return str(Path(caminho).resolve().relative_to(RAIZ))
    except ValueError:
        return Path(caminho).name
