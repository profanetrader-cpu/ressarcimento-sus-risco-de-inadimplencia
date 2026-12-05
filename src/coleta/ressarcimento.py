"""Coleta da base de Ressarcimento ao SUS — um único ZIP, 25 membros (um por ano,
2001–2025), servido pelo portal PDA da ANS.

Integridade na origem (RQ2): o ZIP inteiro precisa ser baixado (todos os 25 anos entram
no escopo — não há economia de banda em baixar por `Range` como a fase de seleção fez
para pegar um ano isolado), mas a validação usa `zipfile` da biblioteca padrão, que
resolve ZIP64 e CRC-32 por membro sem parser escrito à mão (ver `comum/zipseguro.py`).
"""
from __future__ import annotations

import zipfile
from datetime import datetime, timezone

from src.coleta.fontes_urls import RESSARCIMENTO_URL
from src.comum.config import DADOS_BRUTOS
from src.comum.csvseguro import detectar_encoding
from src.comum.rede import baixar_arquivo
from src.comum.registro import resumo_arquivo
from src.comum.zipseguro import assinatura_suspeita, inspecionar, testar_crc

DESTINO_DIR = DADOS_BRUTOS / "ressarcimento"
ARQUIVO_ZIP = DESTINO_DIR / "ressarc_SUS_operadora_plano.zip"


def coletar() -> dict:
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    resultado_download = baixar_arquivo(RESSARCIMENTO_URL, ARQUIVO_ZIP)
    if not resultado_download.completo:
        raise RuntimeError(
            f"download incompleto: {resultado_download.bytes_obtidos} de "
            f"{resultado_download.bytes_esperados} bytes — {resultado_download.eventos[-3:]}"
        )

    membro_ruim = testar_crc(ARQUIVO_ZIP)
    if membro_ruim is not None:
        raise RuntimeError(f"CRC-32 não confere para o membro '{membro_ruim}' — "
                            "download corrompido, não gravado como bruto válido")

    membros = inspecionar(ARQUIVO_ZIP)

    # Header de TODOS os membros, não só do primeiro e do último — uma safra de esquema
    # diferente no meio da série é invisível a quem só compara as pontas.
    cabecalhos = []
    with zipfile.ZipFile(ARQUIVO_ZIP) as zf:
        for m in membros:
            with zf.open(m["nome"]) as f:
                amostra = f.read(8000)
            formato_suspeito = assinatura_suspeita(amostra)
            if formato_suspeito is not None:
                raise RuntimeError(f"{m['nome']}: conteúdo começa com assinatura de "
                                    f"{formato_suspeito}, não texto — membro rejeitado")
            for encoding in ("utf-8", "cp1252", "latin-1"):
                try:
                    linha = amostra.decode(encoding).splitlines()[0]
                    break
                except (UnicodeDecodeError, IndexError):
                    continue
            else:
                linha = ""
            cabecalhos.append({
                "membro": m["nome"],
                "colunas": linha.split(";") if ";" in linha else linha.split(","),
                "zip64": m["zip64"],
            })

    assinaturas = {tuple(c["colunas"]) for c in cabecalhos}

    return {
        "fonte": "ressarcimento",
        "arquivos": [{
            "caminho": str(ARQUIVO_ZIP.relative_to(DADOS_BRUTOS.parents[1])),
            "url": RESSARCIMENTO_URL,
            "bytes": resultado_download.bytes_obtidos,
            "sha256": resumo_arquivo(ARQUIVO_ZIP),
            "data_coleta_utc": agora,
            "throughput_bps": resultado_download.bps_medido,
            "tentativas": resultado_download.tentativas,
        }],
        "membros_zip": membros,
        "cabecalhos_por_membro": cabecalhos,
        "safras_de_esquema_distintas": len(assinaturas),
        "crc32_ok": True,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(coletar(), ensure_ascii=False, indent=1, default=str))
