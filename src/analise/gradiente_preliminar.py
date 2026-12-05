"""Gradiente preliminar por faixa de carga — o entregável visível da I2.

**Sem robustez** de propósito: incerteza por reamostragem (ADR-006), o segundo estimando
restrito a operadoras ativas, e o confronto com a linha de base preliminar da fase de
seleção são todos da I3 (G4). Aqui é só o número cru, cinco faixas, uma coluna.

Depende da composição do desfecho já publicada (`qualidade.composicao_desfecho`) — a
ordem é imposta, não só documentada: este script recusa rodar se a tabela de composição
não existir.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from src.comum.config import ANALITICO, FIGURAS, TABELAS, parametros
from src.comum.registro import Execucao

ENTRADA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
COMPOSICAO = TABELAS / "composicao-desfecho-por-faixa.csv"
TABELA_SAIDA = TABELAS / "gradiente-preliminar.csv"
FIGURA_SAIDA = FIGURAS / "gradiente-preliminar.png"


def calcular() -> pd.DataFrame:
    p = parametros()
    faixas = p["metrica"]["faixas"]
    massa_minima = p["metrica"]["massa_minima_celula"]

    painel = pd.read_parquet(ENTRADA)
    painel["faixa_carga"] = pd.qcut(painel["carga"], faixas,
                                     labels=[f"C{i+1}" for i in range(faixas)])
    # Alvo é por PRESENÇA — a operadora-ano tem ao menos uma GRU inscrita em dívida ativa —,
    # não a média da taxa intra-operadora. É a definição do desfecho principal (ADR-007:
    # "houve ao menos uma cobrança do ano inscrita em dívida ativa") e é a que reproduz a
    # linha de base preliminar (07-selecao-do-problema.md §6): C1 bate em 6,3% e C5 em
    # 35,92% contra os 6,3%/35,8% já publicados — usar a média intra-operadora divergia
    # da própria definição registrada no ADR e não reproduzia o número conhecido.
    painel["tem_divida_ativa"] = painel["n_divida_ativa"] > 0

    tabela = (painel.groupby("faixa_carga", observed=True)
              .agg(n=("REGISTRO_OPERADORA", "size"),
                   taxa_divida_ativa=("tem_divida_ativa", "mean"),
                   carga_mediana=("carga", "median"))
              .reset_index().sort_values("faixa_carga"))
    tabela["massa_suficiente"] = tabela["n"] >= massa_minima
    tabela["taxa_divida_ativa_pct"] = (tabela["taxa_divida_ativa"] * 100).round(2)
    return tabela


def main() -> int:
    if not COMPOSICAO.exists():
        raise SystemExit(
            "gradiente_preliminar recusa rodar: composicao-desfecho-por-faixa.csv não existe "
            "— rode 'qualidade.composicao_desfecho' primeiro (G3 exige essa ordem, não é "
            "conveniência de script)."
        )

    with Execucao("i2_gradiente_preliminar") as execucao:
        execucao.entrada(ENTRADA)
        execucao.entrada(COMPOSICAO)

        tabela = calcular()
        TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_SAIDA, index=False)
        execucao.saida(TABELA_SAIDA)

        c1 = tabela.iloc[0]["taxa_divida_ativa_pct"]
        c5 = tabela.iloc[-1]["taxa_divida_ativa_pct"]
        base = tabela.iloc[0]["taxa_divida_ativa"]
        gradiente = tabela.iloc[-1]["taxa_divida_ativa"] / base if base else float("nan")

        figura, eixo = plt.subplots(figsize=(6, 3.5))
        eixo.bar(tabela["faixa_carga"].astype(str), tabela["taxa_divida_ativa_pct"],
                 color="#3b6ea5")
        eixo.set_title("Gradiente preliminar — inscrição em dívida ativa por faixa de "
                        "carga (sem robustez, I2)")
        eixo.set_xlabel("faixa de carga (quintil)")
        eixo.set_ylabel("% de operadora-anos com dívida ativa")
        eixo.spines[["top", "right"]].set_visible(False)
        figura.tight_layout()
        FIGURAS.mkdir(parents=True, exist_ok=True)
        figura.savefig(FIGURA_SAIDA, dpi=140)
        plt.close(figura)
        execucao.saida(FIGURA_SAIDA)

        execucao.evento("gradiente preliminar calculado", gradiente_c5_c1=round(gradiente, 3),
                         c1_pct=float(c1), c5_pct=float(c5))
        print(tabela.to_string(index=False))
        print(f"[gradiente] C5/C1 = {gradiente:.2f}× (preliminar, sem robustez — "
              f"critério de fracasso e intervalo ficam para a I3/G4)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
