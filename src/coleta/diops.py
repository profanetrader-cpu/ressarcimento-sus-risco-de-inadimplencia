"""Coleta do DIOPS — demonstrações contábeis trimestrais, 2015–2025: 44 ZIPs (11 anos ×
4 trimestres), um membro CSV cada. É a fonte da receita anual (ADR-004) — sem ela a
carga não tem denominador.

Paralelismo 1 (série), como toda coleta deste projeto: quatro downloads simultâneos
derrubaram uma fonte pública em silêncio na fase de seleção.

**Lacuna real na série.** `3T2017.zip` devolve HTTP 404 do próprio portal — não é falha de
rede, é ausência real no acervo da ANS (confirmado por HEAD isolado, repetido). Um 404 é
tratado como lacuna declarada e a coleta segue para o próximo trimestre; qualquer outro
código de erro continua interrompendo a coleta, porque só o 404 tem essa leitura
inequívoca de "não existe" — os demais podem ser intermitência.
"""
from __future__ import annotations

import urllib.error
import zipfile
from datetime import datetime, timezone

from src.coleta.fontes_urls import DIOPS_ANOS, DIOPS_TRIMESTRES, diops_url
from src.comum.config import DADOS_BRUTOS
from src.comum.rede import baixar_arquivo
from src.comum.registro import resumo_arquivo
from src.comum.zipseguro import assinatura_suspeita, inspecionar, testar_crc

DESTINO_DIR = DADOS_BRUTOS / "diops"


def coletar() -> dict:
    arquivos = []
    cabecalhos = []
    lacunas = []
    for ano in DIOPS_ANOS:
        for trimestre in DIOPS_TRIMESTRES:
            url = diops_url(ano, trimestre)
            destino = DESTINO_DIR / str(ano) / f"{trimestre}T{ano}.zip"
            agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
            try:
                r = baixar_arquivo(url, destino)
            except urllib.error.HTTPError as falha:
                if falha.code == 404:
                    lacunas.append({"ano": ano, "trimestre": trimestre, "url": url})
                    continue
                raise
            if not r.completo:
                raise RuntimeError(f"{destino.name}: download incompleto "
                                    f"({r.bytes_obtidos}/{r.bytes_esperados} B) — {r.eventos[-2:]}")
            ruim = testar_crc(destino)
            if ruim is not None:
                raise RuntimeError(f"{destino.name}: CRC-32 não confere para '{ruim}'")

            membros = inspecionar(destino)
            with zipfile.ZipFile(destino) as zf:
                nome_membro = membros[0]["nome"]
                with zf.open(nome_membro) as f:
                    amostra = f.read(4000)
            formato_suspeito = assinatura_suspeita(amostra)
            if formato_suspeito is not None:
                raise RuntimeError(f"{destino.name}: conteúdo começa com assinatura de "
                                    f"{formato_suspeito}, não texto — membro rejeitado")
            for encoding in ("utf-8", "cp1252", "latin-1"):
                try:
                    linha = amostra.decode(encoding).splitlines()[0]
                    break
                except (UnicodeDecodeError, IndexError):
                    continue
            else:
                linha = ""

            arquivos.append({
                "caminho": str(destino.relative_to(DADOS_BRUTOS.parents[1])),
                "url": url,
                "bytes": r.bytes_obtidos,
                "sha256": resumo_arquivo(destino),
                "data_coleta_utc": agora,
                "ano": ano,
                "trimestre": trimestre,
            })
            cabecalhos.append({
                "ano": ano, "trimestre": trimestre, "membro": nome_membro,
                "colunas": [c.strip('"') for c in linha.split(";")],
            })

    assinaturas = {tuple(c["colunas"]) for c in cabecalhos}
    return {
        "fonte": "diops",
        "arquivos": arquivos,
        "cabecalhos": cabecalhos,
        "safras_de_esquema_distintas": len(assinaturas),
        "layouts": sorted({tuple(c["colunas"]) for c in cabecalhos}, key=str),
        "lacunas_404": lacunas,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(coletar(), ensure_ascii=False, indent=1, default=str))
