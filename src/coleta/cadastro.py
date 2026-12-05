"""Coleta do cadastro de operadoras — ativas e canceladas, dois CSVs soltos.

Ambos entram: a coorte do painel maduro (2015–2019) inclui operadoras que já cancelaram
o registro, e sem o cadastro de canceladas essas operadoras ficariam sem porte
observável só por terem saído do mercado — o próprio viés de seleção que a I4 vai testar.
"""
from __future__ import annotations

from datetime import datetime, timezone

from src.coleta.fontes_urls import CADOP_ATIVAS_URL, CADOP_CANCELADAS_URL
from src.comum.config import DADOS_BRUTOS
from src.comum.csvseguro import detectar_encoding
from src.comum.rede import baixar_arquivo
from src.comum.registro import resumo_arquivo
from src.comum.zipseguro import assinatura_suspeita

DESTINO_DIR = DADOS_BRUTOS / "cadastro"


def _baixar_um(url: str, nome_arquivo: str) -> dict:
    destino = DESTINO_DIR / nome_arquivo
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    r = baixar_arquivo(url, destino)
    if not r.completo:
        raise RuntimeError(f"{nome_arquivo}: download incompleto "
                            f"({r.bytes_obtidos}/{r.bytes_esperados} B) — {r.eventos[-2:]}")
    with destino.open("rb") as f:
        formato_suspeito = assinatura_suspeita(f.read(64))
    if formato_suspeito is not None:
        raise RuntimeError(f"{nome_arquivo}: conteúdo começa com assinatura de "
                            f"{formato_suspeito}, não texto — arquivo rejeitado")

    encoding, _ = detectar_encoding(destino)
    with destino.open("r", encoding=encoding, errors="strict") as f:
        colunas = f.readline().rstrip("\r\n").split(";")
    return {
        "caminho": str(destino.relative_to(DADOS_BRUTOS.parents[1])),
        "url": url,
        "bytes": r.bytes_obtidos,
        "sha256": resumo_arquivo(destino),
        "data_coleta_utc": agora,
        "encoding_detectado": encoding,
        "colunas": colunas,
    }


def coletar() -> dict:
    ativas = _baixar_um(CADOP_ATIVAS_URL, "Relatorio_cadop.csv")
    canceladas = _baixar_um(CADOP_CANCELADAS_URL, "Relatorio_cadop_canceladas.csv")
    return {
        "fonte": "cadastro",
        "arquivos": [ativas, canceladas],
        "situacoes": ["ativas", "canceladas"],
    }


if __name__ == "__main__":
    import json
    print(json.dumps(coletar(), ensure_ascii=False, indent=1, default=str))
