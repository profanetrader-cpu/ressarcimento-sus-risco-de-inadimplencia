"""Análise descritiva — I2: distribuições, tendências e correlações (RE3).

Responde ao que uma análise exploratória tem de responder antes de qualquer métrica:
como as variáveis se distribuem, como a série se comporta no tempo, e o que anda junto
com o quê. Tudo aqui é descrição — nenhum número deste módulo é resultado do projeto, e
nenhum intervalo de confiança é calculado (isso é da I3).

Cinco saídas, cada uma com tabela em `relatorios/tabelas/` e, quando ajuda, figura:

1. **Série anual do ressarcimento** (2001–2025, toda a base de GRUs): valor cobrado e
   estado das guias por ano de competência. É onde a **maturação** aparece: nas
   competências recentes a inscrição em dívida ativa tende a zero porque ainda não houve
   tempo de inscrever, não porque as operadoras passaram a pagar (ADR-007). A figura é a
   justificativa visual da janela do painel maduro.
2. **Distribuições** das variáveis do painel maduro — e os **cortes dos quintis** dos
   três critérios de ordenação, que o ADR-004 manda publicar.
3. **Correlações de posto** (Spearman) entre as variáveis do painel. Posto, e não
   Pearson, porque valor e receita atravessam ordens de grandeza.
4. **O padrão ano a ano**: a taxa de dívida ativa por quintil de carga dentro de cada
   ano da janela, para ver se o gradiente é de um ano só ou se repete.
5. **Defasagem entre competência e emissão**: quantos anos depois do atendimento a GRU
   é emitida. Responde a "em que data a carga de um ano fica conhecida?" — pergunta que
   decide se a métrica serve para uso prospectivo ou só retrospectivo.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.comum.bootstrap import cortar_em_faixas
from src.comum.config import ANALITICO, CONFORMADO, FIGURAS, TABELAS, parametros
from src.comum.desfechos import marcar_desfechos
from src.comum.registro import Execucao

GRU_COMPLETA = CONFORMADO / "ressarcimento" / "gru.parquet"
PAINEL_MADURO_COM_CARGA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"

TABELA_SERIE = TABELAS / "serie-anual-ressarcimento.csv"
TABELA_DISTRIBUICOES = TABELAS / "distribuicoes-painel.csv"
TABELA_CORTES = TABELAS / "cortes-das-faixas.csv"
TABELA_CORRELACOES = TABELAS / "correlacoes-painel.csv"
TABELA_POR_ANO = TABELAS / "gradiente-por-ano.csv"
TABELA_DEFASAGEM = TABELAS / "defasagem-de-emissao.csv"
FIGURA_SERIE = FIGURAS / "serie-anual-ressarcimento.png"
FIGURA_DISTRIBUICOES = FIGURAS / "distribuicoes-painel.png"
FIGURA_CORRELACOES = FIGURAS / "correlacoes-painel.png"

AZUL, CINZA, MARROM, VERDE = "#3b6ea5", "#7a7a7a", "#a5673b", "#4f8a5b"
CRITERIOS = [("carga", "carga"), ("valor_absoluto", "cobrado_ano"), ("porte", "receita_anual")]
VARIAVEIS_DISTRIBUICAO = ["carga", "cobrado_ano", "receita_anual", "n_gru", "adimplencia_valor"]
ROTULOS = {
    "carga": "carga", "cobrado_ano": "valor cobrado", "receita_anual": "receita (porte)",
    "n_gru": "nº de GRUs", "tem_divida_ativa": "dívida ativa", "adimplencia_valor": "adimplência (valor)",
    "tem_suspensao_judicial": "suspensão judicial", "tem_parcelamento": "parcelamento",
}


def serie_anual() -> pd.DataFrame:
    gru = marcar_desfechos(pd.read_parquet(GRU_COMPLETA))
    assert not gru.empty, "gru.parquet vazio — lado vazio é erro, não zero"
    por_ano = gru.groupby("ano")
    tabela = pd.DataFrame({
        "n_gru": por_ano.size(),
        "operadoras": por_ano["REGISTRO_OPERADORA"].nunique(),
        "cobrado_reais": por_ano["VALOR_ORIGINAL_GRU"].sum(),
        "pct_valor_pago": por_ano["valor_pago"].sum() / por_ano["VALOR_ORIGINAL_GRU"].sum() * 100,
        "pct_grus_pagas": por_ano["flag_pago"].mean() * 100,
        "pct_grus_divida_ativa": por_ano["flag_divida_ativa"].mean() * 100,
        "pct_grus_suspensas": por_ano["flag_suspensao_judicial"].mean() * 100,
        "pct_grus_pendentes": por_ano["flag_pendente"].mean() * 100,
    }).reset_index()
    return tabela.round({"cobrado_reais": 2, "pct_valor_pago": 2, "pct_grus_pagas": 2,
                         "pct_grus_divida_ativa": 2, "pct_grus_suspensas": 2,
                         "pct_grus_pendentes": 2})


def distribuicoes(painel: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for variavel in VARIAVEIS_DISTRIBUICAO:
        s = painel[variavel]
        q = s.quantile([0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99])
        linhas.append({
            "variavel": variavel, "n": int(s.notna().sum()), "minimo": s.min(),
            "p01": q[0.01], "p05": q[0.05], "p25": q[0.25], "mediana": q[0.50],
            "p75": q[0.75], "p95": q[0.95], "p99": q[0.99], "maximo": s.max(), "media": s.mean(),
        })
    return pd.DataFrame(linhas)


def cortes(painel: pd.DataFrame, faixas: int) -> pd.DataFrame:
    """Os limites entre faixas de cada critério — os mesmos quantis que o motor usa."""
    quantis = np.linspace(0, 1, faixas + 1)[1:-1]
    linhas = []
    for chave, coluna in CRITERIOS:
        for i, valor in enumerate(np.quantile(painel[coluna].to_numpy(), quantis), start=1):
            linhas.append({"criterio": chave, "corte_entre": f"{i}º e {i+1}º quintil",
                           "percentil": int(round(quantis[i - 1] * 100)), "valor": float(valor)})
    return pd.DataFrame(linhas)


def correlacoes(painel: pd.DataFrame) -> pd.DataFrame:
    quadro = pd.DataFrame({
        "carga": painel["carga"], "cobrado_ano": painel["cobrado_ano"],
        "receita_anual": painel["receita_anual"], "n_gru": painel["n_gru"],
        "tem_divida_ativa": (painel["n_divida_ativa"] > 0).astype(float),
        "adimplencia_valor": painel["adimplencia_valor"],
        "tem_suspensao_judicial": (painel["n_suspensao_judicial"] > 0).astype(float),
        "tem_parcelamento": (painel["n_parcelamento_solicitado"] > 0).astype(float),
    })
    return quadro.corr(method="spearman").round(3)


def gradiente_por_ano(painel: pd.DataFrame, faixas: int, massa_minima: int) -> pd.DataFrame:
    linhas = []
    for ano, sub in painel.groupby("ano"):
        faixa = cortar_em_faixas(sub["carga"].to_numpy(), faixas)
        tem = (sub["n_divida_ativa"] > 0).to_numpy()
        taxas = [float(tem[faixa == f].mean()) for f in range(faixas)]
        n_min = int(min((faixa == f).sum() for f in range(faixas)))
        linha = {"ano": int(ano), "n": int(len(sub)), "massa_suficiente": n_min >= massa_minima}
        linha.update({f"c{f+1}_pct": round(taxas[f] * 100, 2) for f in range(faixas)})
        linha["razao_c5_c1"] = round(taxas[-1] / taxas[0], 2) if taxas[0] else None
        linhas.append(linha)
    return pd.DataFrame(linhas)


def defasagem_de_emissao(janela: tuple[int, int]) -> pd.DataFrame:
    """Anos entre a competência do atendimento e a emissão da GRU, nas guias da janela do
    painel maduro — em fração das GRUs e do valor, simples e acumulada."""
    gru = pd.read_parquet(GRU_COMPLETA, columns=["COMPETENCIA", "DATA_EMISSAO_GRU",
                                                    "VALOR_ORIGINAL_GRU"])
    gru["ano"] = gru["COMPETENCIA"].str.slice(0, 4).astype(int)
    gru = gru[gru["ano"].between(*janela)]
    assert gru["DATA_EMISSAO_GRU"].notna().all(), "GRU sem data de emissão na janela"
    gru["anos_ate_a_emissao"] = gru["DATA_EMISSAO_GRU"].dt.year - gru["ano"]
    por_defasagem = gru.groupby("anos_ate_a_emissao")
    tabela = pd.DataFrame({
        "n_gru": por_defasagem.size(),
        "pct_das_grus": por_defasagem.size() / len(gru) * 100,
        "pct_do_valor": por_defasagem["VALOR_ORIGINAL_GRU"].sum() / gru["VALOR_ORIGINAL_GRU"].sum() * 100,
    }).reset_index()
    tabela["pct_das_grus_acumulado"] = tabela["pct_das_grus"].cumsum()
    tabela["pct_do_valor_acumulado"] = tabela["pct_do_valor"].cumsum()
    return tabela.round(2)


def _figura_serie(tabela: pd.DataFrame, janela: tuple[int, int]) -> None:
    figura, (cima, baixo) = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True)
    cima.bar(tabela["ano"], tabela["cobrado_reais"] / 1e6, color=AZUL)
    cima.set_ylabel("valor cobrado (R$ milhões)")
    cima.set_title("Ressarcimento ao SUS por ano de competência — valor cobrado e estado das GRUs",
                   fontsize=10)
    for coluna, cor, rotulo in [("pct_grus_pagas", VERDE, "pagas"),
                                 ("pct_grus_divida_ativa", MARROM, "inscritas em dívida ativa"),
                                 ("pct_grus_suspensas", CINZA, "suspensas judicialmente"),
                                 ("pct_grus_pendentes", "#c9a227", "sem desfecho")]:
        baixo.plot(tabela["ano"], tabela[coluna], marker="o", markersize=3, color=cor, label=rotulo)
    baixo.set_ylabel("% das GRUs do ano")
    baixo.set_xlabel("ano de competência")
    baixo.legend(frameon=False, fontsize=8, ncol=2)
    for eixo in (cima, baixo):
        eixo.axvspan(janela[0] - 0.5, janela[1] + 0.5, color="#dddddd", alpha=0.5, zorder=0)
        eixo.spines[["top", "right"]].set_visible(False)
    cima.text(sum(janela) / 2, cima.get_ylim()[1] * 0.93, "janela do painel maduro",
              ha="center", fontsize=8, color="#555555")
    figura.tight_layout()
    figura.savefig(FIGURA_SERIE, dpi=140)
    plt.close(figura)


def _figura_distribuicoes(painel: pd.DataFrame, tabela_cortes: pd.DataFrame) -> None:
    figura, eixos = plt.subplots(1, 3, figsize=(11, 3.6))
    for eixo, (chave, coluna), cor in zip(eixos, CRITERIOS, [AZUL, CINZA, MARROM]):
        eixo.hist(np.log10(painel[coluna]), bins=50, color=cor)
        for valor in tabela_cortes.loc[tabela_cortes["criterio"] == chave, "valor"]:
            eixo.axvline(np.log10(valor), color="black", linewidth=0.7, linestyle="--")
        eixo.set_xlabel(f"log10 de {ROTULOS[coluna]}")
        eixo.spines[["top", "right"]].set_visible(False)
    eixos[0].set_ylabel("operadora-anos")
    figura.suptitle("Distribuição dos três critérios de ordenação no painel 2015–2019 "
                    "(escala logarítmica; tracejado = cortes dos quintis)", fontsize=10)
    figura.tight_layout()
    figura.savefig(FIGURA_DISTRIBUICOES, dpi=140)
    plt.close(figura)


def _figura_correlacoes(matriz: pd.DataFrame) -> None:
    rotulos = [ROTULOS[c] for c in matriz.columns]
    figura, eixo = plt.subplots(figsize=(6.6, 5.6))
    imagem = eixo.imshow(matriz.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
    eixo.set_xticks(range(len(rotulos)), rotulos, rotation=45, ha="right", fontsize=8)
    eixo.set_yticks(range(len(rotulos)), rotulos, fontsize=8)
    for i in range(len(rotulos)):
        for j in range(len(rotulos)):
            valor = matriz.iat[i, j]
            eixo.text(j, i, f"{valor:.2f}".replace(".", ","), ha="center", va="center", fontsize=7,
                      color="white" if abs(valor) > 0.55 else "black")
    figura.colorbar(imagem, ax=eixo, fraction=0.046, pad=0.04)
    eixo.set_title("Correlação de posto (Spearman) — painel 2015–2019", fontsize=10)
    figura.tight_layout()
    figura.savefig(FIGURA_CORRELACOES, dpi=140)
    plt.close(figura)


def main() -> int:
    p = parametros()
    faixas = p["metrica"]["faixas"]
    massa_minima = p["metrica"]["massa_minima_celula"]
    janela = tuple(p["janelas"]["painel_maduro"])

    with Execucao("i2_descritiva") as execucao:
        execucao.entrada(GRU_COMPLETA)
        execucao.entrada(PAINEL_MADURO_COM_CARGA)
        painel = pd.read_parquet(PAINEL_MADURO_COM_CARGA)
        assert not painel.empty, "painel-maduro vazio — lado vazio é erro, não zero"

        TABELAS.mkdir(parents=True, exist_ok=True)
        FIGURAS.mkdir(parents=True, exist_ok=True)

        tabela_serie = serie_anual()
        tabela_serie.to_csv(TABELA_SERIE, index=False)
        tabela_distribuicoes = distribuicoes(painel)
        tabela_distribuicoes.to_csv(TABELA_DISTRIBUICOES, index=False)
        tabela_cortes = cortes(painel, faixas)
        tabela_cortes.to_csv(TABELA_CORTES, index=False)
        matriz = correlacoes(painel)
        matriz.to_csv(TABELA_CORRELACOES, index_label="variavel")
        tabela_por_ano = gradiente_por_ano(painel, faixas, massa_minima)
        tabela_por_ano.to_csv(TABELA_POR_ANO, index=False)
        tabela_defasagem = defasagem_de_emissao(janela)
        tabela_defasagem.to_csv(TABELA_DEFASAGEM, index=False)

        _figura_serie(tabela_serie, janela)
        _figura_distribuicoes(painel, tabela_cortes)
        _figura_correlacoes(matriz)

        for caminho in [TABELA_SERIE, TABELA_DISTRIBUICOES, TABELA_CORTES, TABELA_CORRELACOES,
                         TABELA_POR_ANO, TABELA_DEFASAGEM, FIGURA_SERIE, FIGURA_DISTRIBUICOES,
                         FIGURA_CORRELACOES]:
            execucao.saida(caminho)

        execucao.evento("análise descritiva publicada", anos_na_serie=int(len(tabela_serie)),
                         variaveis_na_correlacao=int(len(matriz)),
                         anos_no_painel=int(len(tabela_por_ano)))
        print(tabela_serie.to_string(index=False))
        print()
        print(tabela_por_ano.to_string(index=False))
        print()
        print(tabela_defasagem.to_string(index=False))
        print(f"[descritiva] {TABELA_SERIE.name}, {TABELA_DISTRIBUICOES.name}, {TABELA_CORTES.name}, "
              f"{TABELA_CORRELACOES.name}, {TABELA_POR_ANO.name}, {TABELA_DEFASAGEM.name} e três figuras")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
