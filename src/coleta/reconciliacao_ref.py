"""Baixa o total acumulado que a própria ANS publica (`PDA_Cobranca_e_Arrecadacao_SUS`),
usado só para conferir a soma própria contra o número oficial (RQ3) — não é uma das
quatro fontes de modelagem, é a régua de conferência.
"""
from __future__ import annotations

from datetime import datetime, timezone

from src.coleta.fontes_urls import RECONCILIACAO_URL
from src.comum.config import DADOS_BRUTOS
from src.comum.csvseguro import detectar_encoding
from src.comum.rede import baixar_arquivo
from src.comum.registro import resumo_arquivo

DESTINO = DADOS_BRUTOS / "reconciliacao" / "PDA_Cobranca_e_Arrecadacao_SUS.csv"


def coletar() -> dict:
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    r = baixar_arquivo(RECONCILIACAO_URL, DESTINO)
    if not r.completo:
        raise RuntimeError(f"download incompleto ({r.bytes_obtidos}/{r.bytes_esperados} B)")
    encoding, _ = detectar_encoding(DESTINO)
    return {
        "fonte": "reconciliacao_oficial",
        "arquivos": [{
            "caminho": str(DESTINO.relative_to(DADOS_BRUTOS.parents[1])),
            "url": RECONCILIACAO_URL,
            "bytes": r.bytes_obtidos,
            "sha256": resumo_arquivo(DESTINO),
            "data_coleta_utc": agora,
            "encoding_detectado": encoding,
        }],
    }


if __name__ == "__main__":
    import json
    print(json.dumps(coletar(), ensure_ascii=False, indent=1, default=str))
