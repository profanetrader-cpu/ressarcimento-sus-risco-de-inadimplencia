"""Ataque 4 — a decisão: o que cada ordenação da fila alcança, em casos e em valor. I4/G5.

O ADR-004 nomeia a dívida absoluta como o critério "que o projeto contesta" e promete
medi-la como comparador. `metrica_efeito` mede a **discriminação** dos três critérios de
ordenação — carga, valor absoluto e porte — pelo mesmo motor. Este módulo responde à
pergunta seguinte, que é a de quem decide a fila: **o que cada ordenação alcança**.

Quatro leituras, publicadas juntas porque nenhuma basta sozinha:

1. **Casos.** Que fração das operadora-anos com inscrição em dívida ativa cai em cada
   quintil de cada critério.
2. **Valor.** Que fração do valor cobrado e do valor **em aberto** cai em cada quintil,
   e que parte do cobrado fica em aberto dentro dele. "Em aberto" é o que não tem
   pagamento registrado **nem** parcelamento deferido ou quitado — a mesma leitura do
   índice de efetivo pagamento da ANS, que conta o parcelado como adimplido. Ao lado
   fica a leitura mais dura, "sem pagamento registrado" (o complemento da adimplência
   em valor do ADR-007), que trata todo parcelamento como não pago. O valor *inscrito
   em dívida ativa* não é usado como cifra, pela razão que o próprio ADR-007 registra.
3. **Um critério dentro do outro.** A carga ainda discrimina dentro de cada terço de
   valor absoluto? E o valor absoluto, dentro de cada terço de carga? Se a carga sumisse
   dentro das faixas de valor, ela seria só valor disfarçado.
4. **AUC e KS** de cada critério contra o desfecho principal — as duas medidas de
   discriminação que qualquer área de crédito usa, para que o resultado seja comparável
   com outros escores sem depender da razão entre quintis extremos.

As faixas usam o mesmo corte do motor estatístico (`comum.bootstrap.cortar_em_faixas`),
de modo que a taxa por quintil aqui é, linha a linha, a de `efeito-carga-vs-porte.csv`.
Tudo é estimativa pontual sobre o painel: a incerteza da razão entre quintis está em
`metrica_efeito`.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.comum.bootstrap import cortar_em_faixas
from src.comum.config import ANALITICO, FIGURAS, TABELAS, parametros
from src.comum.registro import Execucao

PAINEL_MADURO_COM_CARGA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
TABELA_QUINTIS = TABELAS / "ordenacoes-da-fila.csv"
TABELA_RESUMO = TABELAS / "ordenacoes-resumo.csv"
TABELA_CRUZADA = TABELAS / "ordenacoes-cruzadas.csv"
FIGURA = FIGURAS / "ordenacoes-da-fila.png"

# (chave do critério, coluna do painel, rótulo para figura)
CRITERIOS = [
    ("carga", "carga", "carga (dívida ÷ receita)"),
    ("valor_absoluto", "cobrado_ano", "valor absoluto da dívida"),
    ("porte", "receita_anual", "porte (receita)"),
]
CORES = {"carga": "#3b6ea5", "valor_absoluto": "#7a7a7a", "porte": "#a5673b"}
TERCOS = ["baixo", "medio", "alto"]


def auc(escore: np.ndarray, alvo: np.ndarray) -> float:
    """Área sob a curva ROC pela estatística de postos: a probabilidade de uma
    operadora-ano com o desfecho ter escore maior que uma sem. 0,5 = não discrimina."""
    postos = pd.Series(escore).rank(method="average").to_numpy()
    positivos = alvo.astype(bool)
    n_pos, n_neg = int(positivos.sum()), int((~positivos).sum())
    return float((postos[positivos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def ks(escore: np.ndarray, alvo: np.ndarray) -> float:
    """Kolmogorov–Smirnov: a maior distância entre as distribuições acumuladas do escore
    nos dois grupos do desfecho."""
    ordem = np.argsort(escore, kind="stable")
    positivos = alvo[ordem].astype(bool)
    acumulado_pos = np.cumsum(positivos) / positivos.sum()
    acumulado_neg = np.cumsum(~positivos) / (~positivos).sum()
    # Em empate de escore, a distância só vale no fim do bloco de valores iguais.
    fim_do_bloco = np.r_[escore[ordem][1:] != escore[ordem][:-1], True]
    return float(np.abs(acumulado_pos - acumulado_neg)[fim_do_bloco].max())


def _por_quintil(painel: pd.DataFrame, coluna: str, faixas: int, massa_minima: int) -> pd.DataFrame:
    quintil = cortar_em_faixas(painel[coluna].to_numpy(), faixas) + 1
    grupo = painel.assign(quintil=quintil).groupby("quintil")
    tabela = pd.DataFrame({
        "n": grupo.size(),
        "casos_divida_ativa": grupo["tem_divida_ativa"].sum().astype(int),
        "cobrado_reais": grupo["cobrado_ano"].sum(),
        "cobrado_mediana_reais": grupo["cobrado_ano"].median(),
        "cobrado_p99_reais": grupo["cobrado_ano"].quantile(0.99),
        "nao_pago_reais": grupo["nao_pago"].sum(),
        "em_aberto_reais": grupo["em_aberto_valor"].sum(),
        "adimplencia_valor_media_pct": grupo["adimplencia_valor"].mean() * 100,
    }).reset_index()
    tabela["massa_suficiente"] = tabela["n"] >= massa_minima
    tabela["taxa_divida_ativa_pct"] = tabela["casos_divida_ativa"] / tabela["n"] * 100
    tabela["pct_dos_casos"] = tabela["casos_divida_ativa"] / painel["tem_divida_ativa"].sum() * 100
    tabela["pct_do_cobrado"] = tabela["cobrado_reais"] / painel["cobrado_ano"].sum() * 100
    tabela["pct_do_nao_pago"] = tabela["nao_pago_reais"] / painel["nao_pago"].sum() * 100
    tabela["nao_pago_sobre_cobrado_pct"] = tabela["nao_pago_reais"] / tabela["cobrado_reais"] * 100
    tabela["pct_do_em_aberto"] = tabela["em_aberto_reais"] / painel["em_aberto_valor"].sum() * 100
    tabela["em_aberto_sobre_cobrado_pct"] = tabela["em_aberto_reais"] / tabela["cobrado_reais"] * 100
    return tabela


def _criterio_dentro_de_terco(painel: pd.DataFrame, medido: str, fixado: str, faixas: int,
                               massa_minima: int) -> list[dict]:
    """Gradiente de `medido` dentro de cada terço de `fixado`."""
    terco = pd.qcut(painel[fixado], len(TERCOS), labels=TERCOS)
    linhas = []
    for nivel in TERCOS:
        sub = painel[terco == nivel]
        quintil = cortar_em_faixas(sub[medido].to_numpy(), faixas)
        tem = sub["tem_divida_ativa"].to_numpy()
        taxas = [float(tem[quintil == f].mean()) for f in range(faixas)]
        n_minimo = int(min((quintil == f).sum() for f in range(faixas)))
        linhas.append({
            "terco_fixado": nivel, "n_total": int(len(sub)),
            "massa_suficiente": n_minimo >= massa_minima,
            "q1_pct": round(taxas[0] * 100, 2), "q5_pct": round(taxas[-1] * 100, 2),
            "razao_q5_q1": round(taxas[-1] / taxas[0], 2) if taxas[0] else None,
        })
    return linhas


def _figura(quintis: pd.DataFrame, resumo: pd.DataFrame) -> None:
    figura, (esq, dir_) = plt.subplots(1, 2, figsize=(11.5, 4.4))

    for chave, _, rotulo in CRITERIOS:
        sub = quintis[quintis["criterio"] == chave]
        esq.plot(sub["quintil"], sub["em_aberto_sobre_cobrado_pct"], marker="o",
                 color=CORES[chave], label=rotulo)
    esq.set_xticks(range(1, 6), [f"{i}º" for i in range(1, 6)])
    esq.set_xlabel("quintil do próprio critério (1º = menor, 5º = maior)")
    esq.set_ylabel("% do valor cobrado que ficou em aberto")
    esq.set_ylim(0, 100)
    esq.set_title("Valor em aberto (sem pagamento nem parcelamento),\npor quintil de cada critério",
                  fontsize=10)
    esq.legend(frameon=False, fontsize=9)
    esq.spines[["top", "right"]].set_visible(False)

    resumo = resumo.set_index("criterio")
    indicadores = [("pct_dos_casos_no_topo", "casos de\ndívida ativa"),
                   ("pct_do_cobrado_no_topo", "valor\ncobrado"),
                   ("pct_do_em_aberto_no_topo", "valor em\naberto")]
    largura = 0.8 / len(CRITERIOS)
    x = np.arange(len(indicadores))
    for i, (chave, _, rotulo) in enumerate(CRITERIOS):
        valores = [resumo.loc[chave, coluna] for coluna, _ in indicadores]
        barras = dir_.bar(x + (i - (len(CRITERIOS) - 1) / 2) * largura, valores, largura,
                          color=CORES[chave], label=rotulo)
        for barra, v in zip(barras, valores):
            dir_.text(barra.get_x() + barra.get_width() / 2, v + 1.2, f"{v:.0f}%",
                      ha="center", va="bottom", fontsize=8)
    dir_.axhline(20, color="#bbbbbb", linewidth=0.8, linestyle="--")
    dir_.text(len(indicadores) - 0.55, 21, "20% = fila sem critério", fontsize=7.5,
              color="#888888", ha="right")
    dir_.set_xticks(x, [rotulo for _, rotulo in indicadores])
    dir_.set_ylabel("% do total que cai no quintil de topo")
    dir_.set_ylim(0, 100)
    dir_.set_title("O que o quintil de topo de cada critério alcança", fontsize=10)
    dir_.spines[["top", "right"]].set_visible(False)

    figura.suptitle("Três ordenações da fila — painel 2015–2019, operadora × ano", fontsize=11)
    figura.tight_layout()
    FIGURAS.mkdir(parents=True, exist_ok=True)
    figura.savefig(FIGURA, dpi=140)
    plt.close(figura)


def main() -> int:
    p = parametros()
    faixas = p["metrica"]["faixas"]
    massa_minima = p["metrica"]["massa_minima_celula"]

    with Execucao("i4_ordenacoes_da_fila") as execucao:
        execucao.entrada(PAINEL_MADURO_COM_CARGA)
        painel = pd.read_parquet(PAINEL_MADURO_COM_CARGA)
        assert not painel.empty, "painel-maduro vazio — lado vazio é erro, não zero"
        painel["tem_divida_ativa"] = painel["n_divida_ativa"] > 0
        painel["nao_pago"] = painel["cobrado_ano"] - painel["pago_valor"]
        assert (painel["nao_pago"] >= -0.005).all(), "valor pago maior que o cobrado em alguma linha"
        assert (painel["em_aberto_valor"] >= -0.005).all(), "pago + parcelado maior que o cobrado"
        alvo = painel["tem_divida_ativa"].to_numpy()

        partes, linhas_resumo = [], []
        for chave, coluna, _ in CRITERIOS:
            parte = _por_quintil(painel, coluna, faixas, massa_minima)
            parte.insert(0, "criterio", chave)
            partes.append(parte)
            base, topo = parte.iloc[0], parte.iloc[-1]
            linhas_resumo.append({
                "criterio": chave,
                "razao_q5_q1": round(float(topo["taxa_divida_ativa_pct"] / base["taxa_divida_ativa_pct"]), 3),
                "auc": round(auc(painel[coluna].to_numpy(), alvo), 4),
                "ks": round(ks(painel[coluna].to_numpy(), alvo), 4),
                "pct_dos_casos_no_topo": round(float(topo["pct_dos_casos"]), 2),
                "pct_do_cobrado_no_topo": round(float(topo["pct_do_cobrado"]), 2),
                "pct_do_nao_pago_no_topo": round(float(topo["pct_do_nao_pago"]), 2),
                "pct_do_em_aberto_no_topo": round(float(topo["pct_do_em_aberto"]), 2),
                "em_aberto_sobre_cobrado_q1_pct": round(float(base["em_aberto_sobre_cobrado_pct"]), 2),
                "em_aberto_sobre_cobrado_q5_pct": round(float(topo["em_aberto_sobre_cobrado_pct"]), 2),
                "nao_pago_sobre_cobrado_q1_pct": round(float(base["nao_pago_sobre_cobrado_pct"]), 2),
                "nao_pago_sobre_cobrado_q5_pct": round(float(topo["nao_pago_sobre_cobrado_pct"]), 2),
            })
        colunas = ["criterio", "quintil", "n", "massa_suficiente", "casos_divida_ativa",
                   "taxa_divida_ativa_pct", "pct_dos_casos", "cobrado_reais",
                   "cobrado_mediana_reais", "cobrado_p99_reais", "pct_do_cobrado",
                   "em_aberto_reais", "pct_do_em_aberto", "em_aberto_sobre_cobrado_pct",
                   "nao_pago_reais", "pct_do_nao_pago", "nao_pago_sobre_cobrado_pct",
                   "adimplencia_valor_media_pct"]
        quintis = pd.concat(partes, ignore_index=True)[colunas].round({
            "em_aberto_reais": 2, "pct_do_em_aberto": 2, "em_aberto_sobre_cobrado_pct": 2,
            "taxa_divida_ativa_pct": 2, "pct_dos_casos": 2, "cobrado_reais": 2,
            "cobrado_mediana_reais": 2, "cobrado_p99_reais": 2, "pct_do_cobrado": 2,
            "nao_pago_reais": 2, "pct_do_nao_pago": 2, "nao_pago_sobre_cobrado_pct": 2,
            "adimplencia_valor_media_pct": 2,
        })
        resumo = pd.DataFrame(linhas_resumo)

        nome = {"carga": "carga", "cobrado_ano": "valor_absoluto"}
        cruzada = pd.DataFrame([
            {"criterio_medido": nome[medido], "criterio_fixado": nome[fixado], **linha}
            for medido, fixado in [("carga", "cobrado_ano"), ("cobrado_ano", "carga")]
            for linha in _criterio_dentro_de_terco(painel, medido, fixado, faixas, massa_minima)
        ])

        TABELAS.mkdir(parents=True, exist_ok=True)
        quintis.to_csv(TABELA_QUINTIS, index=False)
        resumo.to_csv(TABELA_RESUMO, index=False)
        cruzada.to_csv(TABELA_CRUZADA, index=False)
        _figura(quintis, resumo)
        for caminho in [TABELA_QUINTIS, TABELA_RESUMO, TABELA_CRUZADA, FIGURA]:
            execucao.saida(caminho)

        execucao.evento("ordenações da fila medidas",
                         cobrado_no_painel_reais=round(float(painel["cobrado_ano"].sum()), 2),
                         nao_pago_no_painel_reais=round(float(painel["nao_pago"].sum()), 2),
                         em_aberto_no_painel_reais=round(float(painel["em_aberto_valor"].sum()), 2),
                         casos_no_painel=int(alvo.sum()),
                         resumo=resumo.to_dict("records"))
        print(resumo.to_string(index=False))
        print()
        print(cruzada.to_string(index=False))
        print(f"[ordenacoes_da_fila] {TABELA_QUINTIS.name}, {TABELA_RESUMO.name}, "
              f"{TABELA_CRUZADA.name}, {FIGURA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
