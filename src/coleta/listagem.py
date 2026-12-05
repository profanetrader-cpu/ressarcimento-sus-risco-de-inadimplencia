"""Descoberta de arquivos por listagem HTML do servidor Apache do portal PDA.

O IEP publica um arquivo por competência, e a lista cresce a cada mês — hard-codar os
nomes seria pedir para o script mentir sobre o período assim que um mês novo sair.
"""
from __future__ import annotations

import re
import urllib.request

from src.comum.rede import AGENTE

_PADRAO_HREF = re.compile(r'href="([^"?][^"]*)"')


def listar_arquivos(url_diretorio: str, sufixo: str = ".csv") -> list[str]:
    """Nomes de arquivo (não URLs completas) listados no índice do diretório, na ordem
    em que o servidor os lista."""
    req = urllib.request.Request(url_diretorio, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=60) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    return [nome for nome in _PADRAO_HREF.findall(html) if nome.endswith(sufixo)]
