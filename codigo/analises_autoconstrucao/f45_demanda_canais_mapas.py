from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Iterable

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "06_dados" / "web" / "pof_2017_2018_autoconstrucao"
OUT = RAW / "processado"
MAPS = ROOT / "teses_finais" / "Brasil" / "dados" / "autoconstrucao" / "mapas"
UF_CODES = {"MG": 31, "ES": 32, "RJ": 33, "SP": 35, "PR": 41, "SC": 42, "RS": 43}
UF_NAMES = {
    31: "MG",
    32: "ES",
    33: "RJ",
    35: "SP",
    41: "PR",
    42: "SC",
    43: "RS",
}


def read_fwf(path: Path, colspecs: list[tuple[int, int]], names: list[str]) -> pd.DataFrame:
    return pd.read_fwf(path, colspecs=colspecs, names=names, dtype=str, encoding="latin1")


def numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.str.strip(), errors="coerce")


def area_from_stratum(value: str) -> str:
    if not value or value == "nan":
        return "não identificado"
    code = int(value)
    uf = code // 100
    ranges = {
        31: ((3101, 3106), (3107, 3109), (3110, 3130), (3131, 3149)),
        32: ((3201, 3202), (3203, 3205), (3206, 3211), (3212, 3215)),
        33: ((3301, 3309), (3310, 3318), (3319, 3330), (3331, 3337)),
        35: ((3501, 3509), (3510, 3515), (3516, 3536), (3537, 3553)),
        41: ((4101, 4105), (4106, 4108), (4109, 4124), (4125, 4135)),
        42: ((4201, 4202), (4203, 4204), (4205, 4217), (4218, 4226)),
        43: ((4301, 4306), (4307, 4309), (4310, 4324), (4325, 4335)),
    }
    if uf not in ranges:
        return "fora do Sul e Sudeste"
    labels = ("capital", "região metropolitana", "interior urbano", "rural")
    for label, (lower, upper) in zip(labels, ranges[uf]):
        if lower <= code <= upper:
            return label
    return "não identificado"


def income_band(value: float) -> str:
    if pd.isna(value):
        return "não informado"
    if value <= 1908:
        return "até R$ 1.908"
    if value <= 5724:
        return "R$ 1.908 a R$ 5.724"
    if value <= 9540:
        return "R$ 5.724 a R$ 9.540"
    if value <= 23850:
        return "R$ 9.540 a R$ 23.850"
    return "acima de R$ 23.850"


def channel_group(description: str) -> str:
    text = (description or "").upper()
    if "LOJA DE MATERIAL DE CONSTRUCAO" in text:
        return "loja de material de construção"
    if "CONSTRUTORA" in text or "EMPREITEIR" in text:
        return "construtora ou empreiteiro"
    if "PARTICULAR" in text or "TERCEIRO" in text:
        return "particular ou profissional autônomo"
    if any(word in text for word in ("LOJA DE TINT", "CASA DE TINT", "MADEIREIRA", "SERRALHERIA", "VIDRACARIA", "FERRAGENS", "MATERIAL ELETRICO")):
        return "loja especializada"
    if "DEPOSITO" in text or "ARMAZEM" in text:
        return "depósito ou armazém"
    if any(word in text for word in ("INTERNET", "SITE", "APLICATIVO", "MARKETPLACE")):
        return "digital"
    return "outros locais"


def hydraulic_scope(code: str, description: str = "") -> str:
    code = str(code).zfill(7)
    description = (description or "").upper()
    narrow = {
        "1101101",  # material hidráulico
        "1101103",  # cano
        "1101306",  # ralo
        "1103001",  # boia de caixa d'água
        "1104201",  # manilha
        "1104401",  # caixa de registro
    }
    broad_prefixes = ("11011", "11015", "11030", "11037", "11042", "11044", "11057", "11077")
    if code in narrow:
        return "hidráulica estrita"
    if any(term in description for term in ("MATERIAL HIDRAULICO", "CANO", "TUBO PVC", "CONEXAO HIDRAULICA")):
        return "hidráulica estrita"
    if code.startswith(broad_prefixes):
        return "hidráulica ampliada"
    if any(
        term in description
        for term in (
            "TORNEIRA",
            "RALO",
            "CAIXA DE DESCARGA",
            "CAIXA D'AGUA",
            "CAIXA DE AGUA",
            "BOIA",
            "MANILHA",
            "REGISTRO",
            "FOSSA",
            "CUBA",
            "PIA",
            "VASO SANITARIO",
            "LAVATORIO",
            "TANQUE",
        )
    ):
        return "hidráulica ampliada"
    return "demais itens"


