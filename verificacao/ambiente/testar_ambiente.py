"""Teste de ambiente do contêiner, com relatório por execução.

Serve à promessa de reprodutibilidade: um contêiner que só funciona na máquina de quem o
construiu não prova nada. Este teste é rodado em cada máquina onde o projeto precisa
funcionar, e cada execução deixa um relatório comparável.

    make teste-ambiente TITULO="..." DESCRICAO="..." [MAQUINA="..."]

Decisões documentadas em docs/decisoes/ADR-008-teste-de-ambiente.md. Em resumo:

  * Identificador COMPOSTO — instante UTC com milissegundos + 8 dígitos de UUID v4.
    Só o instante colide entre máquinas com relógios desalinhados; só o UUID perde a
    ordenação da listagem. O composto ordena e não colide.

  * PRIVACIDADE. O relatório é sobre o ambiente, não sobre quem o usa. Não são gravados
    nome de máquina, nome de usuário, endereço de rede, variáveis de ambiente, caminhos
    absolutos, nem qualquer conteúdo de `dados/`. Para distinguir máquinas existe o
    rótulo opcional `--maquina`, escolhido por quem executa.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.comum.config import AMBIENTE, RAIZ, parametros
from src.comum.versoes import coletar as coletar_versoes

CAMPOS_PROIBIDOS = ("hostname", "usuario", "user", "home", "ip", "mac", "path")


def identificador(agora: datetime) -> str:
    """<instante UTC com milissegundos>__<8 dígitos de UUID v4>. Ver ADR-008."""
    return f"{agora:%Y%m%dT%H%M%S}.{agora.microsecond // 1000:03d}Z__{uuid.uuid4().hex[:8]}"


def _ler(caminho: str, chave: str, separador: str = "=") -> str | None:
    """Lê `chave<separador>valor` de um arquivo de sistema. O separador é parâmetro
    porque /etc/os-release usa "=" e /proc/meminfo usa ":" — assumir um só deles fez a
    memória total sair nula no primeiro relatório gerado."""
    try:
        for linha in Path(caminho).read_text(encoding="utf-8", errors="replace").splitlines():
            if linha.startswith(chave + separador):
                return linha.split(separador, 1)[1].strip().strip('"')
    except OSError:
        return None
    return None


def ambiente_da_maquina(rotulo: str | None) -> dict:
    """Fatos de capacidade, nunca de identidade."""
    try:
        memoria_kb = int(_ler("/proc/meminfo", "MemTotal", ":").split()[0])  # type: ignore[union-attr]
        memoria_gb = round(memoria_kb / 1048576, 1)
    except (AttributeError, ValueError, IndexError):
        memoria_gb = None
    return {
        "rotulo_da_maquina": rotulo,          # informado por quem executa, ou nulo
        "sistema": _ler("/etc/os-release", "ID"),
        "versao_do_sistema": _ler("/etc/os-release", "VERSION_ID"),
        "nucleo": platform.release(),
        "arquitetura": platform.machine(),
        "processadores": os.cpu_count(),
        "memoria_total_gb": memoria_gb,
        "dentro_de_container": Path("/.dockerenv").exists() or Path("/run/.containerenv").exists(),
    }


def _passo(nome, funcao):
    t0 = time.perf_counter()
    try:
        mensagem = funcao() or "ok"
        resultado = "passou"
    except Exception as erro:                     # noqa: BLE001 — o teste relata, não propaga
        mensagem, resultado = f"{type(erro).__name__}: {erro}", "falhou"
    return {
        "passo": nome,
        "resultado": resultado,
        "duracao_ms": round((time.perf_counter() - t0) * 1000, 3),
        "mensagem": mensagem,
    }


# --------------------------------------------------------------------------- passos
def p_versoes():
    versoes = coletar_versoes()
    ausentes = [n for n, v in versoes.items() if v == "ausente"]
    if ausentes:
        raise RuntimeError("bibliotecas ausentes: " + ", ".join(ausentes))
    return " · ".join(f"{n} {v}" for n, v in versoes.items())


def p_escrita_no_volume():
    alvo = AMBIENTE / ".teste-de-escrita"
    alvo.write_text("teste", encoding="utf-8")
    dono_ok = alvo.stat().st_uid == os.getuid()
    alvo.unlink()
    if not dono_ok:
        raise RuntimeError("arquivo gravado saiu com dono diferente do processo")
    return "escrita no volume montado com dono correto"


def p_acentuacao():
    alvo = AMBIENTE / ".teste-de-acentuacao"
    original = "operadora · ressarcimento · competência · não"
    alvo.write_text(original, encoding="utf-8")
    devolvido = alvo.read_text(encoding="utf-8")
    alvo.unlink()
    if devolvido != original:
        raise RuntimeError("acentuação não sobreviveu à ida e volta do volume")
    return "UTF-8 preservado na ida e volta"


def p_determinismo():
    import numpy as np
    semente = parametros()["projeto"]["semente"]
    a = np.random.default_rng(semente).random(1000).sum()
    b = np.random.default_rng(semente).random(1000).sum()
    if a != b:
        raise RuntimeError("mesma semente produziu resultados diferentes")
    return f"semente {semente} reproduz o mesmo resultado"


def p_tabela_e_figura():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    quadro = pd.DataFrame({"faixa": list("ABCDE"), "valor": [1, 3, 2, 5, 4]})
    figura, eixo = plt.subplots(figsize=(3, 2))
    eixo.bar(quadro["faixa"], quadro["valor"])
    alvo = AMBIENTE / ".teste-de-figura.png"
    figura.savefig(alvo, dpi=60)
    plt.close(figura)
    tamanho = alvo.stat().st_size
    alvo.unlink()
    if tamanho <= 0:
        raise RuntimeError("figura gravada com tamanho zero")
    return f"pandas e matplotlib operam; figura de {tamanho} bytes gerada"


def p_leitura_da_configuracao():
    p = parametros()
    faltando = [c for c in ("projeto", "janelas", "metrica", "incerteza") if c not in p]
    if faltando:
        raise RuntimeError("configuração incompleta: " + ", ".join(faltando))
    return f"{len(p)} seções de configuração legíveis"


def p_dados_intocados():
    """O teste não lê dados. Confirma que a pasta existe e não abre nada dentro dela."""
    if not (RAIZ / "dados" / "brutos").is_dir():
        raise RuntimeError("dados/brutos não existe")
    return "dados/brutos presente e não lido — o teste é de ambiente, não de dado"


PASSOS = [
    ("versoes", p_versoes),
    ("leitura_da_configuracao", p_leitura_da_configuracao),
    ("escrita_no_volume", p_escrita_no_volume),
    ("acentuacao", p_acentuacao),
    ("determinismo", p_determinismo),
    ("tabela_e_figura", p_tabela_e_figura),
    ("dados_intocados", p_dados_intocados),
]


def _sem_vazamento(objeto) -> None:
    """Rede de segurança: nenhum campo do relatório pode conter caminho absoluto do
    hospedeiro nem parecer identificador de máquina ou de usuário."""
    texto = json.dumps(objeto, ensure_ascii=False).lower()
    if str(RAIZ).lower() in texto or "/home/" in texto:
        raise SystemExit("ERRO: o relatório conteria caminho absoluto — abortado antes de gravar.")
    for campo in CAMPOS_PROIBIDOS:
        if f'"{campo}"' in texto:
            raise SystemExit(f"ERRO: o relatório conteria o campo proibido '{campo}'.")


def markdown(rel: dict) -> str:
    a = rel["ambiente"]
    linhas = [
        f"# Teste de ambiente — {rel['titulo']}",
        "",
        f"**Identificador:** `{rel['id']}`  ",
        f"**Executado em:** {rel['instante_utc']} (deslocamento local {rel['deslocamento_local']})  ",
        f"**Resultado:** **{rel['resultado'].upper()}** — {rel['passos_que_passaram']} de "
        f"{len(rel['passos'])} passos, em {rel['duracao_total_ms']} ms",
        "",
        "## Descrição", "", rel["descricao"], "",
        "## Ambiente", "",
        "| Item | Valor |", "|---|---|",
        f"| Rótulo da máquina | {a['rotulo_da_maquina'] or '— (não informado)'} |",
        f"| Sistema | {a['sistema']} {a['versao_do_sistema']} |",
        f"| Núcleo | {a['nucleo']} |",
        f"| Arquitetura | {a['arquitetura']} |",
        f"| Processadores | {a['processadores']} |",
        f"| Memória total | {a['memoria_total_gb']} GB |",
        f"| Dentro de contêiner | {'sim' if a['dentro_de_container'] else 'não'} |",
        "",
        "## Passos", "",
        "| Passo | Resultado | Duração (ms) | Mensagem |", "|---|---|---:|---|",
    ]
    for p in rel["passos"]:
        linhas.append(f"| {p['passo']} | {p['resultado']} | {p['duracao_ms']} | {p['mensagem']} |")
    linhas += [
        "",
        "> Este relatório registra **o ambiente e o evento do teste**. Não contém nome de máquina,",
        "> nome de usuário, endereço de rede, caminho absoluto nem qualquer dado analisado pelo",
        "> projeto — ver `docs/decisoes/ADR-008-teste-de-ambiente.md`.",
        "",
    ]
    return "\n".join(linhas)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Teste de ambiente do contêiner, com relatório por execução.")
    ap.add_argument("--titulo", required=True, help="título curto do teste")
    ap.add_argument("--descricao", required=True, help="por que este teste foi executado")
    ap.add_argument("--maquina", default=None,
                    help="rótulo opcional da máquina, escolhido por quem executa")
    args = ap.parse_args()

    agora = datetime.now(timezone.utc)
    ident = identificador(agora)
    t0 = time.perf_counter()
    passos = [_passo(nome, funcao) for nome, funcao in PASSOS]
    passaram = sum(p["resultado"] == "passou" for p in passos)

    relatorio = {
        "id": ident,
        "titulo": args.titulo,
        "descricao": args.descricao,
        "instante_utc": agora.isoformat(timespec="milliseconds"),
        # O contêiner roda em UTC de propósito; sem o fuso do hospedeiro, este campo
        # seria sempre "+0000" e não informaria nada. Ele vem de fora, por variável.
        "deslocamento_local": os.environ.get("DESLOCAMENTO_HOSPEDEIRO")
                              or datetime.now().astimezone().strftime("%z") or "+0000",
        "projeto": parametros()["projeto"]["nome"],
        "ambiente": ambiente_da_maquina(args.maquina),
        "versoes": coletar_versoes(),
        "passos": passos,
        "passos_que_passaram": passaram,
        "duracao_total_ms": round((time.perf_counter() - t0) * 1000, 3),
        "resultado": "passou" if passaram == len(passos) else "falhou",
    }
    _sem_vazamento(relatorio)

    AMBIENTE.mkdir(parents=True, exist_ok=True)
    (AMBIENTE / f"{ident}.json").write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=1), encoding="utf-8")
    (AMBIENTE / f"{ident}.md").write_text(markdown(relatorio), encoding="utf-8")

    print(f"[teste de ambiente] {relatorio['resultado']}: {passaram}/{len(passos)} passos "
          f"em {relatorio['duracao_total_ms']} ms")
    print(f"[teste de ambiente] relatorios/ambiente/{ident}.md")
    return 0 if relatorio["resultado"] == "passou" else 1


if __name__ == "__main__":
    raise SystemExit(main())
