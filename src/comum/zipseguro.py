"""Inspeção de ZIP, para a integridade na origem exigida pelo G2.

Usa `zipfile` da biblioteca padrão em vez de um parser de bytes escrito à mão: o módulo
já resolve ZIP64 corretamente (a extensão que trata `0xFFFFFFFF` como marcador de
tamanho estendido, não como tamanho literal) e calcula o CRC-32 de cada membro contra o
que está gravado no diretório central ao ler o conteúdo — é a mesma garantia que a
rodada anterior implementou à mão, por um caminho com menos superfície de erro.

A lição que `zipfile` **não** cobre sozinho: um ZIP pode conter um membro que não é o
que o nome promete — um `.7z` ou `.gz` renomeado para `.csv` passa em `unzip -t` porque
a ferramenta só confere a estrutura do contêiner, não o conteúdo do membro. Por isso os
coletores conferem os primeiros bytes de cada membro (`assinatura_suspeita`) antes de aceitá-lo
como CSV.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

# Assinaturas de formatos que um "CSV" jamais deveria começar com.
_ASSINATURAS_PROIBIDAS = {
    b"7z\xbc\xaf\x27\x1c": "7-Zip",
    b"\x1f\x8b": "gzip",
    b"Rar!\x1a\x07": "RAR",
    b"PK\x03\x04": "ZIP (aninhado)",
    b"BZh": "bzip2",
}


def inspecionar(caminho_zip: Path) -> list[dict]:
    """Um registro por membro: nome, tamanho comprimido e descomprimido, método de
    compressão, e se o cabeçalho de ZIP64 foi usado (arquivo ou membro > 4 GiB ou
    contagem de entradas > 0xFFFF)."""
    with zipfile.ZipFile(caminho_zip) as zf:
        saida = []
        for info in zf.infolist():
            saida.append({
                "nome": info.filename,
                "tamanho_comprimido": info.compress_size,
                "tamanho_descomprimido": info.file_size,
                "metodo_compressao": info.compress_type,
                "crc32_declarado": info.CRC,
                "zip64": info.compress_size >= 0xFFFFFFFF or info.file_size >= 0xFFFFFFFF,
            })
        return saida


def testar_crc(caminho_zip: Path) -> str | None:
    """Confere o CRC-32 de todo membro contra o diretório central. Devolve o nome do
    primeiro membro que falhar, ou None se todos passarem. `testzip()` lê cada membro
    por inteiro para calcular o CRC — não há atalho que preserve a garantia."""
    with zipfile.ZipFile(caminho_zip) as zf:
        return zf.testzip()


def assinatura_suspeita(amostra: bytes) -> str | None:
    """Nome do formato se `amostra` começa com a assinatura de um formato binário que
    um CSV jamais deveria ter, ou None se parece texto. Uso direto pelos coletores, no
    ponto em que já leem a amostra do membro para escanear o cabeçalho — validar ali
    evita reabrir o membro só para checar tipo."""
    for assinatura, formato in _ASSINATURAS_PROIBIDAS.items():
        if amostra.startswith(assinatura):
            return formato
    return None
