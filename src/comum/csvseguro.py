"""Leitura de CSV com as duas garantias que a fase de seleção aprendeu faltarem por
padrão: **nunca uma ferramenta de texto simples** (um `awk -F';'` corrompeu 7,5% das
linhas de um arquivo por causa de ';' dentro de campo com aspas) e **encoding nunca
suposto** — dois arquivos da Receita começavam em ASCII puro e só quebravam no primeiro
acento, no meio do arquivo, invisível a quem olha só os primeiros bytes.
"""
from __future__ import annotations

import codecs
from pathlib import Path

# Ordem de tentativa, do mais estrito ao mais permissivo. utf-8-sig primeiro: um BOM
# lido como utf-8 comum deixaria três bytes de lixo no primeiro nome de coluna.
CADEIA_DE_ENCODING = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]


def detectar_encoding(caminho: Path, bytes_amostra: int = 8_000_000) -> tuple[str, int]:
    """Tenta decodificar uma amostra grande do arquivo (não só os primeiros KB — a
    quebra pode estar a megabytes de distância) com cada encoding da cadeia, na ordem.
    Devolve o encoding e o deslocamento de byte onde ele foi validado."""
    with Path(caminho).open("rb") as f:
        amostra = f.read(bytes_amostra)
    for encoding in CADEIA_DE_ENCODING:
        try:
            # Decodificador incremental: a amostra pode terminar no meio de um caractere
            # de vários bytes, e isso não é erro de encoding — é o corte da amostra.
            codecs.getincrementaldecoder(encoding)(errors="strict").decode(amostra, final=False)
            return encoding, len(amostra)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("nenhum-encoding-da-cadeia", amostra, 0, 1,
                              f"nenhum encoding de {CADEIA_DE_ENCODING} decodifica a amostra")


def exigir_colunas(quadro, esperadas: list[str], origem: str) -> None:
    """Terceira garantia: o layout do arquivo é o do contrato. Coluna a menos ou a mais
    derruba a execução — desalinhada, ela viraria nulo em silêncio na conversão de tipo."""
    faltando = [c for c in esperadas if c not in quadro.columns]
    sobrando = [c for c in quadro.columns if c not in esperadas]
    if faltando or sobrando:
        raise ValueError(f"{origem}: layout fora do contrato — faltam {faltando}, "
                         f"sobram {sobrando}. Coluna desalinhada viraria nulo em silêncio.")
