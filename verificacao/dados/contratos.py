"""Verificações de contrato de dado — G2/G3. Cada checagem é **não aplicável, e diz que
é**, enquanto o artefato que ela confere ainda não existe, para que `./tarefa verificar`
continue passando de clone limpo (G1) e passe a validar de verdade assim que a I1 rodar.

Uma checagem que encontra uma exceção já declarada nos documentos não devolve "passou":
levanta `Ressalva`, e o executor a conta à parte. Aprovar em silêncio o que está abaixo
do limiar seria a verificação que passa sem provar nada.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from src.comum.config import ANALITICO, CONFORMADO, RAIZ, parametros

class Ressalva(Exception):
    """Exceção conhecida e declarada: não é falha, e também não é aprovação."""


MANIFESTO = RAIZ / "dados" / "brutos" / "MANIFESTO.md"
COBERTURA_CSV = RAIZ / "relatorios" / "tabelas" / "cobertura-dos-paineis.csv"
MODALIDADE_CSV = RAIZ / "relatorios" / "tabelas" / "estratificacao-modalidade.csv"
FONTES_YML = RAIZ / "config" / "fontes.yml"
ESQUEMAS_DIR = RAIZ / "config" / "esquemas"
RECONCILIACAO_CSV = RAIZ / "relatorios" / "tabelas" / "reconciliacao.csv"
INSTANTANEO_INDICE = RAIZ / "dados" / "instantaneo" / "indice.json"
COMPOSICAO_CSV = RAIZ / "relatorios" / "tabelas" / "composicao-desfecho-por-faixa.csv"
GRADIENTE_CSV = RAIZ / "relatorios" / "tabelas" / "gradiente-preliminar.csv"
EFEITO_CSV = RAIZ / "relatorios" / "tabelas" / "efeito-carga-vs-porte.csv"
CRITERIOS_CSV = RAIZ / "relatorios" / "tabelas" / "criterios-de-fracasso.csv"
CONFRONTO_CSV = RAIZ / "relatorios" / "tabelas" / "confronto-linha-base.csv"
PUBLICACAO_DIR = RAIZ / "dados" / "processados" / "4-publicacao"
PAINEL_GRADIENTE_CSV = PUBLICACAO_DIR / "painel_gradiente.csv"
PAINEL_LIMITE_DE_ESCOPO_CSV = PUBLICACAO_DIR / "painel_limite_de_escopo.csv"


def v_manifesto_preenche_fontes():
    if not MANIFESTO.exists():
        return "não aplicável — instantâneo ainda não congelado (dados/brutos/MANIFESTO.md ausente)"
    with FONTES_YML.open(encoding="utf-8") as f:
        fontes = yaml.safe_load(f)["fontes"]
    faltando = [nome for nome, meta in fontes.items() if not meta.get("sha256") or not meta.get("url")]
    assert not faltando, f"congelado, mas config/fontes.yml não foi preenchido para: {faltando}"
    return f"{len(fontes)} fontes com URL e sha256 preenchidos após o congelamento"


def v_esquemas_tem_colunas():
    """`config/esquemas/` guarda dois tipos de contrato (plano §6: "por FONTE × SAFRA e por
    camada"): contrato de fonte bruta, com `safras`, gerado no congelamento; e contrato de
    painel analítico, com `colunas_obrigatorias`, escrito à mão na I2. Cada um é checado
    pela sua própria forma."""
    arquivos = sorted(ESQUEMAS_DIR.glob("*.yml")) if ESQUEMAS_DIR.exists() else []
    if not arquivos:
        return "não aplicável — config/esquemas/ ainda vazio (roda no congelamento)"
    contratos_de_fonte, contratos_de_painel = [], []
    for caminho in arquivos:
        with caminho.open(encoding="utf-8") as f:
            doc = yaml.safe_load(f)
        if "colunas_obrigatorias" in doc:
            assert doc["colunas_obrigatorias"], f"{caminho.name}: colunas_obrigatorias vazio"
            contratos_de_painel.append(caminho.name)
            continue
        contratos_de_fonte.append(caminho.name)
        safras = doc.get("safras", [])
        assert safras, f"{caminho.name}: nenhuma safra registrada"
        for safra in safras:
            assert safra.get("colunas"), f"{caminho.name} safra {safra.get('safra')}: sem colunas"
    return (f"{len(contratos_de_fonte)} contratos de fonte (com safra) e "
            f"{len(contratos_de_painel)} de painel (com colunas_obrigatorias), todos válidos")


def v_gru_sem_chave_vazia():
    caminho = CONFORMADO / "ressarcimento" / "gru.parquet"
    if not caminho.exists():
        return "não aplicável — conformação ainda não rodou"
    import pandas as pd
    gru = pd.read_parquet(caminho, columns=["NUMERO_GRU", "REGISTRO_OPERADORA"])
    chave = gru["REGISTRO_OPERADORA"]
    vazios = int(chave.isna().sum() + chave.isin(["000000", "000nan", "00None"]).sum()
                 + (~chave.fillna("").str.fullmatch(r"\d{6}")).sum())
    assert vazios == 0, f"{vazios} GRU(s) com REGISTRO_OPERADORA vazio ou fora de 6 dígitos"
    assert gru["NUMERO_GRU"].is_unique, "NUMERO_GRU duplicado sobrou na tabela dedplicada"
    return f"{len(gru)} GRUs, chave de operadora presente em todas, NUMERO_GRU único"


def v_reconciliacao_registrada():
    if not RECONCILIACAO_CSV.exists():
        return "não aplicável — reconciliação ainda não rodou"
    import pandas as pd
    tabela = pd.read_csv(RECONCILIACAO_CSV)
    assert not tabela.empty, "tabela de reconciliação vazia"
    assert tabela["diferenca_pct"].notna().all(), \
        "diferença percentual nula — reconciliação precisa ser registrada mesmo quando não fecha"
    tolerancia = parametros()["reconciliacao"]["tolerancia_pct"]
    pior = float(tabela["diferenca_pct"].abs().max())
    if pior > tolerancia:
        raise Ressalva(f"reconciliação registrada, mas fora da tolerância de {tolerancia}%: "
                       f"maior diferença {pior}%")
    return (f"{len(tabela)} grandeza(s) reconciliada(s) contra o total oficial; maior diferença "
            f"{pior}% (tolerância {tolerancia}%)")


def v_instantaneo_fatiado_sob_limite():
    if not INSTANTANEO_INDICE.exists():
        return "não aplicável — instantâneo ainda não publicado (dados/instantaneo/indice.json ausente)"
    import json
    LIMITE_GITHUB = 100 * 1024 * 1024
    indice = json.loads(INSTANTANEO_INDICE.read_text(encoding="utf-8"))
    for entrada in indice["arquivos"]:
        caminho_montagem = (INSTANTANEO_INDICE.parent /
                             (Path(entrada["caminho_em_brutos"]).parent))
        for pedaco in caminho_montagem.glob("*.part*"):
            assert pedaco.stat().st_size <= LIMITE_GITHUB, \
                f"{pedaco.name}: {pedaco.stat().st_size} B excede o limite do GitHub"
    return f"{len(indice['arquivos'])} arquivos publicados em dados/instantaneo/, nenhum pedaço acima de 100 MiB"


def v_paineis_contrato_satisfeito():
    caminho_maduro = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
    caminho_fluxo = ANALITICO / "painel-fluxo" / "painel-fluxo-com-carga.parquet"
    if not caminho_maduro.exists() or not caminho_fluxo.exists():
        return "não aplicável — I2 ainda não rodou (painéis ausentes)"
    import numpy as np
    import pandas as pd
    p = parametros()
    numerador = {"painel-maduro": "cobrado_ano", "painel-fluxo": "fluxo_cobrado"}
    for nome, caminho in [("painel-maduro", caminho_maduro), ("painel-fluxo", caminho_fluxo)]:
        with (ESQUEMAS_DIR / f"{nome}.yml").open(encoding="utf-8") as f:
            contrato = yaml.safe_load(f)
        painel = pd.read_parquet(caminho)
        faltando = set(contrato["colunas_obrigatorias"]) - set(painel.columns)
        assert not faltando, f"{nome}: colunas do contrato ausentes: {faltando}"
        assert not painel.duplicated(contrato["chave"]).any(), f"{nome}: chave {contrato['chave']} repetida"
        assert painel["REGISTRO_OPERADORA"].str.fullmatch(r"\d{6}").all(), f"{nome}: chave fora de 6 dígitos"
        assert (painel["receita_anual"] > 0).all(), f"{nome}: receita nula ou negativa no painel com carga"
        assert painel["carga"].notna().all() and np.isfinite(painel["carga"]).all(), \
            f"{nome}: carga nula ou infinita contada como válida"
        assert np.allclose(painel["carga"], painel[numerador[nome]] / painel["receita_anual"]), \
            f"{nome}: carga não é numerador ÷ receita"
    ini, fim = p["janelas"]["painel_maduro"]
    maduro = pd.read_parquet(caminho_maduro, columns=["ano"])
    assert maduro["ano"].between(ini, fim).all(), "painel-maduro com ano fora da janela declarada"
    return ("os dois painéis têm as colunas do contrato, chave única, receita positiva, carga "
            "definida e igual a numerador ÷ receita; painel-maduro dentro da janela")


def v_cobertura_dos_paineis_medida():
    if not COBERTURA_CSV.exists():
        return "não aplicável — I2 ainda não rodou (cobertura-dos-paineis.csv ausente)"
    import pandas as pd
    tabela = pd.read_csv(COBERTURA_CSV).set_index("painel")
    assert {"painel-maduro", "painel-fluxo"} <= set(tabela.index), "tabela de cobertura sem os dois painéis"
    maduro, fluxo = tabela.loc["painel-maduro"], tabela.loc["painel-fluxo"]
    assert maduro["cobertura_receita_pct"] >= maduro["limiar_pct"], (
        f"painel-maduro abaixo do limiar: {maduro['cobertura_receita_pct']}% < {maduro['limiar_pct']}%")
    if fluxo["cobertura_receita_pct"] < fluxo["limiar_pct"]:
        raise Ressalva(f"painel-maduro {maduro['cobertura_receita_pct']}% (limiar "
                       f"{maduro['limiar_pct']:.0f}%, ok); painel-fluxo {fluxo['cobertura_receita_pct']}% "
                       f"abaixo do limiar de {fluxo['limiar_pct']:.0f}% — declarado em "
                       "docs/04-analise-exploratoria.md §5; nenhum resultado depende dele")
    return (f"painel-maduro {maduro['cobertura_receita_pct']}% e painel-fluxo "
            f"{fluxo['cobertura_receita_pct']}%, ambos acima do limiar")


def v_faixas_coincidem_entre_modulos():
    """O motor de bootstrap corta faixas com intervalos fechados à esquerda; as tabelas
    descritivas usam `pandas.qcut`, fechado à direita. Só é seguro conviver com as duas
    convenções se, na amostra completa, elas atribuírem as mesmas faixas."""
    caminho = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
    if not caminho.exists():
        return "não aplicável — I2 ainda não rodou (painel-maduro ausente)"
    import pandas as pd
    from src.comum.bootstrap import cortar_em_faixas
    faixas = parametros()["metrica"]["faixas"]
    painel = pd.read_parquet(caminho, columns=["carga", "cobrado_ano", "receita_anual"])
    for coluna in painel.columns:
        motor = cortar_em_faixas(painel[coluna].to_numpy(), faixas)
        descritiva = pd.qcut(painel[coluna], faixas, labels=False).to_numpy()
        divergentes = int((motor != descritiva).sum())
        assert divergentes == 0, f"{coluna}: {divergentes} linha(s) em faixas diferentes nas duas convenções"
    return "as duas convenções de corte atribuem as mesmas faixas a carga, valor e receita"


def v_paineis_nunca_combinados():
    """ADR-005: nenhum número é calculado sobre a união dos painéis. Conferência estática:
    fora de `transformacao/paineis.py`, que constrói os dois, nenhum módulo de `src/`
    menciona os dois painéis."""
    ofensores = []
    for caminho in sorted((RAIZ / "src").rglob("*.py")):
        if caminho.name == "paineis.py":
            continue
        texto = caminho.read_text(encoding="utf-8")
        codigo = "\n".join(l for l in texto.splitlines() if not l.lstrip().startswith("#"))
        if "painel-maduro" in codigo and "painel-fluxo" in codigo:
            ofensores.append(caminho.name)
    assert not ofensores, f"módulo(s) que referenciam os dois painéis: {ofensores}"
    return "nenhum módulo de src/ além de paineis.py referencia os dois painéis"


def v_nenhuma_operadora_nomeada():
    """RQ7/RT3. Procura, em todo arquivo de texto versionável fora das camadas de dado,
    a razão social, o nome fantasia e o CNPJ de cada operadora do cadastro."""
    ativas, canceladas = (CONFORMADO / "cadastro" / f"{n}.parquet" for n in ("ativas", "canceladas"))
    if not ativas.exists() or not canceladas.exists():
        return "não aplicável — cadastro ainda não conformado"
    import re
    import pandas as pd
    cadastro = pd.concat([pd.read_parquet(c, columns=["RAZAO_SOCIAL", "NOME_FANTASIA", "CNPJ"])
                          for c in (ativas, canceladas)])
    nomes = set()
    for coluna in ("RAZAO_SOCIAL", "NOME_FANTASIA"):
        for nome in cadastro[coluna].dropna().str.strip().str.upper().unique():
            # Nome de uma palavra só ou muito curto geraria falso positivo com texto comum.
            if len(nome) >= 12 and " " in nome:
                nomes.add(nome)
    cnpjs = set(cadastro["CNPJ"].dropna().str.replace(r"\D", "", regex=True))
    cnpjs = {c for c in cnpjs if len(c) == 14}

    ignorar = {"dados/brutos", "dados/instantaneo", "dados/processados/1-conformado",
               "dados/processados/2-integrado", "dados/processados/3-analitico", "logs", ".git"}
    extensoes = {".md", ".py", ".yml", ".yaml", ".csv", ".json", ".ipynb", ".sh", ".txt", ""}
    achados, lidos = [], 0
    for caminho in sorted(RAIZ.rglob("*")):
        relativo = caminho.relative_to(RAIZ).as_posix()
        if not caminho.is_file() or any(relativo.startswith(p) for p in ignorar) \
                or caminho.suffix not in extensoes or caminho.name.startswith(".execucao"):
            continue
        try:
            texto = caminho.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        lidos += 1
        maiusculo = texto.upper()
        if any(nome in maiusculo for nome in nomes) or \
                any(c in cnpjs for c in re.findall(r"(?<!\d)\d{14}(?!\d)", re.sub(r"[./-]", "", texto))):
            achados.append(relativo)
    assert not achados, f"nome ou CNPJ de operadora em arquivo versionável: {achados}"
    return (f"{lidos} arquivos de texto varridos contra {len(nomes)} nomes e {len(cnpjs)} CNPJs "
            "do cadastro: nenhuma ocorrência")


def v_composicao_antes_do_gradiente():
    if not GRADIENTE_CSV.exists():
        return "não aplicável — gradiente preliminar ainda não rodou"
    assert COMPOSICAO_CSV.exists(), (
        "gradiente-preliminar.csv existe mas composicao-desfecho-por-faixa.csv não — "
        "a composição do desfecho precisa ser publicada antes do gradiente (ADR-007, G3)"
    )
    return ("as duas tabelas existem; a ORDEM não é provada aqui — quem a impõe é "
            "gradiente_preliminar, que recusa rodar sem a composição")


def v_dois_estimandos_publicados():
    if not EFEITO_CSV.exists():
        return "não aplicável — I3 ainda não rodou (efeito-carga-vs-porte.csv ausente)"
    import pandas as pd
    tabela = pd.read_csv(EFEITO_CSV)
    esperados = {"carga_coorte_inteira", "carga_sobreviventes", "porte_coorte_inteira",
                 "valor_absoluto_coorte_inteira"}
    presentes = set(tabela["estimando"].unique())
    faltando = esperados - presentes
    assert not faltando, f"estimandos ausentes em efeito-carga-vs-porte.csv: {faltando}"
    assert tabela["ic_baixo"].notna().all() and tabela["ic_alto"].notna().all(), \
        "intervalo de confiança ausente em alguma linha — G4 exige incerteza publicada"
    return f"{len(presentes)} estimandos/comparadores publicados, todos com intervalo de confiança"


def v_criterios_de_fracasso_registrados():
    if not CRITERIOS_CSV.exists():
        return "não aplicável — I3 ainda não rodou (criterios-de-fracasso.csv ausente)"
    import pandas as pd
    tabela = pd.read_csv(CRITERIOS_CSV)
    assert not tabela.empty, "tabela de critérios de fracasso vazia"
    assert tabela["passou"].isin([True, False]).all(), \
        "algum critério sem veredito booleano — RQ14 exige o veredito registrado"
    assert CONFRONTO_CSV.exists(), \
        "critérios de fracasso avaliados mas confronto-linha-base.csv ausente — G4 exige os dois"
    n_passou = int(tabela["passou"].sum())
    return f"{n_passou}/{len(tabela)} critérios avaliados e registrados (veredito, não silêncio)"


def v_publicacao_derivada_por_codigo():
    """RQ4/RE5, G6: `4-publicacao/` é derivada de `relatorios/tabelas/` por código, e o
    painel exibe o limite de escopo. Confere os números das duas camadas um contra o
    outro e a regra do limite de escopo contra a tabela de origem — sem nome de
    modalidade embutido no teste."""
    if not PAINEL_GRADIENTE_CSV.exists():
        return "não aplicável — I5 ainda não rodou (painel_gradiente.csv ausente)"
    import pandas as pd
    esperadas = ["painel_gradiente.csv", "painel_ordenacoes.csv", "painel_composicao.csv",
                 "painel_limite_de_escopo.csv", "painel_volume.csv"]
    faltando = [nome for nome in esperadas if not (PUBLICACAO_DIR / nome).exists()]
    assert not faltando, f"tabelas de publicação ausentes em 4-publicacao/: {faltando}"

    publicado = pd.read_csv(PAINEL_GRADIENTE_CSV).drop_duplicates("estimando").set_index("estimando")
    origem = pd.read_csv(EFEITO_CSV).drop_duplicates("estimando").set_index("estimando")
    assert set(publicado.index) == set(origem.index), "estimandos diferentes entre origem e publicação"
    for coluna in ("razao_extremos", "razao_ic_baixo", "razao_ic_alto"):
        diferenca = (publicado[coluna] - origem[coluna]).abs().max()
        assert diferenca < 1e-3, f"{coluna} diverge entre origem e publicação ({diferenca})"

    limite = pd.read_csv(PAINEL_LIMITE_DE_ESCOPO_CSV).set_index("MODALIDADE_OPERADORA")
    modalidade = pd.read_csv(MODALIDADE_CSV).set_index("MODALIDADE_OPERADORA")
    minimo = parametros()["criterios_de_fracasso"]["gradiente_minimo"]
    devido = set(modalidade.index[(modalidade["massa_suficiente"] == True)  # noqa: E712
                                  & modalidade["razao"].notna() & (modalidade["razao"] < minimo)])
    marcado = set(limite.index[limite["limite_de_escopo"] == True])  # noqa: E712
    assert devido == marcado, f"limite de escopo publicado {marcado} difere do devido {devido}"
    return (f"{len(esperadas)} tabelas de publicação; razões e intervalos batem com a origem; "
            f"limite de escopo marcado em {sorted(marcado) or 'nenhuma modalidade'}")


VERIFICACOES_DE_DADOS = [
    ("manifesto_preenche_fontes", v_manifesto_preenche_fontes),
    ("esquemas_tem_colunas", v_esquemas_tem_colunas),
    ("gru_sem_chave_vazia", v_gru_sem_chave_vazia),
    ("reconciliacao_registrada", v_reconciliacao_registrada),
    ("instantaneo_fatiado_sob_limite", v_instantaneo_fatiado_sob_limite),
    ("paineis_contrato_satisfeito", v_paineis_contrato_satisfeito),
    ("cobertura_dos_paineis_medida", v_cobertura_dos_paineis_medida),
    ("faixas_coincidem_entre_modulos", v_faixas_coincidem_entre_modulos),
    ("paineis_nunca_combinados", v_paineis_nunca_combinados),
    ("nenhuma_operadora_nomeada", v_nenhuma_operadora_nomeada),
    ("composicao_antes_do_gradiente", v_composicao_antes_do_gradiente),
    ("dois_estimandos_publicados", v_dois_estimandos_publicados),
    ("criterios_de_fracasso_registrados", v_criterios_de_fracasso_registrados),
    ("publicacao_derivada_por_codigo", v_publicacao_derivada_por_codigo),
]
