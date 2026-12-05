"""Registro de execução.

Grava um arquivo por execução com o que é preciso para reproduzi-la: versões, semente,
resumos dos arquivos de entrada e de saída, duração. Não grava nada sobre quem executou:
sem nome de máquina, sem nome de usuário, sem caminho absoluto.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from src.comum.config import LOGS, relativo


def _versoes_das_bibliotecas() -> dict:
    from importlib.metadata import PackageNotFoundError, version
    versoes = {}
    for pacote in ("pandas", "numpy", "pyarrow", "matplotlib"):
        try:
            versoes[pacote] = version(pacote)
        except PackageNotFoundError:
            versoes[pacote] = None
    return versoes


def resumo_arquivo(caminho: Path, blocos: int = 1 << 20) -> str | None:
    """SHA-256 de um arquivo, ou None se ele não existir."""
    p = Path(caminho)
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(blocos), b""):
            h.update(bloco)
    return h.hexdigest()


class Execucao:
    """Contexto que registra uma etapa do pipeline.

    Uso:
        with Execucao("fatia_vertical", semente=42) as e:
            e.entrada(caminho_a)
            ...
            e.saida(caminho_b)
    """

    def __init__(self, etapa: str, semente: int | None = None) -> None:
        self.etapa = etapa
        self.semente = semente
        self.entradas: dict[str, str | None] = {}
        self.saidas: dict[str, str | None] = {}
        self.eventos: list[dict] = []
        self._absolutos: dict[str, Path] = {}
        self._t0 = 0.0

    def __enter__(self) -> "Execucao":
        self._t0 = time.perf_counter()
        self.inicio = datetime.now(timezone.utc)
        return self

    def entrada(self, caminho) -> None:
        self.entradas[relativo(caminho)] = resumo_arquivo(caminho)
        self._absolutos[relativo(caminho)] = Path(caminho)

    def saida(self, caminho) -> None:
        self.saidas[relativo(caminho)] = resumo_arquivo(caminho)
        self._absolutos[relativo(caminho)] = Path(caminho)

    def evento(self, mensagem: str, **campos) -> None:
        self.eventos.append({"mensagem": mensagem, **campos})

    def __exit__(self, exc_tipo, exc, tb) -> bool:
        duracao_ms = round((time.perf_counter() - self._t0) * 1000, 3)
        for c in list(self.saidas):
            self.saidas[c] = resumo_arquivo(self._absolutos[c])
        registro = {
            "etapa": self.etapa,
            "inicio_utc": self.inicio.isoformat(timespec="milliseconds"),
            "duracao_ms": duracao_ms,
            "resultado": "erro" if exc_tipo else "ok",
            "erro": f"{exc_tipo.__name__}: {exc}" if exc_tipo else None,
            "semente": self.semente,
            "python": platform.python_version(),
            "bibliotecas": _versoes_das_bibliotecas(),
            "plataforma": f"{platform.system()} {platform.machine()}",
            "entradas": self.entradas,
            "saidas": self.saidas,
            "eventos": self.eventos,
        }
        # Gravar o registro NUNCA pode mascarar o erro do corpo: uma falha aqui
        # substituiria a exceção original e esconderia a causa real — foi exatamente o
        # que aconteceu na primeira execução desta iteração, quando um erro de permissão
        # no log ocultou que nada havia sido gravado.
        try:
            LOGS.mkdir(parents=True, exist_ok=True)
            nome = f"{self.inicio:%Y%m%dT%H%M%S}-{self.etapa}.json"
            (LOGS / nome).write_text(
                json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8"
            )
        except OSError as falha:
            print(f"[registro] AVISO: não foi possível gravar o log: {falha}", file=sys.stderr)
        print(f"[registro] {self.etapa}: {registro['resultado']} em {duracao_ms} ms",
              file=sys.stderr)
        return False
