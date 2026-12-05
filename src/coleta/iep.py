"""Coleta do Índice de Efetivo Pagamento — CSVs soltos (sem ZIP), um arquivo por ano
para 2014–2019 e um por competência mensal a partir de 2020, listados dinamicamente no
índice do servidor porque a lista cresce a cada mês publicado.

Já se sabe, de inspeção manual do cabeçalho de amostras (viabilidade da fase de seleção),
que há **dois layouts**: os anuais (2014–2019) trazem 8 colunas em encoding não-UTF-8; os
mensais (2020 em diante) trazem 13 colunas, com campos entre aspas, em UTF-8. O scan de
cabeçalho abaixo confirma isso arquivo a arquivo em vez de supor.
"""
from __future__ import annotations

from datetime import datetime, timezone

from src.coleta.fontes_urls import IEP_DIRETORIO
from src.coleta.listagem import listar_arquivos
from src.comum.config import DADOS_BRUTOS
from src.comum.csvseguro import detectar_encoding
from src.comum.rede import baixar_arquivo
from src.comum.registro import resumo_arquivo
from src.comum.zipseguro import assinatura_suspeita

DESTINO_DIR = DADOS_BRUTOS / "iep"


def coletar() -> dict:
    nomes = sorted(listar_arquivos(IEP_DIRETORIO, sufixo=".csv"))
    if not nomes:
        raise RuntimeError("listagem do IEP devolveu zero arquivos — índice do servidor mudou?")

    arquivos = []
    cabecalhos = []
    for nome in nomes:
        url = IEP_DIRETORIO + nome
        destino = DESTINO_DIR / nome
        agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        r = baixar_arquivo(url, destino)
        if not r.completo:
            raise RuntimeError(f"{nome}: download incompleto "
                                f"({r.bytes_obtidos}/{r.bytes_esperados} B) — {r.eventos[-2:]}")

        with destino.open("rb") as f:
            formato_suspeito = assinatura_suspeita(f.read(64))
        if formato_suspeito is not None:
            raise RuntimeError(f"{nome}: conteúdo começa com assinatura de "
                                f"{formato_suspeito}, não texto — arquivo rejeitado")

        encoding, _ = detectar_encoding(destino)
        with destino.open("r", encoding=encoding, errors="strict") as f:
            primeira_linha = f.readline().rstrip("\r\n")
        colunas = [c.strip('"') for c in primeira_linha.split(";")]

        arquivos.append({
            "caminho": str(destino.relative_to(DADOS_BRUTOS.parents[1])),
            "url": url,
            "bytes": r.bytes_obtidos,
            "sha256": resumo_arquivo(destino),
            "data_coleta_utc": agora,
            "encoding_detectado": encoding,
        })
        cabecalhos.append({"arquivo": nome, "encoding": encoding, "colunas": colunas})

    assinaturas = {tuple(c["colunas"]) for c in cabecalhos}
    return {
        "fonte": "iep",
        "arquivos": arquivos,
        "cabecalhos": cabecalhos,
        "safras_de_esquema_distintas": len(assinaturas),
        "layouts": sorted({tuple(c["colunas"]) for c in cabecalhos}, key=str),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(coletar(), ensure_ascii=False, indent=1, default=str))
