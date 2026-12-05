"""Estratificação por modalidade, UF e faixa de porte — I3/G4.

Defesa 2 do ADR-004 contra o risco principal ("carga é só tamanho disfarçado"): se o
gradiente desaparecesse dentro de cada faixa de porte, a carga seria porte com um passo
extra. Aqui ele é testado nas três estratificações que o plano pede.

**Modalidade** vem da própria base de ressarcimento (contemporânea ao atendimento — a
primeira ocorrência do ano, na ordem dos arquivos; modalidade muda raramente dentro de
um ano). **UF** vem do cadastro atual da ANS — instantâneo de 02/09/2026, **não
contemporâneo aos anos do painel** —, e essa data acompanha a tabela publicada, como o
G4 exige para toda covariável que não é medida no próprio ano.

Cada razão por estrato sai com **intervalo de 95% pelo mesmo bootstrap agrupado na
operadora** (ADR-006), reamostrando dentro do estrato. Sem o intervalo não há como
distinguir "o efeito é menor aqui" de "aqui não há efeito" — e essa distinção é o que
decide como um limite de escopo é descrito.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.comum.bootstrap import bootstrap_gradiente, cortar_em_faixas
from src.comum.config import ANALITICO, CONFORMADO, TABELAS, parametros
from src.comum.registro import Execucao

PAINEL_MADURO_COM_CARGA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
ATENDIMENTOS = CONFORMADO / "ressarcimento" / "atendimentos.parquet"
CADASTRO_ATIVAS = CONFORMADO / "cadastro" / "ativas.parquet"
CADASTRO_CANCELADAS = CONFORMADO / "cadastro" / "canceladas.parquet"
DATA_SNAPSHOT_CADASTRO = "2026-09-02"  # data do congelamento da I1 (MANIFESTO.md)

TABELA_MODALIDADE = TABELAS / "estratificacao-modalidade.csv"
TABELA_PORTE = TABELAS / "estratificacao-porte.csv"
TABELA_UF = TABELAS / "estratificacao-uf.csv"


def _modalidade_por_operadora_ano() -> pd.DataFrame:
    at = pd.read_parquet(ATENDIMENTOS, columns=["REGISTRO_OPERADORA", "ano_competencia",
                                                  "MODALIDADE_OPERADORA"])
    at["ano"] = at["ano_competencia"].astype(int)
    primeira = at.drop_duplicates(subset=["REGISTRO_OPERADORA", "ano"], keep="first")
    return primeira[["REGISTRO_OPERADORA", "ano", "MODALIDADE_OPERADORA"]]


def _uf_por_operadora() -> pd.DataFrame:
    ativas = pd.read_parquet(CADASTRO_ATIVAS, columns=["REGISTRO_OPERADORA", "UF"])
    canceladas = pd.read_parquet(CADASTRO_CANCELADAS, columns=["REGISTRO_OPERADORA", "UF"])
    return pd.concat([ativas, canceladas], ignore_index=True).drop_duplicates("REGISTRO_OPERADORA")


def _ic_da_razao(sub: pd.DataFrame, faixas: int, incerteza: dict, semente: int) -> tuple:
    """Intervalo da razão entre faixas extremas de carga dentro do estrato — mesmo motor
    do efeito principal, reamostrando as operadoras do próprio estrato."""
    r = bootstrap_gradiente(
        sub["REGISTRO_OPERADORA"].to_numpy(), sub["carga"].to_numpy(),
        sub["tem_divida_ativa"].to_numpy().astype(float), faixas,
        incerteza["replicas"], semente, incerteza["nivel"],
    )
    if np.isnan(r["razao_ic_baixo"]):
        return None, None
    return round(r["razao_ic_baixo"], 2), round(r["razao_ic_alto"], 2)


def _gradiente_por_grupo(df: pd.DataFrame, coluna_grupo: str, faixas: int, massa_minima: int,
                          incerteza: dict, semente: int) -> pd.DataFrame:
    """`massa_minima` é o piso **por célula** (ADR-006, `config/parametros.yml`) — não
    dividido pelo número de faixas. Um estrato só é testável se cada uma das `faixas`
    bandas puder, em princípio, alcançar esse piso: pré-filtro em `faixas * massa_minima`,
    e o piso real é conferido banda a banda depois do corte, não suposto do total."""
    linhas = []
    for i, (grupo, sub) in enumerate(df.groupby(coluna_grupo, observed=True)):
        n_total = len(sub)
        if n_total < faixas * massa_minima:
            linhas.append({coluna_grupo: grupo, "n_total": n_total, "massa_suficiente": False,
                            "c1_pct": None, "c5_pct": None, "razao": None, "sinal_invertido": None,
                            "razao_ic_baixo": None, "razao_ic_alto": None,
                            "n_c1_cortes_globais": None, "n_c5_cortes_globais": None,
                            "razao_cortes_globais": None})
            continue
        faixa = pd.qcut(sub["carga"], faixas, labels=[f"C{i+1}" for i in range(faixas)],
                         duplicates="drop")
        taxas = sub.groupby(faixa, observed=True)["tem_divida_ativa"].mean()
        n_por_faixa = sub.groupby(faixa, observed=True).size()
        massa_ok = bool((n_por_faixa >= massa_minima).all())
        c1, c5 = taxas.iloc[0], taxas.iloc[-1]
        ic_baixo, ic_alto = _ic_da_razao(sub, faixas, incerteza, semente + i) if (massa_ok and c1) \
            else (None, None)
        # Segunda leitura, com os cortes da coorte inteira: é a faixa em que a operadora
        # cairia numa fila única, sem recalcular quintis por estrato. As células ficam
        # desiguais, por isso vai com o n de cada ponta.
        base_global, topo_global = sub[sub["faixa_global"] == 0], sub[sub["faixa_global"] == faixas - 1]
        taxa_base = float(base_global["tem_divida_ativa"].mean()) if len(base_global) else float("nan")
        taxa_topo = float(topo_global["tem_divida_ativa"].mean()) if len(topo_global) else float("nan")
        linhas.append({
            coluna_grupo: grupo, "n_total": n_total, "massa_suficiente": massa_ok,
            "c1_pct": round(c1 * 100, 2), "c5_pct": round(c5 * 100, 2),
            "razao": round(c5 / c1, 2) if c1 else None,
            "sinal_invertido": bool(c5 < c1) if massa_ok else None,
            "razao_ic_baixo": ic_baixo, "razao_ic_alto": ic_alto,
            "n_c1_cortes_globais": int(len(base_global)), "n_c5_cortes_globais": int(len(topo_global)),
            "razao_cortes_globais": round(taxa_topo / taxa_base, 2) if taxa_base > 0 else None,
        })
    return pd.DataFrame(linhas)


def _gradiente_uf_dois_grupos(df: pd.DataFrame, massa_minima: int) -> pd.DataFrame:
    """UF tem massa insuficiente para 5 faixas na maioria dos estados — 2 grupos
    (abaixo/acima da mediana de carga) é o que a massa permite testar. `massa_minima` é
    o piso por célula, o mesmo das outras estratificações — cada um dos 2 grupos precisa
    alcançá-lo, não uma fração diluída dele."""
    linhas = []
    for uf, sub in df.groupby("UF", observed=True):
        n_total = len(sub)
        if n_total < 2 * massa_minima:
            linhas.append({"UF": uf, "n_total": n_total, "massa_suficiente": False,
                            "baixa_pct": None, "alta_pct": None, "razao": None, "sinal_invertido": None})
            continue
        mediana = sub["carga"].median()
        grupo_baixo = sub[sub["carga"] <= mediana]
        grupo_alto = sub[sub["carga"] > mediana]
        massa_ok = len(grupo_baixo) >= massa_minima and len(grupo_alto) >= massa_minima
        if not massa_ok:
            linhas.append({"UF": uf, "n_total": n_total, "massa_suficiente": False,
                            "baixa_pct": None, "alta_pct": None, "razao": None, "sinal_invertido": None})
            continue
        baixa = grupo_baixo["tem_divida_ativa"].mean()
        alta = grupo_alto["tem_divida_ativa"].mean()
        linhas.append({
            "UF": uf, "n_total": n_total, "massa_suficiente": True,
            "baixa_pct": round(baixa * 100, 2), "alta_pct": round(alta * 100, 2),
            "razao": round(alta / baixa, 2) if baixa else None,
            "sinal_invertido": bool(alta < baixa),
        })
    return pd.DataFrame(linhas).sort_values(["n_total", "UF"], ascending=[False, True],
                                             kind="stable")


def main() -> int:
    with Execucao("i3_estratificacao") as execucao:
        p = parametros()
        faixas = p["metrica"]["faixas"]
        massa_minima = p["metrica"]["massa_minima_celula"]
        incerteza = p["incerteza"]
        # Sementes próprias por estratificação, afastadas das do efeito principal.
        semente = p["projeto"]["semente"]

        execucao.entrada(PAINEL_MADURO_COM_CARGA)
        painel = pd.read_parquet(PAINEL_MADURO_COM_CARGA)
        assert not painel.empty, "painel-maduro vazio — lado vazio é erro, não zero"
        painel["tem_divida_ativa"] = painel["n_divida_ativa"] > 0
        painel["faixa_global"] = cortar_em_faixas(painel["carga"].to_numpy(), faixas)

        execucao.entrada(ATENDIMENTOS)
        modalidade = _modalidade_por_operadora_ano()
        com_modalidade = painel.merge(modalidade, on=["REGISTRO_OPERADORA", "ano"], how="left",
                                      validate="one_to_one")
        sem_modalidade = int(com_modalidade["MODALIDADE_OPERADORA"].isna().sum())

        tabela_modalidade = _gradiente_por_grupo(com_modalidade, "MODALIDADE_OPERADORA", faixas,
                                                 massa_minima, incerteza, semente + 100)
        TABELA_MODALIDADE.parent.mkdir(parents=True, exist_ok=True)
        tabela_modalidade.to_csv(TABELA_MODALIDADE, index=False)
        execucao.saida(TABELA_MODALIDADE)

        porte_tercil = pd.qcut(painel["receita_anual"], 3, labels=["porte_baixo", "porte_medio", "porte_alto"])
        painel_com_porte = painel.assign(faixa_porte=porte_tercil)
        tabela_porte = _gradiente_por_grupo(painel_com_porte, "faixa_porte", faixas, massa_minima,
                                            incerteza, semente + 200)
        tabela_porte.to_csv(TABELA_PORTE, index=False)
        execucao.saida(TABELA_PORTE)

        execucao.entrada(CADASTRO_ATIVAS)
        execucao.entrada(CADASTRO_CANCELADAS)
        uf = _uf_por_operadora()
        com_uf = painel.merge(uf, on="REGISTRO_OPERADORA", how="left", validate="many_to_one")
        sem_uf = int(com_uf["UF"].isna().sum())
        tabela_uf = _gradiente_uf_dois_grupos(com_uf, massa_minima)
        tabela_uf.insert(0, "uf_medida_em", DATA_SNAPSHOT_CADASTRO)
        tabela_uf.to_csv(TABELA_UF, index=False)
        execucao.saida(TABELA_UF)

        inversoes = []
        for nome, tabela, coluna in [("modalidade", tabela_modalidade, "MODALIDADE_OPERADORA"),
                                      ("porte", tabela_porte, "faixa_porte"),
                                      ("UF", tabela_uf, "UF")]:
            invertidos = tabela[tabela["sinal_invertido"] == True]  # noqa: E712
            for _, linha in invertidos.iterrows():
                inversoes.append(f"{nome}={linha[coluna]} (n={linha['n_total']})")

        execucao.evento("estratificação concluída", modalidades=len(tabela_modalidade),
                         ufs_testadas=int(tabela_uf["massa_suficiente"].sum()),
                         inversoes=len(inversoes),
                         operadora_anos_sem_modalidade=sem_modalidade,
                         operadora_anos_sem_uf=sem_uf)

        print(f"[estratificacao] modalidade: {len(tabela_modalidade)} categorias, "
              f"{sem_modalidade} operadora-anos sem modalidade identificada")
        print(tabela_modalidade.to_string(index=False))
        print(f"\n[estratificacao] porte: 3 terços por receita anual")
        print(tabela_porte.to_string(index=False))
        print(f"\n[estratificacao] UF (medida em {DATA_SNAPSHOT_CADASTRO}, não contemporânea ao "
              f"painel): {len(tabela_uf)} UFs, {sem_uf} operadora-anos sem UF")
        print(tabela_uf.head(10).to_string(index=False))
        if inversoes:
            print(f"\n[estratificacao] AVISO: sinal invertido com massa suficiente em: "
                  f"{'; '.join(inversoes)}")
        else:
            print("\n[estratificacao] nenhuma inversão de sinal em estrato com massa suficiente")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