def weighted_summary(frame: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    grouped = frame.groupby(group_cols, dropna=False)
    result = grouped.agg(
        unidades_consumo=("peso", "sum"),
        unidades_com_compra=("peso_com_compra", "sum"),
        gasto_anual_rs_2018=("gasto_anual_ponderado", "sum"),
        gasto_hidraulico_estrito_rs_2018=("hidraulica_estrita_ponderada", "sum"),
        gasto_hidraulico_ampliado_rs_2018=("hidraulica_ampliada_ponderada", "sum"),
    ).reset_index()
    result["incidencia_periodo_referencia_pct"] = result["unidades_com_compra"] / result["unidades_consumo"]
    if "missao" in result.columns:
        result["incidencia_anual_aprox_pct"] = np.where(
            result["missao"].eq("pequenos reparos"),
            1 - (1 - result["incidencia_periodo_referencia_pct"]).pow(4),
            result["incidencia_periodo_referencia_pct"],
        )
    else:
        result["incidencia_anual_aprox_pct"] = np.nan
    result["ticket_anual_condicional_rs_2018"] = result["gasto_anual_rs_2018"] / result["unidades_com_compra"]
    result["gasto_anual_por_uc_rs_2018"] = result["gasto_anual_rs_2018"] / result["unidades_consumo"]
    result["hidraulica_estrita_pct"] = result["gasto_hidraulico_estrito_rs_2018"] / result["gasto_anual_rs_2018"]
    result["hidraulica_ampliada_pct"] = (
        result["gasto_hidraulico_estrito_rs_2018"] + result["gasto_hidraulico_ampliado_rs_2018"]
    ) / result["gasto_anual_rs_2018"]
    return result


def analyze_pof() -> dict[str, pd.DataFrame]:
    conditions = read_fwf(
        RAW / "dados" / "CONDICOES_VIDA.txt",
        [(0, 2), (2, 6), (6, 7), (7, 16), (16, 18), (18, 19), (89, 103), (103, 113)],
        ["uf", "estrato", "situacao", "cod_upa", "num_dom", "num_uc", "peso", "renda_total"],
    )
    conditions["uf"] = numeric(conditions["uf"]).astype("Int64")
    conditions = conditions[conditions["uf"].isin(UF_NAMES)].copy()
    conditions["peso"] = numeric(conditions["peso"])
    conditions["renda_total"] = numeric(conditions["renda_total"])
    conditions["key"] = conditions["cod_upa"].str.strip() + "-" + conditions["num_dom"].str.strip() + "-" + conditions["num_uc"].str.strip()
    conditions["area"] = conditions["estrato"].str.strip().map(area_from_stratum)
    conditions["faixa_renda"] = conditions["renda_total"].map(income_band)
    conditions["uf_sigla"] = conditions["uf"].map(UF_NAMES)

    expenses = read_fwf(
        RAW / "dados" / "DESPESA_COLETIVA.txt",
        [(0, 2), (2, 6), (6, 7), (7, 16), (16, 18), (18, 19), (19, 21), (21, 23), (23, 30), (30, 32), (36, 46), (74, 84), (96, 98), (112, 126), (126, 136), (136, 141)],
        ["uf", "estrato", "situacao", "cod_upa", "num_dom", "num_uc", "quadro", "seq", "produto", "forma_aquisicao", "valor", "valor_deflacionado", "fator_anualizacao", "peso", "renda_total", "local"],
    )
    expenses["uf"] = numeric(expenses["uf"]).astype("Int64")
    expenses["quadro"] = expenses["quadro"].str.strip()
    expenses = expenses[(expenses["uf"].isin(UF_NAMES)) & (expenses["quadro"].isin(["8", "11"]))].copy()
    for column in ("valor", "valor_deflacionado", "fator_anualizacao", "peso", "renda_total"):
        expenses[column] = numeric(expenses[column])
    expenses = expenses[(expenses["valor_deflacionado"] < 9_999_999) & expenses["valor_deflacionado"].notna()].copy()
    expenses["key"] = expenses["cod_upa"].str.strip() + "-" + expenses["num_dom"].str.strip() + "-" + expenses["num_uc"].str.strip()
    expenses["produto"] = expenses["produto"].str.strip().str.zfill(7)
    expenses["local"] = expenses["local"].str.strip().str.zfill(5)
    expenses["fator_anualizacao"] = expenses["fator_anualizacao"].fillna(1)
    expenses["gasto_anual"] = expenses["valor_deflacionado"] * expenses["fator_anualizacao"]
    expenses["missao"] = expenses["quadro"].map({"8": "pequenos reparos", "11": "construção e reforma"})

    product_map = pd.read_csv(OUT / "pof_produtos.csv", dtype=str)
    product_map["codigo_produto"] = product_map["codigo_produto"].str.zfill(7)
    location_map = pd.read_csv(OUT / "pof_locais.csv", dtype=str)
    location_map["codigo_local"] = location_map["codigo_local"].str.zfill(5)
    expenses = expenses.merge(product_map[["codigo_produto", "descricao_produto"]], left_on="produto", right_on="codigo_produto", how="left")
    expenses = expenses.merge(location_map, left_on="local", right_on="codigo_local", how="left")
    expenses["grupo_canal"] = expenses["descricao_local"].fillna("não identificado").map(channel_group)
    expenses["escopo_hidraulico"] = [
        hydraulic_scope(code, description)
        for code, description in zip(expenses["produto"], expenses["descricao_produto"].fillna(""))
    ]

    household_spend = expenses.groupby(["key", "missao"]).agg(
        gasto_anual=("gasto_anual", "sum"),
        gasto_hidraulico_estrito=("gasto_anual", lambda s: s[expenses.loc[s.index, "escopo_hidraulico"] == "hidráulica estrita"].sum()),
        gasto_hidraulico_ampliado=("gasto_anual", lambda s: s[expenses.loc[s.index, "escopo_hidraulico"] == "hidráulica ampliada"].sum()),
    ).reset_index()
    missions = pd.DataFrame({"missao": ["pequenos reparos", "construção e reforma"]})
    base = conditions.merge(missions, how="cross").merge(household_spend, on=["key", "missao"], how="left")
    for column in ("gasto_anual", "gasto_hidraulico_estrito", "gasto_hidraulico_ampliado"):
        base[column] = base[column].fillna(0)
    base["peso_com_compra"] = np.where(base["gasto_anual"] > 0, base["peso"], 0)
    base["gasto_anual_ponderado"] = base["gasto_anual"] * base["peso"]
    base["hidraulica_estrita_ponderada"] = base["gasto_hidraulico_estrito"] * base["peso"]
    base["hidraulica_ampliada_ponderada"] = base["gasto_hidraulico_ampliado"] * base["peso"]

    by_mission = weighted_summary(base, ["missao"])
    by_uf = weighted_summary(base, ["missao", "uf_sigla"])
    by_area = weighted_summary(base, ["missao", "area"])
    by_income = weighted_summary(base, ["missao", "faixa_renda"])

    channel = expenses.assign(
        gasto_anual_ponderado=expenses["gasto_anual"] * expenses["peso"],
        hidraulico_estrito=np.where(expenses["escopo_hidraulico"] == "hidráulica estrita", expenses["gasto_anual"] * expenses["peso"], 0),
        hidraulico_ampliado=np.where(expenses["escopo_hidraulico"].isin(["hidráulica estrita", "hidráulica ampliada"]), expenses["gasto_anual"] * expenses["peso"], 0),
    ).groupby(["missao", "grupo_canal"], dropna=False).agg(
        gasto_anual_rs_2018=("gasto_anual_ponderado", "sum"),
        gasto_hidraulico_estrito_rs_2018=("hidraulico_estrito", "sum"),
        gasto_hidraulico_ampliado_rs_2018=("hidraulico_ampliado", "sum"),
        registros=("produto", "size"),
    ).reset_index()
    channel["participacao_gasto_pct"] = channel["gasto_anual_rs_2018"] / channel.groupby("missao")["gasto_anual_rs_2018"].transform("sum")

    hydraulic_products = expenses[expenses["escopo_hidraulico"] != "demais itens"].assign(
        gasto_anual_ponderado=expenses.loc[expenses["escopo_hidraulico"] != "demais itens", "gasto_anual"]
        * expenses.loc[expenses["escopo_hidraulico"] != "demais itens", "peso"]
    ).groupby(["missao", "produto", "descricao_produto", "escopo_hidraulico"], dropna=False).agg(
        gasto_anual_rs_2018=("gasto_anual_ponderado", "sum"),
        registros=("produto", "size"),
    ).reset_index().sort_values("gasto_anual_rs_2018", ascending=False)

    outputs = {
        "pof_resumo_missao": by_mission,
        "pof_resumo_uf": by_uf,
        "pof_resumo_area": by_area,
        "pof_resumo_renda": by_income,
        "pof_canais": channel.sort_values("gasto_anual_rs_2018", ascending=False),
        "pof_produtos_hidraulicos": hydraulic_products,
    }
    for name, frame in outputs.items():
        frame.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
    return outputs


def sidra(url: str) -> pd.DataFrame:
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    payload = response.json()
    if not payload or len(payload) == 1:
        return pd.DataFrame()
    return pd.DataFrame(payload[1:])


def download_municipal() -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for uf, code in UF_CODES.items():
        water = sidra(
            f"https://apisidra.ibge.gov.br/values/t/6804/n6/in%20n3%20{code}/v/381/p/2022/c301/72053/c1817/allxt?formato=json"
        )
        water = water.pivot(index=["D1C", "D1N"], columns="D5C", values="V").reset_index()
        water = water.rename(columns={"72126": "agua_dentro_n", "72127": "agua_so_terreno_n", "72128": "sem_agua_canalizada_n"})

        bath = sidra(
            f"https://apisidra.ibge.gov.br/values/t/6806/n6/in%20n3%20{code}/v/381/p/2022/c458/72117,12046/c11558/46292?formato=json"
        )
        bath = bath.pivot(index=["D1C", "D1N"], columns="D4C", values="V").reset_index()
        bath = bath.rename(columns={"72117": "domicilios_n", "12046": "sem_banheiro_n"})

        income = sidra(f"https://apisidra.ibge.gov.br/values/t/10295/n6/in%20n3%20{code}/v/13534/p/2022?formato=json")
        income = income[["D1C", "D1N", "V"]].rename(columns={"V": "renda_mediana_pc_2022_rs"})

        merged = bath.merge(water, on=["D1C", "D1N"], how="outer").merge(income, on=["D1C", "D1N"], how="left")
        merged["uf"] = uf
        frames.append(merged)

    data = pd.concat(frames, ignore_index=True)
    data = data.rename(columns={"D1C": "cod_ibge", "D1N": "municipio"})
    for column in ("domicilios_n", "sem_banheiro_n", "agua_dentro_n", "agua_so_terreno_n", "sem_agua_canalizada_n", "renda_mediana_pc_2022_rs"):
        data[column] = pd.to_numeric(data[column].replace("-", np.nan), errors="coerce").fillna(0)
    sewage = pd.read_csv(ROOT / "05_analises_e_teses" / "teses" / "saneamento_sul_sudeste" / "dados" / "censo22_municipios.csv", dtype={"cod_ibge": str})
    sewage = sewage.rename(columns={
        "esg|Rede geral ou pluvial": "esgoto_rede_n",
        "esg|Fossa séptica ou fossa filtro ligada à rede": "esgoto_fossa_ligada_n",
        "esg|Total": "esgoto_total_n",
    })
    data = data.merge(sewage[["cod_ibge", "esgoto_rede_n", "esgoto_fossa_ligada_n", "esgoto_total_n"]], on="cod_ibge", how="left")
    data["sem_agua_interna_n"] = data["agua_so_terreno_n"] + data["sem_agua_canalizada_n"]
    data["agua_interna_gap_pct"] = data["sem_agua_interna_n"] / data["domicilios_n"]
    data["sem_banheiro_pct"] = data["sem_banheiro_n"] / data["domicilios_n"]
    data["esgoto_precario_n"] = data["esgoto_total_n"] - data["esgoto_rede_n"] - data["esgoto_fossa_ligada_n"]
    data["esgoto_precario_pct"] = data["esgoto_precario_n"] / data["esgoto_total_n"]
    data["exposicoes_hidraulicas_n"] = data["sem_agua_interna_n"] + data["sem_banheiro_n"] + data["esgoto_precario_n"]
    data["necessidade_percentil"] = data[["agua_interna_gap_pct", "sem_banheiro_pct", "esgoto_precario_pct"]].rank(pct=True).mean(axis=1)
    data["funding_percentil"] = data["renda_mediana_pc_2022_rs"].rank(pct=True)
    data["prioridade_teste"] = 0.7 * data["funding_percentil"] + 0.3 * data["necessidade_percentil"]
    data.to_csv(OUT / "censo22_necessidade_funding_municipios_sse.csv", index=False, encoding="utf-8-sig")
    return data


def create_maps(data: pd.DataFrame) -> None:
    MAPS.mkdir(parents=True, exist_ok=True)
    geo = gpd.read_file(ROOT / "06_dados" / "geo" / "br_municipios.geojson")
    geo["codarea"] = geo["codarea"].astype(str)
    merged = geo.merge(data, left_on="codarea", right_on="cod_ibge", how="inner")
    plt.rcParams.update({"font.family": "Arial", "font.size": 9})

    def choropleth(column: str, title: str, legend: str, filename: str, cmap: str) -> None:
        fig, ax = plt.subplots(figsize=(11, 10))
        merged.plot(column=column, ax=ax, cmap=cmap, linewidth=0.08, edgecolor="#FFFFFF", legend=True, legend_kwds={"label": legend, "shrink": 0.65})
        ax.set_title(title, loc="left", fontsize=15, fontweight="bold")
        ax.text(0, -0.035, "Fonte: IBGE, Censo 2022, tabelas SIDRA 6804, 6806 e 10295", transform=ax.transAxes, fontsize=8, color="#555555")
        ax.axis("off")
        fig.tight_layout()
        fig.savefig(MAPS / filename, dpi=220, bbox_inches="tight", facecolor="white")
        plt.close(fig)

    choropleth("agua_interna_gap_pct", "Domicílios sem água canalizada dentro da moradia", "% dos domicílios", "mapa_municipal_agua_interna.png", "OrRd")
    choropleth("renda_mediana_pc_2022_rs", "Renda domiciliar per capita mediana por município", "R$ por pessoa ao mês em 2022", "mapa_municipal_renda_mediana.png", "YlGnBu")
    choropleth("prioridade_teste", "Prioridade para testar defesa de share", "70% funding e 30% necessidade, percentil", "mapa_municipal_prioridade_teste.png", "PuBuGn")

    capitals = {"Belo Horizonte - MG", "Vitória - ES", "Rio de Janeiro - RJ", "São Paulo - SP", "Curitiba - PR", "Florianópolis - SC", "Porto Alegre - RS"}
    top = data.nlargest(25, "exposicoes_hidraulicas_n").copy()
    fig, ax = plt.subplots(figsize=(11, 8))
    ax.scatter(
        data["renda_mediana_pc_2022_rs"],
        data["necessidade_percentil"],
        s=np.clip(data["domicilios_n"] / 12_000, 5, 220),
        alpha=0.22,
        color="#6B7280",
        edgecolors="none",
    )
    highlight = data[data["municipio"].isin(capitals) | data.index.isin(top.index)]
    ax.scatter(
        highlight["renda_mediana_pc_2022_rs"],
        highlight["necessidade_percentil"],
        s=np.clip(highlight["domicilios_n"] / 12_000, 18, 260),
        alpha=0.75,
        color="#0B5FA5",
        edgecolors="white",
        linewidths=0.5,
    )
    for _, row in highlight.nlargest(18, "domicilios_n").iterrows():
        ax.annotate(row["municipio"].replace(" - ", " "), (row["renda_mediana_pc_2022_rs"], row["necessidade_percentil"]), xytext=(3, 3), textcoords="offset points", fontsize=7)
    ax.set_title("Funding e necessidade não estão no mesmo lugar", loc="left", fontsize=15, fontweight="bold")
    ax.set_xlabel("Renda domiciliar per capita mediana em 2022 [R$ por mês]")
    ax.set_ylabel("Percentil médio de necessidade hidráulica observada")
    ax.grid(axis="both", color="#E5E7EB", linewidth=0.6)
    ax.text(0, -0.13, "Bolha = domicílios ocupados. Necessidade combina água interna, banheiro e esgoto; não mede reformas realizadas. Fonte: IBGE, Censo 2022", transform=ax.transAxes, fontsize=8, color="#555555")
    fig.tight_layout()
    fig.savefig(MAPS / "scatter_municipal_necessidade_funding.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def write_summary(pof: dict[str, pd.DataFrame], municipal: pd.DataFrame) -> None:
    mission = pof["pof_resumo_missao"].set_index("missao")
    mission_lines: list[str] = []
    for label, row in mission.iterrows():
        strict = row["gasto_hidraulico_estrito_rs_2018"] / row["gasto_anual_rs_2018"]
        broad = (row["gasto_hidraulico_estrito_rs_2018"] + row["gasto_hidraulico_ampliado_rs_2018"]) / row["gasto_anual_rs_2018"]
        mission_lines.append(
            f"- **{label.title()}:** incidência no período de referência de {row['incidencia_periodo_referencia_pct']:.1%}, "
            f"incidência anual aproximada de {row['incidencia_anual_aprox_pct']:.1%}, ticket anual condicional de "
            f"R$ {row['ticket_anual_condicional_rs_2018']:,.0f}; hidráulica estrita {strict:.1%} e ampliada {broad:.1%} do gasto"
        )
    top_need = municipal.nlargest(15, "exposicoes_hidraulicas_n")[["municipio", "uf", "domicilios_n", "exposicoes_hidraulicas_n", "renda_mediana_pc_2022_rs"]]
    lines = [
        "# Evidência quantitativa F45 — demanda, canal e geografia",
        "",
        "## Leitura central",
        "",
        "A POF mede gasto observado; o Censo mede estoque físico; a FJP mede inadequação; a PMC mede venda do varejo. Essas bases não são somadas sem ponte.",
        "A POF separa pequenos reparos, com referência trimestral e fator de anualização 4, de construção e reforma, com referência anual e fator 1.",
        *mission_lines,
        "Essas parcelas são da cesta completa de construção e reforma, não do custo de uma obra padrão e não da receita endereçável da Tigre.",
        "",
        "## Limites obrigatórios",
        "",
        "- A POF separa pequenos reparos de construção e reforma, mas não identifica adequação, ampliação, autoconstrução ou reforma eletiva dentro do segundo grupo.",
        "- O local `loja de material de construção` não separa home center de loja de bairro.",
        "- A POF informa capital, resto da região metropolitana, interior urbano e rural, mas não município.",
        "- O Censo informa município e condição física, mas não diz se houve reforma nem quanto foi gasto.",
        "- `Exposições hidráulicas` soma carências que podem coexistir no mesmo domicílio; não é contagem de reformas nem de famílias únicas.",
        "",
        "## Municípios com maior volume de exposições hidráulicas",
        "",
        top_need.to_markdown(index=False, floatfmt=",.0f"),
        "",
        "## Arquivos produzidos",
        "",
        "- `pof_resumo_missao.csv`: pequenos reparos versus construção e reforma",
        "- `pof_resumo_uf.csv`: incidência, gasto e parcela hidráulica por UF",
        "- `pof_resumo_area.csv`: capital, região metropolitana, interior urbano e rural",
        "- `pof_resumo_renda.csv`: faixas de renda familiar",
        "- `pof_canais.csv`: local de aquisição observado",
        "- `pof_produtos_hidraulicos.csv`: produtos da cesta hidráulica",
        "- `censo22_necessidade_funding_municipios_sse.csv`: base municipal para mapas e priorização",
    ]
    (OUT / "EVIDENCIA_F45.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pof = analyze_pof()
    municipal = download_municipal()
    create_maps(municipal)
    write_summary(pof, municipal)
    print(json.dumps({
        "pof_ufs": len(pof["pof_resumo_uf"]),
        "municipios": len(municipal),
        "mapas": len(list(MAPS.glob("*.png"))),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
