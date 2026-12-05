"""Congelamento do instantâneo — I1/G2 (ADR-003).

Roda as cinco coletas (quatro fontes de modelagem + a referência de reconciliação),
agrega tudo num único `MANIFESTO.md` versionado, escreve o contrato de esquema por
fonte × safra em `config/esquemas/`, preenche `config/fontes.yml` com URL, formato,
volume e data do instantâneo, e publica a tabela de volume por fonte (RQ10).

Depois de rodar uma vez com sucesso, `dados/brutos/` é tratado como imutável — reexecutar
este script não rebaixa arquivos já íntegros (idempotência de `comum.rede.baixar_arquivo`),
mas volta a escrever manifesto e esquemas, porque eles são baratos de regerar e caros de
deixar dessincronizados do que está em disco.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone

import yaml

from src.coleta import cadastro, diops, iep, reconciliacao_ref, ressarcimento
from src.comum.config import RAIZ
from src.comum.registro import Execucao

MANIFESTO = RAIZ / "dados" / "brutos" / "MANIFESTO.md"
ESQUEMAS_DIR = RAIZ / "config" / "esquemas"
FONTES_YML = RAIZ / "config" / "fontes.yml"
VOLUME_TABELA = RAIZ / "relatorios" / "tabelas" / "volume-por-fonte.csv"

COLETORES = {
    "ressarcimento": ressarcimento.coletar,
    "diops": diops.coletar,
    "iep": iep.coletar,
    "cadastro": cadastro.coletar,
}


def _hash_composto(arquivos: list[dict]) -> str:
    """sha256 sobre `caminho:sha256` de cada arquivo, ordenado — um resumo por fonte
    quando a fonte tem mais de um arquivo. Determinístico: mesma lista de arquivos com
    o mesmo conteúdo sempre produz o mesmo composto, ordem de coleta não importa."""
    linhas = sorted(f"{a['caminho']}:{a['sha256']}" for a in arquivos)
    return hashlib.sha256("\n".join(linhas).encode("utf-8")).hexdigest()


def _escrever_manifesto(resultados: dict, referencia: dict, agora: str) -> None:
    linhas = [
        "# MANIFESTO do instantâneo bruto",
        "",
        f"**Congelado em:** {agora}",
        "",
        "Contrato do ADR-003: para cada arquivo, origem, data de coleta, tamanho e hash.",
        "`dados/brutos/` é imutável a partir daqui — reprodução confere o hash e para se",
        "divergir. Os dados em si **não são versionados**; este arquivo, sim.",
        "",
    ]
    total_arquivos = 0
    total_bytes = 0
    for fonte, resultado in resultados.items():
        arquivos = resultado["arquivos"]
        total_arquivos += len(arquivos)
        total_bytes += sum(a["bytes"] for a in arquivos)
        linhas += [f"## {fonte}", "", f"{len(arquivos)} arquivo(s), "
                   f"{sum(a['bytes'] for a in arquivos):,} bytes.".replace(",", "."), ""]
        linhas += ["| Arquivo | Bytes | SHA-256 | Coletado em (UTC) |", "|---|---:|---|---|"]
        for a in sorted(arquivos, key=lambda x: x["caminho"]):
            linhas.append(f"| `{a['caminho']}` | {a['bytes']:,} | `{a['sha256'][:16]}…` | "
                           f"{a['data_coleta_utc']} |".replace(",", "."))
        linhas.append("")
        if resultado.get("lacunas_404"):
            linhas += ["**Lacunas confirmadas na fonte (HTTP 404, não é falha de coleta):**", ""]
            for lacuna in resultado["lacunas_404"]:
                linhas.append(f"- `{lacuna['url']}`")
            linhas.append("")

    linhas += ["## reconciliacao_oficial (referência, fora do escopo de modelagem)", ""]
    linhas += ["| Arquivo | Bytes | SHA-256 | Coletado em (UTC) |", "|---|---:|---|---|"]
    for a in referencia["arquivos"]:
        linhas.append(f"| `{a['caminho']}` | {a['bytes']:,} | `{a['sha256'][:16]}…` | "
                       f"{a['data_coleta_utc']} |".replace(",", "."))
    linhas.append("")

    linhas += [
        "## Totais",
        "",
        f"**{total_arquivos} arquivos, {total_bytes:,} bytes "
        f"({total_bytes / 1_048_576:.1f} MiB)** nas quatro fontes de modelagem.".replace(",", "."),
        "",
    ]
    MANIFESTO.parent.mkdir(parents=True, exist_ok=True)
    MANIFESTO.write_text("\n".join(linhas), encoding="utf-8")


def _escrever_esquemas(resultados: dict) -> None:
    ESQUEMAS_DIR.mkdir(parents=True, exist_ok=True)

    def safras_de(cabecalhos: list[dict], chave_colunas="colunas") -> list[dict]:
        agrupado: dict[tuple, list] = {}
        for c in cabecalhos:
            agrupado.setdefault(tuple(c[chave_colunas]), []).append(c)
        safras = []
        for i, (colunas, membros) in enumerate(
                sorted(agrupado.items(), key=lambda kv: str(kv[1][0])), start=1):
            safras.append({
                "safra": i,
                "colunas": list(colunas),
                "quantidade_de_arquivos": len(membros),
                "exemplo": membros[0].get("arquivo") or membros[0].get("membro")
                           or f"{membros[0].get('ano')}/{membros[0].get('trimestre')}T{membros[0].get('ano')}",
            })
        return safras

    especificacoes = {
        "ressarcimento": safras_de(resultados["ressarcimento"]["cabecalhos_por_membro"]),
        "diops": safras_de(resultados["diops"]["cabecalhos"]),
        "iep": safras_de(resultados["iep"]["cabecalhos"]),
        "cadastro": [{
            "safra": 1,
            "colunas": resultados["cadastro"]["arquivos"][0]["colunas"],
            "quantidade_de_arquivos": 1,
            "exemplo": "Relatorio_cadop.csv",
        }, {
            "safra": 2,
            "colunas": resultados["cadastro"]["arquivos"][1]["colunas"],
            "quantidade_de_arquivos": 1,
            "exemplo": "Relatorio_cadop_canceladas.csv",
        }],
    }
    for fonte, safras in especificacoes.items():
        cabecalho = (
            f"# Contrato de esquema — {fonte}\n"
            f"# Gerado no congelamento a partir do cabeçalho REAL de todo arquivo da\n"
            f"# série (não só das pontas) — ver src/coleta/congelar.py.\n"
        )
        (ESQUEMAS_DIR / f"{fonte}.yml").write_text(
            cabecalho + yaml.safe_dump({"safras": safras}, allow_unicode=True,
                                        sort_keys=False, default_flow_style=False),
            encoding="utf-8")


def _atualizar_fontes_yml(resultados: dict, agora: str) -> None:
    with FONTES_YML.open(encoding="utf-8") as f:
        bruto = yaml.safe_load(f)

    from src.coleta.fontes_urls import CADOP_ATIVAS_URL, DIOPS_BASE, IEP_DIRETORIO, RESSARCIMENTO_URL
    url_por_fonte = {
        "ressarcimento": RESSARCIMENTO_URL,
        "diops": DIOPS_BASE + "/{ano}/{trimestre}T{ano}.zip",
        "iep": IEP_DIRETORIO,
        "cadastro": CADOP_ATIVAS_URL + " (+ Relatorio_cadop_canceladas.csv)",
    }
    formato_por_fonte = {
        "ressarcimento": "ZIP, 25 membros CSV (';', com aspas)",
        "diops": "43 ZIP de 44 esperados (11 anos × 4 trimestres; 3T2017 não existe na fonte), 1 membro CSV cada (';')",
        "iep": "85 CSV soltos (';'), 2 safras de layout",
        "cadastro": "2 CSV soltos (';', com aspas)",
    }

    for fonte, resultado in resultados.items():
        arquivos = resultado["arquivos"]
        anos = [a.get("ano") for a in arquivos if a.get("ano")]
        bruto["fontes"][fonte]["url"] = url_por_fonte[fonte]
        bruto["fontes"][fonte]["sha256"] = _hash_composto(arquivos)
        bruto["fontes"][fonte]["formato"] = formato_por_fonte[fonte]
        bruto["fontes"][fonte]["arquivos"] = len(arquivos)
        bruto["fontes"][fonte]["volume_bytes"] = sum(a["bytes"] for a in arquivos)
        bruto["fontes"][fonte]["data_snapshot_utc"] = agora
        if anos:
            bruto["fontes"][fonte]["periodo"] = [min(anos), max(anos)]

    cabecalho = (
        "# Fontes do projeto. URL, formato, volume e resumo criptográfico preenchidos\n"
        "# no congelamento do instantâneo (I1) — ver dados/brutos/MANIFESTO.md para o\n"
        "# detalhe por arquivo e config/esquemas/ para o contrato de esquema.\n"
    )
    FONTES_YML.write_text(
        cabecalho + yaml.safe_dump(bruto, allow_unicode=True, sort_keys=False,
                                    default_flow_style=False),
        encoding="utf-8")


def _escrever_tabela_de_volume(resultados: dict, referencia: dict) -> None:
    """Mesmo conteúdo que `instantaneo.restaurar` regera a partir do índice: as quatro
    fontes de modelagem e, por último, a referência de reconciliação."""
    linhas = ["fonte,arquivos,bytes,mebibytes"]
    for fonte, resultado in {**resultados, "reconciliacao": referencia}.items():
        arquivos = resultado["arquivos"]
        b = sum(a["bytes"] for a in arquivos)
        linhas.append(f"{fonte},{len(arquivos)},{b},{b / 1_048_576:.2f}")
    VOLUME_TABELA.parent.mkdir(parents=True, exist_ok=True)
    VOLUME_TABELA.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main() -> int:
    import sys
    if MANIFESTO.exists() and "--recongelar" not in sys.argv[1:]:
        raise SystemExit(
            "[congelar] já existe um instantâneo congelado (dados/brutos/MANIFESTO.md). Recoletar "
            "reescreve o manifesto, os contratos de esquema e config/fontes.yml com o que o "
            "portal tiver HOJE — outro snapshot, outros números. Para reproduzir o publicado use "
            "'./tarefa tudo'; para congelar de novo, de propósito: './tarefa congelar --recongelar'.")
    with Execucao("i1_congelamento") as execucao:
        agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        resultados = {}
        for fonte, coletar_fn in COLETORES.items():
            print(f"[congelar] coletando {fonte}...", flush=True)
            resultados[fonte] = coletar_fn()
            n = len(resultados[fonte]["arquivos"])
            b = sum(a["bytes"] for a in resultados[fonte]["arquivos"])
            print(f"[congelar] {fonte}: {n} arquivo(s), {b:,} bytes".replace(",", "."), flush=True)

        print("[congelar] coletando referência de reconciliação...", flush=True)
        referencia = reconciliacao_ref.coletar()

        _escrever_manifesto(resultados, referencia, agora)
        execucao.saida(MANIFESTO)
        _escrever_esquemas(resultados)
        _atualizar_fontes_yml(resultados, agora)
        execucao.saida(FONTES_YML)
        _escrever_tabela_de_volume(resultados, referencia)
        execucao.saida(VOLUME_TABELA)

        for fonte, resultado in resultados.items():
            execucao.evento(f"{fonte} coletada",
                             arquivos=len(resultado["arquivos"]),
                             safras=resultado.get("safras_de_esquema_distintas"))

        total_bytes = sum(a["bytes"] for r in resultados.values() for a in r["arquivos"])
        print(f"[congelar] concluído: {total_bytes:,} bytes no total".replace(",", "."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
