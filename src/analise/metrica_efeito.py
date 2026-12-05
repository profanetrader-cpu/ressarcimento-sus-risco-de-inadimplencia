"""Métrica e efeito — I3/G4. Mede o que o ADR-004 define: sem ele "carga" e "não
pagamento" são rótulos, não definições.

Dois estimandos da carga, nenhum apresentado como estimativa causal (plano §1):

- **Coorte inteira** — carga(operadora, ano) para toda operadora-ano do painel-maduro.
  Descreve a associação na população que existiu.
- **Sobreviventes** — restrito a operadoras que ainda geraram cobrança de ressarcimento
  no ano de referência (`config/parametros.yml: sobrevivencia.ano_de_referencia`). É o
  que uma fila de cobrança ativa usaria — mas condiciona numa variável posterior ao
  desfecho e possivelmente consequência dele. É a mesma definição da linha de base
  preliminar (`docs/07-selecao-do-problema.md` §6): presença em cobrança no ano de
  referência, não status de cadastro. Uma definição diferente produziria um número não
  comparável, e o confronto com a linha de base perderia o sentido.

Ao lado, na mesma escala e pelo mesmo motor estatístico, **os dois comparadores**:

- **Valor absoluto da dívida** (`cobrado_ano`) — o critério que a intuição sugere para
  uma fila de cobrança, e o comparador que o ADR-004 promete.
- **Porte** (`receita_anual`) — o tamanho da operadora.

Medir os três com o mesmo bootstrap, as mesmas faixas e o mesmo painel é o que permite
dizer quanto cada um discrimina, em vez de comparar medidas calibradas de formas
diferentes.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.comum.bootstrap import bootstrap_gradiente, razao_observado_ruido
from src.comum.config import ANALITICO, CONFORMADO, FIGURAS, TABELAS, parametros
from src.comum.registro import Execucao

PAINEL_MADURO_COM_CARGA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
GRU_COMPLETA = CONFORMADO / "ressarcimento" / "gru.parquet"
TABELA_EFEITO = TABELAS / "efeito-carga-vs-porte.csv"
TABELA_MONETARIA = TABELAS / "agregados-monetarios-por-faixa.csv"
FIGURA_EFEITO = FIGURAS / "efeito-carga-vs-porte.png"

# Comparadores: (rótulo, coluna que ordena as faixas, deslocamento da semente). Cada série
# tem deslocamento próprio e fixo — a carga usa 0 (coorte inteira) e 1 (sobreviventes) —,
# de modo que acrescentar um comparador não altera os números dos que já existiam.
COMPARADORES = [
    ("porte_coorte_inteira", "receita_anual", 2),
    ("valor_absoluto_coorte_inteira", "cobrado_ano", 3),
]
SERIES_DA_FIGURA = [
    ("carga_coorte_inteira", "#3b6ea5", "carga (dívida ÷ receita)"),
    ("valor_absoluto_coorte_inteira", "#7a7a7a", "valor absoluto da dívida"),
    ("porte_coorte_inteira", "#a5673b", "porte (receita)"),
]


def operadoras_sobreviventes(ano_de_referencia: int) -> set:
    gru = pd.read_parquet(GRU_COMPLETA, columns=["REGISTRO_OPERADORA", "COMPETENCIA"])
    gru["ano"] = gru["COMPETENCIA"].str.slice(0, 4).astype(int)
    sobreviventes = set(gru.loc[gru["ano"] == ano_de_referencia, "REGISTRO_OPERADORA"])
    assert sobreviventes, (f"nenhuma operadora com cobrança em {ano_de_referencia} — "
                           "recorte vazio é erro, não zero")
    return sobreviventes


def _gradiente_com_ruido(df: pd.DataFrame, coluna_metrica: str, faixas: int, replicas: int,
                          semente: int, massa_minima: int, nivel: float) -> dict:
    r = bootstrap_gradiente(
        df["REGISTRO_OPERADORA"].to_numpy(), df[coluna_metrica].to_numpy(),
        df["tem_divida_ativa"].to_numpy().astype(float), faixas, replicas, semente, nivel,
    )
    ruido = razao_observado_ruido(
        np.array([f["n"] for f in r["faixas"]]), np.array([f["taxa"] for f in r["faixas"]]),
        massa_minima=massa_minima,
    )
    r.update(ruido)
    return r


def _tabela_monetaria(df: pd.DataFrame, faixas: int) -> pd.DataFrame:
    """Nenhuma agregação monetária sem mediana e percentil 99 ao lado (G4)."""
    faixa = pd.qcut(df["carga"], faixas, labels=[f"C{i+1}" for i in range(faixas)])
    linhas = []
    for rotulo, coluna in [("cobrado_ano", "cobrado_ano"), ("receita_anual", "receita_anual")]:
        agg = df.groupby(faixa, observed=True)[coluna].agg(
            mediana="median", p99=lambda s: s.quantile(0.99), media="mean", n="size")
        agg = agg.reset_index().rename(columns={faixa.name: "faixa_carga"})
        agg.insert(0, "grandeza", rotulo)
        linhas.append(agg)
    return pd.concat(linhas, ignore_index=True)


def _figura(resultados: dict, faixas: int) -> None:
    """Visível da I3: o gradiente com intervalo, e os comparadores ao lado, no mesmo gráfico."""
    figura, eixo = plt.subplots(figsize=(8, 4.2))
    largura = 0.8 / len(SERIES_DA_FIGURA)
    x = np.arange(faixas)
    for i, (rotulo, cor, legenda) in enumerate(SERIES_DA_FIGURA):
        r = resultados[rotulo]
        taxas = [f["taxa"] * 100 for f in r["faixas"]]
        erro_baixo = [(f["taxa"] - f["ic_baixo"]) * 100 for f in r["faixas"]]
        erro_alto = [(f["ic_alto"] - f["taxa"]) * 100 for f in r["faixas"]]
        deslocamento = (i - (len(SERIES_DA_FIGURA) - 1) / 2) * largura
        eixo.bar(x + deslocamento, taxas, largura, color=cor,
                 label=f"{legenda}: {r['razao_extremos']:.2f}×".replace(".", ","),
                 yerr=[erro_baixo, erro_alto], capsize=2.5)
    eixo.set_xticks(x, [f"{i+1}º" for i in range(faixas)])
    eixo.set_xlabel("quintil do próprio critério (1º = menor, 5º = maior)")
    eixo.set_ylabel("% de operadora-anos com dívida ativa")
    eixo.set_title("Inscrição em dívida ativa por quintil de três critérios — painel 2015–2019\n"
                   "IC 95% por bootstrap agrupado na operadora; na legenda, razão 5º/1º quintil",
                   fontsize=10)
    eixo.legend(frameon=False, fontsize=9)
    eixo.spines[["top", "right"]].set_visible(False)
    figura.tight_layout()
    FIGURAS.mkdir(parents=True, exist_ok=True)
    figura.savefig(FIGURA_EFEITO, dpi=140)
    plt.close(figura)


def main() -> int:
    p = parametros()
    faixas = p["metrica"]["faixas"]
    massa_minima = p["metrica"]["massa_minima_celula"]
    replicas = p["incerteza"]["replicas"]
    nivel = p["incerteza"]["nivel"]
    semente = p["projeto"]["semente"]
    ano_de_referencia = p["sobrevivencia"]["ano_de_referencia"]
    assert p["incerteza"]["cortes_recalculados_por_replica"], \
        "o motor sempre recalcula os cortes por réplica; a configuração precisa dizer o mesmo"

    with Execucao("i3_metrica_efeito", semente=semente) as execucao:
        execucao.entrada(PAINEL_MADURO_COM_CARGA)
        execucao.entrada(GRU_COMPLETA)

        painel = pd.read_parquet(PAINEL_MADURO_COM_CARGA)
        assert not painel.empty, "painel-maduro vazio — lado vazio é erro, não zero"
        painel["tem_divida_ativa"] = painel["n_divida_ativa"] > 0

        sobreviventes = operadoras_sobreviventes(ano_de_referencia)
        painel_sobrev = painel[painel["REGISTRO_OPERADORA"].isin(sobreviventes)].copy()

        # Ordem de inserção = ordem das linhas na tabela publicada.
        resultados = {}
        resultados["carga_coorte_inteira"] = _gradiente_com_ruido(
            painel, "carga", faixas, replicas, semente, massa_minima, nivel)
        resultados["carga_sobreviventes"] = _gradiente_com_ruido(
            painel_sobrev, "carga", faixas, replicas, semente + 1, massa_minima, nivel)
        for rotulo, coluna, deslocamento in COMPARADORES:
            resultados[rotulo] = _gradiente_com_ruido(
                painel, coluna, faixas, replicas, semente + deslocamento, massa_minima, nivel)

        linhas_saida = []
        for rotulo, r in resultados.items():
            for f in r["faixas"]:
                linhas_saida.append({
                    "estimando": rotulo, "faixa": f["faixa"], "n": f["n"], "taxa": f["taxa"],
                    "ic_baixo": f["ic_baixo"], "ic_alto": f["ic_alto"],
                    "razao_extremos": r["razao_extremos"],
                    "razao_ic_baixo": r["razao_ic_baixo"], "razao_ic_alto": r["razao_ic_alto"],
                    "razao_observado_ruido": r["razao_observado_ruido"],
                    "eta_quadrado": r["eta_quadrado"],
                    "replicas": r["replicas"],
                    "replicas_com_base_zero": r["replicas_com_base_zero"],
                })
        tabela = pd.DataFrame(linhas_saida)
        TABELA_EFEITO.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_EFEITO, index=False)
        execucao.saida(TABELA_EFEITO)

        tabela_monetaria = _tabela_monetaria(painel, faixas)
        tabela_monetaria.to_csv(TABELA_MONETARIA, index=False)
        execucao.saida(TABELA_MONETARIA)

        _figura(resultados, faixas)
        execucao.saida(FIGURA_EFEITO)

        for rotulo, r in resultados.items():
            execucao.evento(f"{rotulo} calculado", razao_extremos=r["razao_extremos"],
                             razao_ic=[r["razao_ic_baixo"], r["razao_ic_alto"]],
                             razao_observado_ruido=r["razao_observado_ruido"],
                             eta_quadrado=r["eta_quadrado"], n_total=sum(f["n"] for f in r["faixas"]),
                             replicas=r["replicas"],
                             replicas_validas_na_razao=r["replicas_validas_na_razao"])
            print(f"[metrica_efeito] {rotulo}: razão C5/C1 = {r['razao_extremos']:.2f} "
                  f"IC=[{r['razao_ic_baixo']:.2f}, {r['razao_ic_alto']:.2f}] "
                  f"· obs/ruído = {r['razao_observado_ruido']:.2f} · η² = {r['eta_quadrado']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
