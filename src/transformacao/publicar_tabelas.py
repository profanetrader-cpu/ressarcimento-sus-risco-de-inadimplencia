"""Tabelas de publicação — I5/G6 (plano §6 e §7, RQ4: "4-publicacao/ é derivada de
`relatorios/tabelas/` por código", nunca copiada à mão).

Nenhum número deste módulo é digitado: cada tabela é **lida** de `relatorios/tabelas/` —
a origem única do número de resultado — e só reformatada para o consumo do painel
(fração vira percentual, faixa numérica vira rótulo, estimando ganha a pergunta que
responde). Se um número mudar em `relatorios/tabelas/`, este script muda o painel na
próxima execução; não há segunda fonte para divergir dele.

Produz cinco tabelas em `dados/processados/4-publicacao/`:

- `painel_gradiente.csv` — taxa do desfecho por quintil, com IC, para a carga (dois
  estimandos) e os dois comparadores (valor absoluto e porte). Nenhum é causal.
- `painel_ordenacoes.csv` — o que cada ordenação da fila alcança, em casos e em valor
  (`ordenacoes-da-fila.csv` + `ordenacoes-resumo.csv`).
- `painel_composicao.csv` — composição do desfecho por faixa de carga (ADR-007), em
  formato longo.
- `painel_limite_de_escopo.csv` — quebra por modalidade, com intervalo, e a modalidade
  que fica abaixo do limiar do projeto marcada em `limite_de_escopo`.
- `painel_volume.csv` — volume das quatro fontes de modelagem (RQ10).
"""
from __future__ import annotations

import pandas as pd

from src.comum.config import PUBLICACAO, TABELAS, parametros
from src.comum.registro import Execucao

EFEITO = TABELAS / "efeito-carga-vs-porte.csv"
ORDENACOES = TABELAS / "ordenacoes-da-fila.csv"
ORDENACOES_RESUMO = TABELAS / "ordenacoes-resumo.csv"
COMPOSICAO = TABELAS / "composicao-desfecho-por-faixa.csv"
MODALIDADE = TABELAS / "estratificacao-modalidade.csv"
VOLUME = TABELAS / "volume-por-fonte.csv"
REQUISITOS = [EFEITO, ORDENACOES, ORDENACOES_RESUMO, COMPOSICAO, MODALIDADE, VOLUME]

SAIDA_GRADIENTE = PUBLICACAO / "painel_gradiente.csv"
SAIDA_ORDENACOES = PUBLICACAO / "painel_ordenacoes.csv"
SAIDA_COMPOSICAO = PUBLICACAO / "painel_composicao.csv"
SAIDA_LIMITE_DE_ESCOPO = PUBLICACAO / "painel_limite_de_escopo.csv"
SAIDA_VOLUME = PUBLICACAO / "painel_volume.csv"

# Rótulo, critério de ordenação e pergunta respondida por estimando (plano §1).
ROTULOS_ESTIMANDO = {
    "carga_coorte_inteira": {
        "criterio": "carga", "rotulo": "Carga — coorte inteira (2015-2019)",
        "pergunta": "Associação na população que existiu",
    },
    "carga_sobreviventes": {
        "criterio": "carga", "rotulo": "Carga — operadoras ainda cobradas em 2025",
        "pergunta": ("Discriminação entre operadoras que seguem recebendo cobrança — condiciona "
                      "em permanecer no programa, variável posterior ao desfecho"),
    },
    "valor_absoluto_coorte_inteira": {
        "criterio": "valor_absoluto", "rotulo": "Valor absoluto da dívida — coorte inteira",
        "pergunta": "Comparador: a mesma pergunta, ordenando pelo valor cobrado no ano",
    },
    "porte_coorte_inteira": {
        "criterio": "porte", "rotulo": "Porte (receita anual) — coorte inteira",
        "pergunta": "Comparador: a mesma pergunta, ordenando pelo tamanho da operadora",
    },
}
ROTULOS_CRITERIO = {"carga": "Carga (dívida ÷ receita)", "valor_absoluto": "Valor absoluto da dívida",
                    "porte": "Porte (receita anual)"}

# Indicadores da composição do desfecho (ADR-007). As flags são independentes: "parcelamento
# solicitado" é qualquer GRU com pedido registrado, inclusive os deferidos e quitados.
INDICADORES_COMPOSICAO = [
    ("pct_divida_ativa", "divida_ativa", "desfecho_principal",
     "Inscrição em dívida ativa — ao menos uma GRU do ano inscrita (ADR-007)"),
    ("pct_pago", "pago_integralmente", "desfecho_secundario",
     "Todas as cobranças do ano com pagamento registrado — leitura otimista"),
    ("pct_suspensao_judicial", "suspensao_judicial", "composicao",
     "Ao menos uma GRU suspensa por decisão judicial — entra no numerador da carga, não é insolvência"),
    ("pct_parcelamento_deferido", "parcelamento_deferido", "composicao",
     "Ao menos uma GRU com parcelamento deferido ou quitado — renegociação, não calote"),
    ("pct_parcelamento_solicitado", "parcelamento_solicitado", "composicao",
     "Ao menos uma GRU com pedido de parcelamento em qualquer situação (inclui deferidos e quitados)"),
    ("pct_pendente", "pendente", "composicao",
     "Ao menos uma GRU sem pagamento, parcelamento, suspensão nem inscrição"),
]

