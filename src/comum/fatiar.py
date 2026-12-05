"""Fatiamento e remontagem de arquivo grande em pedaços versionáveis.

O GitHub recusa arquivo acima de 100 MiB. O único arquivo do instantâneo que passa disso
é o ZIP do ressarcimento (≈408 MiB) — fatiado em pedaços de até ~86 MiB, bem abaixo do
limite. Os demais arquivos cabem inteiros. Cada pedaço tem hash próprio, e o hash do
arquivo remontado é conferido por quem chama contra `dados/instantaneo/indice.json` —
nunca se confia na remontagem sem reconferir, porque um pedaço corrompido em silêncio
produziria outro arquivo.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

TAMANHO_MAXIMO_PEDACO = 90_000_000  # ~85,8 MiB — folga confortável sob o limite de 100 MiB do GitHub


def _sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def fatiar(origem: Path, destino_dir: Path, tamanho_maximo: int = TAMANHO_MAXIMO_PEDACO) -> dict:
    """Copia `origem` inteiro para `destino_dir` se couber; senão, grava pedaços
    `<nome>.partNNN` e um `<nome>.montagem.json` com a receita de remontagem."""
    destino_dir.mkdir(parents=True, exist_ok=True)
    tamanho = origem.stat().st_size
    sha_total = _sha256_arquivo(origem)

    if tamanho <= tamanho_maximo:
        destino = destino_dir / origem.name
        destino.write_bytes(origem.read_bytes())
        return {"nome": origem.name, "fatiado": False, "bytes": tamanho, "sha256": sha_total}

    pedacos = []
    with origem.open("rb") as f:
        indice = 0
        while True:
            bloco = f.read(tamanho_maximo)
            if not bloco:
                break
            nome_pedaco = f"{origem.name}.part{indice:03d}"
            (destino_dir / nome_pedaco).write_bytes(bloco)
            pedacos.append({
                "nome": nome_pedaco,
                "bytes": len(bloco),
                "sha256": hashlib.sha256(bloco).hexdigest(),
            })
            indice += 1

    montagem = {
        "nome_original": origem.name,
        "bytes_total": tamanho,
        "sha256_total": sha_total,
        "pedacos": pedacos,
    }
    (destino_dir / f"{origem.name}.montagem.json").write_text(
        json.dumps(montagem, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"nome": origem.name, "fatiado": True, "bytes": tamanho, "sha256": sha_total,
            "pedacos": len(pedacos)}


def remontar(destino_dir: Path, nome_original: str, destino_arquivo: Path) -> str:
    """Remonta `nome_original` a partir de `destino_dir` (pedaços ou arquivo único) em
    `destino_arquivo`. Devolve o SHA-256 do arquivo remontado — quem chama compara contra
    o índice do instantâneo e falha alto se divergir; esta função não decide o que é
    aceitável."""
    montagem_json = destino_dir / f"{nome_original}.montagem.json"
    destino_arquivo.parent.mkdir(parents=True, exist_ok=True)

    if not montagem_json.exists():
        origem = destino_dir / nome_original
        destino_arquivo.write_bytes(origem.read_bytes())
        return _sha256_arquivo(destino_arquivo)

    montagem = json.loads(montagem_json.read_text(encoding="utf-8"))
    with destino_arquivo.open("wb") as saida:
        for pedaco in montagem["pedacos"]:
            bruto = (destino_dir / pedaco["nome"]).read_bytes()
            if hashlib.sha256(bruto).hexdigest() != pedaco["sha256"]:
                raise RuntimeError(f"pedaço corrompido: {pedaco['nome']} não bate com o "
                                    "hash registrado na receita de montagem")
            saida.write(bruto)
    return _sha256_arquivo(destino_arquivo)
