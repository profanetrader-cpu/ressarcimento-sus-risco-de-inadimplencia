"""Fatia vertical da Iteração 0: do dado à figura, num só caminho.

Não é análise — é a prova de que a arquitetura funciona ponta a ponta antes de investir
volume nela: configuração lida, dado lido da amostra, transformação aplicada, tabela e
figura gravadas, execução registrada com resumos de entrada e saída.

A amostra é sintética e está em `dados/brutos/amostra/`, fora do congelamento e
descartável. Nenhum número aqui é resultado do projeto.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.comum.config import AMOSTRA, FIGURAS, TABELAS, parametros
from src.comum.registro import Execucao

ENTRADA = AMOSTRA / "amostra-sintetica.csv"
TABELA = TABELAS / "i0-fatia-vertical.csv"
FIGURA = FIGURAS / "i0-fatia-vertical.png"


def gerar_amostra_se_ausente(semente: int) -> None:
    """A fatia da I0 não depende da fonte real: se a amostra não existir, ela é
    fabricada de forma determinística. Isso mantém a I0 executável antes do
    congelamento do instantâneo, que só acontece na I1."""
    if ENTRADA.exists():
        return
    aleatorio = np.random.default_rng(semente)
    n = 500
    quadro = pd.DataFrame({
        "operadora": [f"OP{i:04d}" for i in aleatorio.integers(0, 120, n)],
        "ano": aleatorio.integers(2015, 2020, n),
        "valor_cobrado": np.round(aleatorio.lognormal(11, 1.2, n), 2),
        "receita": np.round(aleatorio.lognormal(16, 1.0, n), 2),
    })
    ENTRADA.parent.mkdir(parents=True, exist_ok=True)
    quadro.to_csv(ENTRADA, index=False, encoding="utf-8")


def main() -> int:
    p = parametros()
    semente = p["projeto"]["semente"]
    faixas = p["metrica"]["faixas"]

    with Execucao("i0_fatia_vertical", semente=semente) as execucao:
        gerar_amostra_se_ausente(semente)
        execucao.entrada(ENTRADA)

        quadro = pd.read_csv(ENTRADA, encoding="utf-8")
        assert not quadro.empty, "amostra vazia — leitura com lado vazio é erro, não zero"
        assert (quadro["receita"] > 0).all(), "receita nula ou negativa na amostra"

        # A razão que o projeto vai medir de verdade na I3. Aqui só prova o caminho.
        quadro["carga"] = quadro["valor_cobrado"] / quadro["receita"]
        quadro["faixa"] = pd.qcut(quadro["carga"], faixas,
                                  labels=[f"F{i+1}" for i in range(faixas)])

        resumo = (quadro.groupby("faixa", observed=True)
                        .agg(observacoes=("carga", "size"),
                             carga_mediana=("carga", "median"))
                        .reset_index())
        resumo["carga_mediana"] = resumo["carga_mediana"].round(6)

        TABELA.parent.mkdir(parents=True, exist_ok=True)
        resumo.to_csv(TABELA, index=False, encoding="utf-8")
        execucao.saida(TABELA)

        figura, eixo = plt.subplots(figsize=(6, 3.2))
        eixo.bar(resumo["faixa"], resumo["carga_mediana"], color="#3b6ea5")
        eixo.set_title("Iteração 0 — fatia vertical (amostra sintética, sem valor analítico)")
        eixo.set_xlabel("faixa de carga")
        eixo.set_ylabel("carga mediana")
        eixo.spines[["top", "right"]].set_visible(False)
        figura.tight_layout()
        FIGURA.parent.mkdir(parents=True, exist_ok=True)
        figura.savefig(FIGURA, dpi=140)
        plt.close(figura)
        execucao.saida(FIGURA)

        execucao.evento("fatia vertical concluída", observacoes=int(len(quadro)), faixas=faixas)
        print(f"[fatia] {len(quadro)} linhas em {faixas} faixas")
        print(f"[fatia] tabela: relatorios/tabelas/{TABELA.name}")
        print(f"[fatia] figura: relatorios/figuras/{FIGURA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