# As quatro fontes de modelagem. A referência de reconciliação está em volume-por-fonte.csv,
# mas não é fonte de análise e não entra no painel.
ROTULOS_FONTE = {
    "ressarcimento": "Ressarcimento ao SUS (Dados Abertos)",
    "diops": "DIOPS — demonstrações contábeis trimestrais",
    "iep": "IEP — Índice de Efetivo Pagamento",
    "cadastro": "Cadastro de operadoras",
}


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise SystemExit(f"publicar_tabelas: {mensagem}")


def _gradiente() -> pd.DataFrame:
    efeito = pd.read_csv(EFEITO)
    faltando = set(ROTULOS_ESTIMANDO) - set(efeito["estimando"].unique())
    _exigir(not faltando, f"estimandos ausentes em {EFEITO.name}: {faltando}")
    sobrando = set(efeito["estimando"].unique()) - set(ROTULOS_ESTIMANDO)
    _exigir(not sobrando, f"estimandos sem rótulo em {EFEITO.name}: {sobrando} — nada é "
                          "descartado em silêncio")

    efeito = efeito.copy()
    efeito["quintil"] = efeito["faixa"].map(lambda i: f"Q{int(i) + 1}")
    for campo, coluna in [("criterio", "criterio"), ("rotulo", "rotulo_estimando"),
                          ("pergunta", "pergunta_respondida")]:
        efeito[coluna] = efeito["estimando"].map(lambda e: ROTULOS_ESTIMANDO[e][campo])
    efeito["estimativa_causal"] = False  # nenhum é causal — plano §1
    for col_frac, col_pct in [("taxa", "taxa_pct"), ("ic_baixo", "ic_baixo_pct"),
                               ("ic_alto", "ic_alto_pct")]:
        efeito[col_pct] = (efeito[col_frac] * 100).round(2)

    colunas = ["estimando", "criterio", "rotulo_estimando", "pergunta_respondida",
               "estimativa_causal", "quintil", "n", "taxa_pct", "ic_baixo_pct", "ic_alto_pct",
               "razao_extremos", "razao_ic_baixo", "razao_ic_alto",
               "razao_observado_ruido", "eta_quadrado", "replicas"]
    saida = efeito[colunas].round({"razao_extremos": 4, "razao_ic_baixo": 4, "razao_ic_alto": 4,
                                    "razao_observado_ruido": 4, "eta_quadrado": 4})
    return saida.sort_values(["estimando", "quintil"], kind="stable").reset_index(drop=True)


def _ordenacoes() -> pd.DataFrame:
    quintis = pd.read_csv(ORDENACOES)
    resumo = pd.read_csv(ORDENACOES_RESUMO)
    _exigir(set(quintis["criterio"]) == set(ROTULOS_CRITERIO), "critérios inesperados em ordenações")
    saida = quintis.merge(resumo[["criterio", "razao_q5_q1", "auc", "ks"]], on="criterio",
                          how="left", validate="many_to_one")
    saida.insert(1, "rotulo_criterio", saida["criterio"].map(ROTULOS_CRITERIO))
    saida["quintil"] = saida["quintil"].map(lambda i: f"Q{int(i)}")
    colunas = ["criterio", "rotulo_criterio", "quintil", "n", "taxa_divida_ativa_pct",
               "pct_dos_casos", "pct_do_cobrado", "pct_do_em_aberto", "em_aberto_sobre_cobrado_pct",
               "nao_pago_sobre_cobrado_pct", "razao_q5_q1", "auc", "ks"]
    return saida[colunas]


def _composicao() -> pd.DataFrame:
    comp = pd.read_csv(COMPOSICAO)
    faltando = [col for col, *_ in INDICADORES_COMPOSICAO if col not in comp.columns]
    _exigir(not faltando, f"colunas ausentes em {COMPOSICAO.name}: {faltando}")

    linhas = []
    for ordem, (_, linha) in enumerate(comp.iterrows()):
        for col, indicador, tipo, descricao in INDICADORES_COMPOSICAO:
            linhas.append({
                "_ordem": ordem,
                "faixa_carga": linha["faixa_carga"],
                "n_operadora_anos": int(linha["n_operadora_anos"]),
                "massa_suficiente": bool(linha["massa_suficiente"]),
                "carga_mediana": linha["carga_mediana"],
                "indicador": indicador, "tipo": tipo, "descricao": descricao,
                "percentual": linha[col],
            })
    saida = pd.DataFrame(linhas)
    return (saida.sort_values(["_ordem", "indicador"], kind="stable")
            .drop(columns="_ordem").reset_index(drop=True))


