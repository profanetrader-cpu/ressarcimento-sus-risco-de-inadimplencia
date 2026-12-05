"""Construção dos dois painéis — I2/G3 (ADR-005). Cada painel tem contrato próprio e
janela própria; **nenhum número é calculado sobre a união dos dois** — são construídos e
gravados em pastas separadas, e nada neste módulo os combina.

`painel-maduro` (2015–2019): grão operadora × ano, alvo observado (dívida ativa) — mede o
efeito. `painel-fluxo` (2016 em diante): grão operadora × ano, alvo é o fluxo diferenciado
do IEP — previsto para testar se o efeito atravessa a mudança de regime.

A cobertura de receita de cada painel é **publicada em tabela**
(`relatorios/tabelas/cobertura-dos-paineis.csv`), com o nível da cadeia de receita usado
(ADR-004) e a interseção de operadoras que explica a cobertura — não fica só no log.
"""
from __future__ import annotations

import pandas as pd

from src.comum.config import ANALITICO, INTEGRADO, TABELAS, parametros
from src.comum.registro import Execucao

PAINEL_MADURO_DIR = ANALITICO / "painel-maduro"
PAINEL_FLUXO_DIR = ANALITICO / "painel-fluxo"
TABELA_COBERTURA = TABELAS / "cobertura-dos-paineis.csv"


def _montar(base: pd.DataFrame, receita: pd.DataFrame, coluna_numerador: str) -> tuple:
    """Junta a receita ao numerador e separa o subconjunto com carga calculável."""
    assert not base.empty and not receita.empty, "junção com lado vazio é erro, não zero"
    painel = base.merge(receita, on=["REGISTRO_OPERADORA", "ano"], how="left",
                        validate="one_to_one")
    painel["nivel_receita"] = painel["nivel_receita"].fillna("ausente")
    com_receita = painel[painel["nivel_receita"] != "ausente"].copy()
    com_receita["carga"] = com_receita[coluna_numerador] / com_receita["receita_anual"]
    # Carga só é válida com receita positiva E numerador conhecido: no painel-fluxo, o
    # primeiro ano de cada operadora não tem fluxo (não há ano anterior para diferenciar).
    com_carga = com_receita[(com_receita["receita_anual"] > 0) & com_receita["carga"].notna()]
    return painel, com_carga


def _resumo(nome: str, janela: str, painel: pd.DataFrame, com_carga: pd.DataFrame,
            receita: pd.DataFrame, limiar: float) -> dict:
    com_receita = painel["nivel_receita"] != "ausente"
    cobertura = float(com_receita.mean())
    anos_com_diops = set(receita["ano"])
    nos_anos_com_diops = painel["ano"].isin(anos_com_diops)
    niveis = com_carga["nivel_receita"].value_counts()
    return {
        "painel": nome, "janela": janela,
        "operadora_anos": int(len(painel)),
        "operadora_anos_com_receita": int(com_receita.sum()),
        "cobertura_receita_pct": round(cobertura * 100, 2),
        "limiar_pct": round(limiar * 100, 2),
        "cobertura_ok": bool(cobertura >= limiar),
        "cobertura_nos_anos_com_diops_pct": round(float(com_receita[nos_anos_com_diops].mean()) * 100, 2),
        "operadora_anos_com_carga_valida": int(len(com_carga)),
        "operadoras_no_painel": int(painel["REGISTRO_OPERADORA"].nunique()),
        "operadoras_com_receita_em_algum_ano": int(painel.loc[com_receita, "REGISTRO_OPERADORA"].nunique()),
        "carga_por_contraprestacoes_liquidas": int(niveis.get("contraprestacoes_liquidas", 0)),
        "carga_por_receitas_assistencia_saude": int(niveis.get("receitas_assistencia_saude", 0)),
        "carga_por_receita_total": int(niveis.get("receita_total", 0)),
    }


def construir_painel_maduro() -> dict:
    p = parametros()
    ini, fim = p["janelas"]["painel_maduro"]
    numerador = pd.read_parquet(INTEGRADO / "numerador_ressarcimento.parquet")
    receita = pd.read_parquet(INTEGRADO / "receita_diops.parquet")

    painel, com_carga = _montar(numerador[numerador["ano"].between(ini, fim)].copy(),
                                receita, "cobrado_ano")
    PAINEL_MADURO_DIR.mkdir(parents=True, exist_ok=True)
    painel.to_parquet(PAINEL_MADURO_DIR / "painel-maduro.parquet", index=False)
    com_carga.to_parquet(PAINEL_MADURO_DIR / "painel-maduro-com-carga.parquet", index=False)
    return _resumo("painel-maduro", f"{ini}-{fim}", painel, com_carga, receita,
                   p["cobertura_minima"]["porte_no_painel_maduro"])


def construir_painel_fluxo() -> dict:
    p = parametros()
    ini = p["janelas"]["painel_fluxo_inicio"]
    fluxo = pd.read_parquet(INTEGRADO / "fluxo_iep.parquet")
    receita = pd.read_parquet(INTEGRADO / "receita_diops.parquet")

    janela = fluxo[fluxo["ano"] >= ini].copy()
    painel, com_carga = _montar(janela, receita, "fluxo_cobrado")
    PAINEL_FLUXO_DIR.mkdir(parents=True, exist_ok=True)
    painel.to_parquet(PAINEL_FLUXO_DIR / "painel-fluxo.parquet", index=False)
    com_carga.to_parquet(PAINEL_FLUXO_DIR / "painel-fluxo-com-carga.parquet", index=False)
    return _resumo("painel-fluxo", f"{ini}-{int(janela['ano'].max())}", painel, com_carga, receita,
                   p["cobertura_minima"]["porte_no_painel_fluxo"])


def main() -> int:
    with Execucao("i2_paineis") as execucao:
        for nome in ["numerador_ressarcimento.parquet", "receita_diops.parquet", "fluxo_iep.parquet"]:
            execucao.entrada(INTEGRADO / nome)

        maduro = construir_painel_maduro()
        fluxo = construir_painel_fluxo()

        TABELAS.mkdir(parents=True, exist_ok=True)
        pd.DataFrame([maduro, fluxo]).to_csv(TABELA_COBERTURA, index=False)
        execucao.saida(TABELA_COBERTURA)
        for nome in ["painel-maduro.parquet", "painel-maduro-com-carga.parquet"]:
            execucao.saida(PAINEL_MADURO_DIR / nome)
        for nome in ["painel-fluxo.parquet", "painel-fluxo-com-carga.parquet"]:
            execucao.saida(PAINEL_FLUXO_DIR / nome)

        execucao.evento("painel-maduro construído", **maduro)
        execucao.evento("painel-fluxo construído", **fluxo)

        for resultado in (maduro, fluxo):
            situacao = "OK" if resultado["cobertura_ok"] else "ABAIXO DO LIMIAR"
            print(f"[paineis] {resultado['painel']}: {resultado['operadora_anos']} operadora-anos, "
                  f"cobertura de receita {resultado['cobertura_receita_pct']:.2f}% "
                  f"(limiar {resultado['limiar_pct']:.0f}%) — {situacao}; "
                  f"{resultado['operadora_anos_com_carga_valida']} com carga válida")
        # O painel que mede o efeito não pode seguir abaixo do limiar: aí a execução para.
        # O painel-fluxo abaixo do limiar é ressalva declarada (docs/04 §2), não bloqueio.
        if not maduro["cobertura_ok"]:
            raise SystemExit("[paineis] painel-maduro abaixo do limiar de cobertura — "
                             "nenhuma métrica deve ser calculada sobre ele (ADR-004).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
