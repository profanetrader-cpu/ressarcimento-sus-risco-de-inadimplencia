"""Download resiliente para a coleta da I1.

Três lições da fase de seleção, aplicadas aqui porque custaram incidente lá:

  1. **Tamanho exato como critério de parada, nunca o status HTTP.** Um 200 pode
     entregar um arquivo truncado no meio de um registro.
  2. **Paralelismo baixo.** Quatro downloads simultâneos derrubaram a fonte em
     silêncio na rodada anterior — aqui a coleta é sempre em série.
  3. **Antes de atribuir lentidão à fonte, medir a banda contra um host neutro.**
     Acionado automaticamente quando o throughput medido cai abaixo do limiar —
     não a cada download, que seria ruído.

Sem biblioteca de terceiro: `urllib.request` da biblioteca padrão evita acrescentar
`requests` ao contêiner só para isto.
"""
from __future__ import annotations

import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

TIMEOUT_S = 120
LIMIAR_LENTIDAO_BPS = 200_000  # 200 KB/s — abaixo disso, mede-se o host neutro
HOST_NEUTRO = "https://speed.cloudflare.com/__down?bytes=2000000"
AGENTE = "Mozilla/5.0 (compatible; projeto-ans-ressarcimento/1.0; coleta acadêmica)"


@dataclass
class ResultadoDownload:
    url: str
    destino: str
    bytes_esperados: int | None
    bytes_obtidos: int
    tentativas: int
    duracao_s: float
    completo: bool
    bps_medido: float = 0.0
    banda_neutra_bps: float | None = None
    eventos: list[str] = field(default_factory=list)


def cabecalho(url: str) -> dict:
    """HEAD — tamanho declarado e se o servidor aceita `Range`."""
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        return {
            "tamanho": int(resp.headers.get("Content-Length", 0)) or None,
            "aceita_range": resp.headers.get("Accept-Ranges", "").lower() == "bytes",
            "ultima_modificacao": resp.headers.get("Last-Modified"),
        }


def medir_banda_referencia() -> float:
    """Baixa um payload pequeno de um host neutro e devolve bytes/s. Diagnóstico, não
    bloqueia a coleta — existe para responder "a fonte está lenta ou é a minha rede?"
    sem precisar de acesso à máquina depois do fato."""
    t0 = time.perf_counter()
    req = urllib.request.Request(HOST_NEUTRO, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=30) as resp:
        n = len(resp.read())
    dt = max(time.perf_counter() - t0, 1e-6)
    return n / dt


def baixar_arquivo(url: str, destino: Path, tentativas: int = 5) -> ResultadoDownload:
    """Baixa `url` para `destino`, resumível por `Range`, com o tamanho declarado pelo
    servidor como único critério de parada. Uma tentativa nova sempre confere quanto já
    existe em disco antes de decidir se falta algo — reexecução não rebaixa do zero."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    eventos: list[str] = []
    t0 = time.perf_counter()

    meta = cabecalho(url)
    esperado = meta["tamanho"]

    for tentativa in range(1, tentativas + 1):
        atual = destino.stat().st_size if destino.exists() else 0
        if esperado is not None and atual >= esperado:
            if atual > esperado:
                eventos.append(f"tentativa {tentativa}: arquivo local maior que o esperado "
                                f"({atual} > {esperado}) — descartado e reiniciado")
                destino.unlink()
                atual = 0
            else:
                break
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENTE})
            if atual and meta["aceita_range"]:
                req.add_header("Range", f"bytes={atual}-")
                modo = "ab"
            else:
                modo = "wb"
                atual = 0
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp, \
                    destino.open(modo) as saida:
                if modo == "ab" and resp.status != 206:
                    # Servidor ignorou o Range e vai mandar o arquivo inteiro de novo.
                    saida.close()
                    destino.unlink()
                    atual = 0
                    with destino.open("wb") as saida2:
                        _copiar(resp, saida2)
                else:
                    _copiar(resp, saida)
            eventos.append(f"tentativa {tentativa}: ok, {destino.stat().st_size} B em disco")
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as falha:
            eventos.append(f"tentativa {tentativa}: {type(falha).__name__}: {falha}")
            time.sleep(min(2 ** tentativa, 30))
            continue

        atual = destino.stat().st_size if destino.exists() else 0
        if esperado is None or atual == esperado:
            break

    duracao = max(time.perf_counter() - t0, 1e-6)
    obtidos = destino.stat().st_size if destino.exists() else 0
    bps = obtidos / duracao
    banda_neutra = None
    if bps < LIMIAR_LENTIDAO_BPS:
        try:
            banda_neutra = medir_banda_referencia()
            eventos.append(f"throughput baixo ({bps:.0f} B/s) — banda neutra medida: "
                            f"{banda_neutra:.0f} B/s")
        except (urllib.error.URLError, TimeoutError, OSError) as falha:
            eventos.append(f"medição de banda neutra falhou: {falha}")

    completo = esperado is None or obtidos == esperado
    return ResultadoDownload(
        url=url, destino=str(destino), bytes_esperados=esperado, bytes_obtidos=obtidos,
        tentativas=tentativa, duracao_s=round(duracao, 3), completo=completo,
        bps_medido=round(bps, 1), banda_neutra_bps=banda_neutra, eventos=eventos,
    )


def _copiar(resp, saida, blocos: int = 1 << 20) -> None:
    while True:
        bloco = resp.read(blocos)
        if not bloco:
            return
        saida.write(bloco)