def _limite_de_escopo() -> pd.DataFrame:
    modalidade = pd.read_csv(MODALIDADE).copy()
    gradiente_minimo = parametros()["criterios_de_fracasso"]["gradiente_minimo"]
    total_n = int(modalidade["n_total"].sum())

    def situacao(linha) -> str:
        if not linha["massa_suficiente"]:
            return "massa insuficiente para testar (abaixo do piso por faixa)"
        if pd.isna(linha["razao"]):
            return "sinal correto, razão indefinida (C1 = 0%)"
        if linha["razao"] >= gradiente_minimo:
            return "critério discrimina"
        if pd.notna(linha["razao_ic_baixo"]) and linha["razao_ic_baixo"] > 1:
            return "limite de escopo — efeito menor que o limiar, mas distinguível de 1"
        return "limite de escopo — efeito abaixo do limiar e intervalo inclui 1"

    def eh_limite_de_escopo(linha) -> bool:
        return bool(linha["massa_suficiente"] and pd.notna(linha["razao"])
                    and linha["razao"] < gradiente_minimo)

    modalidade["fracao_do_painel_pct"] = (modalidade["n_total"] / total_n * 100).round(2)
    modalidade["limiar_gradiente_minimo"] = gradiente_minimo
    modalidade["situacao"] = modalidade.apply(situacao, axis=1)
    modalidade["limite_de_escopo"] = modalidade.apply(eh_limite_de_escopo, axis=1)

    colunas = ["MODALIDADE_OPERADORA", "n_total", "fracao_do_painel_pct", "massa_suficiente",
               "c1_pct", "c5_pct", "razao", "razao_ic_baixo", "razao_ic_alto",
               "razao_cortes_globais", "limiar_gradiente_minimo", "situacao", "limite_de_escopo"]
    return (modalidade[colunas]
            .sort_values(["n_total", "MODALIDADE_OPERADORA"], ascending=[False, True], kind="stable")
            .reset_index(drop=True))


def _volume() -> pd.DataFrame:
    volume = pd.read_csv(VOLUME)
    faltando = set(ROTULOS_FONTE) - set(volume["fonte"])
    _exigir(not faltando, f"fontes ausentes em {VOLUME.name}: {faltando}")
    volume = volume[volume["fonte"].isin(ROTULOS_FONTE)].copy()
    volume["rotulo_fonte"] = volume["fonte"].map(ROTULOS_FONTE)
    volume["pct_do_volume_total"] = (volume["bytes"] / volume["bytes"].sum() * 100).round(2)
    colunas = ["fonte", "rotulo_fonte", "arquivos", "bytes", "mebibytes", "pct_do_volume_total"]
    return volume[colunas].sort_values("bytes", ascending=False, kind="stable").reset_index(drop=True)


def main() -> int:
    faltando = [caminho.name for caminho in REQUISITOS if not caminho.exists()]
    _exigir(not faltando, f"faltam tabelas de origem em relatorios/tabelas/: {faltando} — rode "
                          "as etapas que as produzem antes desta ('./tarefa tudo' roda todas).")

    with Execucao("i5_publicar_tabelas") as execucao:
        for caminho in REQUISITOS:
            execucao.entrada(caminho)
        PUBLICACAO.mkdir(parents=True, exist_ok=True)

        saidas = [(SAIDA_GRADIENTE, _gradiente()), (SAIDA_ORDENACOES, _ordenacoes()),
                  (SAIDA_COMPOSICAO, _composicao()), (SAIDA_LIMITE_DE_ESCOPO, _limite_de_escopo()),
                  (SAIDA_VOLUME, _volume())]
        for caminho, tabela in saidas:
            tabela.to_csv(caminho, index=False)
            execucao.saida(caminho)
            print(f"[publicar_tabelas] {caminho.name}: {len(tabela)} linhas")

        limite = dict(saidas)[SAIDA_LIMITE_DE_ESCOPO]
        modalidades_limite = limite.loc[limite["limite_de_escopo"], "MODALIDADE_OPERADORA"].tolist()
        execucao.evento("tabelas de publicação derivadas",
                         linhas={caminho.name: len(tabela) for caminho, tabela in saidas},
                         modalidades_no_limite_de_escopo=modalidades_limite)
        print(f"[publicar_tabelas] limite de escopo em: {modalidades_limite or 'nenhuma'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
