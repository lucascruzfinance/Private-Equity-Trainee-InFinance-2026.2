from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D


ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "03_setor" / "construcao_civil" / "FJP_deficit_2024_oficial.pdf"
PDF_TEXT = ROOT / "_arquivo" / "fjp_deficit_2024.txt"
FUNDING = ROOT / "05_analises_e_teses" / "teses" / "premissas_e_calculos_t3_brasil" / "ranking_estados_t3.csv"
INADEQUACAO = ROOT / "06_dados" / "base_trainee" / "t3_inadequacao_fjp_2023_uf.csv"
GEO = ROOT / "06_dados" / "geo" / "br_uf.geojson"
DATA_OUT = ROOT / "06_dados" / "web" / "fjp_2024_deficit_componentes_uf.csv"
MAPS = ROOT / "teses_finais" / "Brasil" / "dados" / "autoconstrucao" / "mapas_f46"


UF_META = {
    "RO": ("Rondônia", "Norte", 11), "AC": ("Acre", "Norte", 12), "AM": ("Amazonas", "Norte", 13),
    "RR": ("Roraima", "Norte", 14), "PA": ("Pará", "Norte", 15), "AP": ("Amapá", "Norte", 16),
    "TO": ("Tocantins", "Norte", 17), "MA": ("Maranhão", "Nordeste", 21), "PI": ("Piauí", "Nordeste", 22),
    "CE": ("Ceará", "Nordeste", 23), "RN": ("Rio Grande do Norte", "Nordeste", 24),
    "PB": ("Paraíba", "Nordeste", 25), "PE": ("Pernambuco", "Nordeste", 26),
    "AL": ("Alagoas", "Nordeste", 27), "SE": ("Sergipe", "Nordeste", 28), "BA": ("Bahia", "Nordeste", 29),
    "MG": ("Minas Gerais", "Sudeste", 31), "ES": ("Espírito Santo", "Sudeste", 32),
    "RJ": ("Rio de Janeiro", "Sudeste", 33), "SP": ("São Paulo", "Sudeste", 35),
    "PR": ("Paraná", "Sul", 41), "SC": ("Santa Catarina", "Sul", 42), "RS": ("Rio Grande do Sul", "Sul", 43),
    "MS": ("Mato Grosso do Sul", "Centro-Oeste", 50), "MT": ("Mato Grosso", "Centro-Oeste", 51),
    "GO": ("Goiás", "Centro-Oeste", 52), "DF": ("Distrito Federal", "Centro-Oeste", 53),
}
SSE = {"MG", "ES", "RJ", "SP", "PR", "SC", "RS"}
STATE_BY_NAME = {name: uf for uf, (name, _, _) in UF_META.items()}
STATE_NAMES = sorted(STATE_BY_NAME, key=len, reverse=True)


def segment(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    finish = text.index(end, begin)
    return text[begin:finish]


def segment_last(text: str, start: str, end: str) -> str:
    begin = text.rindex(start)
    finish = text.index(end, begin)
    return text[begin:finish]


def numeric_tokens(line: str) -> list[str]:
    return re.findall(r"\d[\d.]*(?:,\d+)?%?", line)


def to_number(token: str) -> float:
    if token.endswith("%"):
        return float(token[:-1].replace(".", "").replace(",", "."))
    return float(token.replace(".", "").replace(",", "."))


def parse_state_rows(block: str, expected_tokens: int) -> dict[str, list[float]]:
    rows: dict[str, list[float]] = {}
    for raw in block.splitlines():
        line = raw.strip()
        for name in STATE_NAMES:
            if line.startswith(name + " "):
                tokens = numeric_tokens(line[len(name):])
                if len(tokens) >= expected_tokens:
                    rows[STATE_BY_NAME[name]] = [to_number(token) for token in tokens[:expected_tokens]]
                break
    if set(rows) != set(UF_META):
        missing = sorted(set(UF_META) - set(rows))
        raise ValueError(f"Tabela incompleta: faltam {missing}; extraídas {len(rows)} UFs")
    return rows


def build_dataset() -> pd.DataFrame:
    if not PDF_TEXT.exists() or PDF_TEXT.stat().st_mtime < PDF.stat().st_mtime:
        executable = shutil.which("pdftotext")
        if not executable:
            raise RuntimeError("pdftotext não encontrado para extrair o PDF oficial da FJP")
        subprocess.run([executable, "-layout", str(PDF), str(PDF_TEXT)], check=True)
    text = PDF_TEXT.read_text(encoding="utf-8", errors="replace")
    deficit = parse_state_rows(
        segment(text, "Tabela 1: Déficit habitacional por componente", "Mapa 1: Déficit habitacional total"), 5
    )
    precaria_sub = parse_state_rows(
        segment(text, "Tabela 13: Habitação precária por subcomponente", "5 COABITAÇÃO"), 4
    )
    coab_sub = parse_state_rows(
        segment(text, "Tabela 15: Coabitação por subcomponente", "6 ÔNUS EXCESSIVO"), 4
    )
    onus_edilicia = parse_state_rows(
        segment(text, "Tabela 18: Domicílios duráveis urbanos ocupados com inadequação edilícia", "Mapa 9:"), 5
    )
    households = parse_state_rows(
        segment_last(text, "APÊNDICE A: TOTAL DE DOMICÍLIOS PARTICULARES OCUPADOS", "APÊNDICE B:"), 3
    )

    rows: list[dict[str, float | str | bool]] = []
    for uf, (name, region, _) in UF_META.items():
        precarious, cohab, rent, deficit_total, deficit_relative = deficit[uf]
        improvised, rustic, _, _ = precaria_sub[uf]
        rooms, coresident, _, _ = coab_sub[uf]
        rent_edilicia_n, _, rent_edilicia_pct, _, _ = onus_edilicia[uf]
        permanent, cadunico_improvised, occupied = households[uf]
        rows.append({
            "uf": uf,
            "uf_nome": name,
            "regiao": region,
            "sul_sudeste": uf in SSE,
            "domicilios_ocupados_2024_n": occupied,
            "deficit_total_2024_n": deficit_total,
            "deficit_total_2024_pct": deficit_relative,
            "habitacao_precaria_2024_n": precarious,
            "habitacao_precaria_2024_pct_domicilios": 100 * precarious / occupied,
            "improvisados_2024_n": improvised,
            "rusticos_2024_n": rustic,
            "coabitacao_2024_n": cohab,
            "coabitacao_2024_pct_domicilios": 100 * cohab / occupied,
            "comodos_2024_n": rooms,
            "unidade_convivente_deficit_2024_n": coresident,
            "onus_aluguel_2024_n": rent,
            "onus_aluguel_2024_pct_domicilios": 100 * rent / occupied,
            "onus_com_inadequacao_edilicia_2024_n": rent_edilicia_n,
            "onus_com_inadequacao_edilicia_2024_pct_onus": rent_edilicia_pct,
            "fonte_deficit": "FJP, Déficit Habitacional no Brasil 2024, Tabelas 1, 13, 15 e 18 e Apêndice A",
        })

    data = pd.DataFrame(rows)
    funding = pd.read_csv(FUNDING, usecols=[
        "uf", "rendimento_domiciliar_per_capita_2025_rs", "taxa_desocupacao_4t25_pct",
        "indice_capacidade_reforma_70_30",
    ])
    inadequacy = pd.read_csv(INADEQUACAO, usecols=[
        "uf", "inadequacao_edilicia_n", "inadequacao_edilicia_pct",
        "agua_inadequada_n", "agua_inadequada_pct", "esgoto_inadequado_n", "esgoto_inadequado_pct",
    ])
    data = data.merge(funding, on="uf", how="left", validate="one_to_one")
    data = data.merge(inadequacy, on="uf", how="left", validate="one_to_one")
    data["fonte_funding"] = "IBGE PNAD Contínua 2025: 70% percentil da renda e 30% percentil inverso da desocupação [est]"
    data["fonte_inadequacao"] = "FJP, Inadequação de Domicílios no Brasil 2023, Tabelas 15 a 18"

    median_funding = data["indice_capacidade_reforma_70_30"].median()
    median_need = data["inadequacao_edilicia_pct"].median()
    data["quadrante_funding_necessidade"] = np.select(
        [
            (data["indice_capacidade_reforma_70_30"] >= median_funding) & (data["inadequacao_edilicia_pct"] >= median_need),
            (data["indice_capacidade_reforma_70_30"] >= median_funding) & (data["inadequacao_edilicia_pct"] < median_need),
            (data["indice_capacidade_reforma_70_30"] < median_funding) & (data["inadequacao_edilicia_pct"] >= median_need),
        ],
        ["Funding alto e necessidade alta", "Funding alto e necessidade baixa", "Funding baixo e necessidade alta"],
        default="Funding baixo e necessidade baixa",
    )
    data.to_csv(DATA_OUT, index=False, encoding="utf-8-sig")
    return data


def add_uf_labels(ax, geo: gpd.GeoDataFrame, color: str = "#263238") -> None:
    for _, row in geo.iterrows():
        point = row.geometry.representative_point()
        ax.text(point.x, point.y, row["uf"], ha="center", va="center", fontsize=7.0, fontweight="bold", color=color)


def base_geo(data: pd.DataFrame) -> gpd.GeoDataFrame:
    geo = gpd.read_file(GEO)
    code_to_uf = {str(code): uf for uf, (_, _, code) in UF_META.items()}
    geo["uf"] = geo["codarea"].astype(str).str.replace(r"\.0$", "", regex=True).map(code_to_uf)
    merged = geo.merge(data, on="uf", how="left", validate="one_to_one")
    if merged["uf_nome"].isna().any():
        raise ValueError("Geometria sem correspondência de UF")
    return merged


def save_bivariate_map(geo: gpd.GeoDataFrame) -> None:
    order = {
        "Funding baixo e necessidade baixa": 0,
        "Funding alto e necessidade baixa": 1,
        "Funding baixo e necessidade alta": 2,
        "Funding alto e necessidade alta": 3,
    }
    colors_by_category = ["#D9E2E8", "#63A7C5", "#F4A261", "#1F5D50"]
    geo = geo.copy()
    geo["quadrante_id"] = geo["quadrante_funding_necessidade"].map(order)
    fig, (ax, panel) = plt.subplots(1, 2, figsize=(15, 8), gridspec_kw={"width_ratios": [1.25, 0.75]})
    geo.plot(column="quadrante_id", categorical=True, cmap=ListedColormap(colors_by_category), ax=ax,
             edgecolor="#FFFFFF", linewidth=0.65)
    geo[geo["sul_sudeste"]].boundary.plot(ax=ax, color="#F28C28", linewidth=2.0)
    add_uf_labels(ax, geo)
    ax.set_title("Funding e Necessidade Edilícia por UF", loc="left", fontsize=16, fontweight="bold", color="#0B3A53")
    ax.text(0, 0.985, "As regiões Sul e Sudeste combinam maior capacidade privada com necessidades físicas muito diferentes",
            transform=ax.transAxes, fontsize=10, color="#37474F", va="top")
    ax.axis("off")
    legend = [
        Line2D([0], [0], marker="s", color="none", markerfacecolor=colors_by_category[3], markersize=11,
               label="Funding alto e necessidade alta"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=colors_by_category[1], markersize=11,
               label="Funding alto e necessidade baixa"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=colors_by_category[2], markersize=11,
               label="Funding baixo e necessidade alta"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=colors_by_category[0], markersize=11,
               label="Funding baixo e necessidade baixa"),
        Line2D([0], [0], color="#F28C28", linewidth=2.5, label="Sul e Sudeste"),
    ]
    ax.legend(handles=legend, loc="lower left", frameon=False, fontsize=8.5)

    sse = geo[geo["sul_sudeste"]].sort_values("indice_capacidade_reforma_70_30", ascending=False)
    panel.axis("off")
    panel.set_title("Leitura dos sete estados", loc="left", fontsize=13, fontweight="bold", color="#0B3A53")
    headers = ["UF", "Funding", "Edilícia", "Ônus", "Coabitação", "Precária"]
    cell_text = []
    for _, row in sse.iterrows():
        cell_text.append([
            row["uf"], f"{row['indice_capacidade_reforma_70_30']:.1f}", f"{row['inadequacao_edilicia_pct']:.1f}%",
            f"{row['onus_aluguel_2024_pct_domicilios']:.1f}%", f"{row['coabitacao_2024_pct_domicilios']:.1f}%",
            f"{row['habitacao_precaria_2024_pct_domicilios']:.1f}%",
        ])
    table = panel.table(cellText=cell_text, colLabels=headers, cellLoc="center", colLoc="center", loc="upper left",
                        bbox=[0, 0.36, 1, 0.56])
    table.auto_set_font_size(False)
    table.set_fontsize(8.2)
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor("#CFD8DC")
        if r == 0:
            cell.set_facecolor("#0B3A53")
            cell.get_text().set_color("white")
            cell.get_text().set_fontweight("bold")
        elif r % 2 == 0:
            cell.set_facecolor("#F4F7F8")
    panel.text(0, 0.30, "Funding é proxy relativa [est], não crédito contratado", fontsize=9.3, fontweight="bold", color="#C45C18")
    panel.text(0, 0.24, "Necessidade edilícia é estoque físico, não obras realizadas", fontsize=9.3, fontweight="bold", color="#C45C18")
    panel.text(0, 0.14, "Fonte: FJP 2023 e IBGE PNAD Contínua 2025\n"
                      "Funding = 70% renda e 30% segurança do emprego", fontsize=8.2, color="#5F6B73")
    fig.tight_layout()
    fig.savefig(MAPS / "mapa_funding_necessidade_ufs_f46.png", dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def choropleth_panel(geo: gpd.GeoDataFrame) -> None:
    items = [
        ("onus_aluguel_2024_pct_domicilios", "Ônus com Aluguel", "% dos domicílios ocupados", "YlOrRd"),
        ("coabitacao_2024_pct_domicilios", "Coabitação", "% dos domicílios ocupados", "PuBu"),
        ("habitacao_precaria_2024_pct_domicilios", "Habitação Precária", "% dos domicílios ocupados", "OrRd"),
        ("inadequacao_edilicia_pct", "Inadequação Edilícia", "% dos domicílios duráveis urbanos", "YlGnBu"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(15, 13))
    for ax, (column, title, legend, cmap) in zip(axes.flat, items):
        geo.plot(column=column, ax=ax, cmap=cmap, edgecolor="#FFFFFF", linewidth=0.55, legend=True,
                 legend_kwds={"label": legend, "shrink": 0.58})
        geo[geo["sul_sudeste"]].boundary.plot(ax=ax, color="#F28C28", linewidth=1.6)
        add_uf_labels(ax, geo)
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color="#0B3A53")
        ax.axis("off")
    fig.suptitle("Déficit Habitacional e Necessidade de Reforma", x=0.08, ha="left", fontsize=18,
                 fontweight="bold", color="#0B3A53")
    fig.text(0.08, 0.945, "Os três componentes do déficit apontam decisões diferentes e só a inadequação edilícia mede problema físico",
             fontsize=10.5, color="#37474F")
    fig.text(0.08, 0.018, "Fonte: FJP, Déficit Habitacional 2024 e Inadequação de Domicílios 2023 | Contorno laranja = Sul e Sudeste",
             fontsize=8.5, color="#5F6B73")
    fig.tight_layout(rect=[0, 0.035, 1, 0.93])
    fig.savefig(MAPS / "mapas_componentes_habitacionais_ufs_f46.png", dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def scatter_panel(data: pd.DataFrame) -> None:
    items = [
        ("onus_aluguel_2024_pct_domicilios", "onus_aluguel_2024_n", "Ônus com aluguel", "Aluguel alto reduz caixa disponível para reforma"),
        ("coabitacao_2024_pct_domicilios", "coabitacao_2024_n", "Coabitação", "Coabitação pode gerar ampliação, separação ou nova moradia"),
        ("habitacao_precaria_2024_pct_domicilios", "habitacao_precaria_2024_n", "Habitação precária", "Necessidade extrema costuma coincidir com funding privado baixo"),
        ("inadequacao_edilicia_pct", "inadequacao_edilicia_n", "Inadequação edilícia", "Problema físico é o elo mais direto com reforma do imóvel existente"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(15, 11))
    for ax, (y, size, title, subtitle) in zip(axes.flat, items):
        other = data[~data["sul_sudeste"]]
        sse = data[data["sul_sudeste"]]
        scale = max(data[size].max(), 1)
        ax.scatter(other["indice_capacidade_reforma_70_30"], other[y],
                   s=30 + 500 * np.sqrt(other[size] / scale), color="#9AA7AE", alpha=0.60,
                   edgecolor="white", linewidth=0.5)
        ax.scatter(sse["indice_capacidade_reforma_70_30"], sse[y],
                   s=40 + 520 * np.sqrt(sse[size] / scale), color="#F28C28", alpha=0.85,
                   edgecolor="white", linewidth=0.7)
        for _, row in data.iterrows():
            color = "#9A4B10" if row["sul_sudeste"] else "#4D5B62"
            ax.annotate(row["uf"], (row["indice_capacidade_reforma_70_30"], row[y]), xytext=(3, 2),
                        textcoords="offset points", fontsize=7.2, color=color, fontweight="bold" if row["sul_sudeste"] else "normal")
        ax.axvline(data["indice_capacidade_reforma_70_30"].median(), color="#CFD8DC", linewidth=0.8, linestyle="--")
        ax.axhline(data[y].median(), color="#CFD8DC", linewidth=0.8, linestyle="--")
        ax.set_title(title, loc="left", y=1.075, fontsize=13, fontweight="bold", color="#0B3A53")
        ax.text(0, 1.015, subtitle, transform=ax.transAxes, fontsize=8.5, color="#5F6B73")
        ax.set_xlabel("Capacidade privada de autorreforma [índice 0 a 100, est]")
        ax.set_ylabel("% dos domicílios")
        ax.grid(color="#E8ECEF", linewidth=0.55)
    fig.suptitle("Funding Não Converte Cada Carência do Mesmo Modo", x=0.08, ha="left", fontsize=18,
                 fontweight="bold", color="#0B3A53")
    fig.text(0.08, 0.945, "Bolha mostra o número de domicílios e laranja identifica Sul e Sudeste",
             fontsize=10, color="#37474F")
    fig.text(0.08, 0.018, "Fonte: FJP 2023 e 2024 e IBGE PNAD Contínua 2025 | Correlação visual não implica causalidade",
             fontsize=8.5, color="#5F6B73")
    fig.tight_layout(rect=[0, 0.035, 1, 0.93])
    fig.savefig(MAPS / "graficos_xy_componentes_funding_f46.png", dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def overlap_scatter(data: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11.5, 7.5))
    other = data[~data["sul_sudeste"]]
    sse = data[data["sul_sudeste"]]
    scale = data["onus_aluguel_2024_n"].max()
    ax.scatter(other["onus_aluguel_2024_pct_domicilios"], other["onus_com_inadequacao_edilicia_2024_pct_onus"],
               s=35 + 650 * np.sqrt(other["onus_aluguel_2024_n"] / scale), color="#87959D", alpha=0.58,
               edgecolor="white", linewidth=0.5)
    ax.scatter(sse["onus_aluguel_2024_pct_domicilios"], sse["onus_com_inadequacao_edilicia_2024_pct_onus"],
               s=45 + 680 * np.sqrt(sse["onus_aluguel_2024_n"] / scale), color="#F28C28", alpha=0.85,
               edgecolor="white", linewidth=0.7)
    for _, row in data.iterrows():
        ax.annotate(row["uf"], (row["onus_aluguel_2024_pct_domicilios"], row["onus_com_inadequacao_edilicia_2024_pct_onus"]),
                    xytext=(4, 2), textcoords="offset points", fontsize=8,
                    color="#9A4B10" if row["sul_sudeste"] else "#455A64",
                    fontweight="bold" if row["sul_sudeste"] else "normal")
    ax.set_title("Ônus com Aluguel Não É Demanda Física por Reforma", loc="left", y=1.07, fontsize=16,
                 fontweight="bold", color="#0B3A53")
    ax.text(0, 1.015, "A sobreposição com inadequação edilícia identifica o subconjunto com problema físico no imóvel alugado",
            transform=ax.transAxes, fontsize=9.5, color="#37474F")
    ax.set_xlabel("Domicílios com ônus de aluguel [% dos domicílios ocupados]")
    ax.set_ylabel("Domicílios com inadequação edilícia [% dos domicílios com ônus]")
    ax.grid(color="#E8ECEF", linewidth=0.6)
    ax.text(0, -0.15, "Bolha = domicílios com ônus. O indicador oficial cobre renda de até três salários mínimos. Fonte: FJP 2024",
            transform=ax.transAxes, fontsize=8.5, color="#5F6B73")
    fig.tight_layout()
    fig.savefig(MAPS / "scatter_onus_inadequacao_edilicia_f46.png", dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def sse_stacked_bar(data: pd.DataFrame) -> None:
    order = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
    sse = data.set_index("uf").loc[order].copy()
    denominator = sse["deficit_total_2024_n"]
    parts = pd.DataFrame({
        "Ônus com aluguel": 100 * sse["onus_aluguel_2024_n"] / denominator,
        "Coabitação": 100 * sse["coabitacao_2024_n"] / denominator,
        "Habitação precária": 100 * sse["habitacao_precaria_2024_n"] / denominator,
    }, index=order)
    colors = ["#0B5F73", "#F2B134", "#C95B4B"]
    fig, ax = plt.subplots(figsize=(11.5, 6.5))
    left = np.zeros(len(parts))
    for column, color in zip(parts.columns, colors):
        values = parts[column].to_numpy()
        ax.barh(parts.index, values, left=left, color=color, label=column)
        for index, (start, value) in enumerate(zip(left, values)):
            if value >= 7:
                ax.text(start + value / 2, index, f"{value:.0f}%", ha="center", va="center", color="white",
                        fontsize=8.5, fontweight="bold")
        left += values
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Composição do déficit habitacional [%]")
    ax.set_title("O Déficit do Sul e Sudeste É Majoritariamente Aluguel", loc="left", y=1.07, fontsize=16,
                 fontweight="bold", color="#0B3A53")
    ax.text(0, 1.015, "A composição reduz a parcela do déficit que pode ser lida como reforma física do imóvel existente",
            transform=ax.transAxes, fontsize=9.5, color="#37474F")
    ax.legend(ncol=3, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.22))
    ax.grid(axis="x", color="#E8ECEF", linewidth=0.6)
    ax.text(0, -0.28, "Fonte: FJP, Déficit Habitacional no Brasil 2024, Tabela 1",
            transform=ax.transAxes, fontsize=8.5, color="#5F6B73")
    fig.tight_layout()
    fig.savefig(MAPS / "composicao_deficit_sul_sudeste_f46.png", dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def print_checks(data: pd.DataFrame) -> None:
    national = data[["habitacao_precaria_2024_n", "coabitacao_2024_n", "onus_aluguel_2024_n", "deficit_total_2024_n"]].sum()
    expected = {
        "deficit_total_2024_n": 5_773_983,
        "habitacao_precaria_2024_n": 1_156_834,
        "coabitacao_2024_n": 1_029_372,
        "onus_aluguel_2024_n": 3_587_777,
    }
    for metric, value in expected.items():
        assert abs(national[metric] - value) <= 3, f"{metric}: {national[metric]} versus {value}"
    sse = data[data["sul_sudeste"]]
    metrics = [
        "onus_aluguel_2024_pct_domicilios", "coabitacao_2024_pct_domicilios",
        "habitacao_precaria_2024_pct_domicilios", "inadequacao_edilicia_pct",
    ]
    print(f"[OK] {len(data)} UFs, soma estadual do déficit em {national['deficit_total_2024_n']:,.0f}; agregado FJP 5.773.983")
    print(f"[OK] Sul e Sudeste: {sse['deficit_total_2024_n'].sum():,.0f} domicílios em déficit")
    for metric in metrics:
        rho_all = data[["indice_capacidade_reforma_70_30", metric]].corr(method="spearman").iloc[0, 1]
        rho_sse = sse[["indice_capacidade_reforma_70_30", metric]].corr(method="spearman").iloc[0, 1]
        print(f"[INFO] Spearman funding x {metric}: Brasil {rho_all:.2f}; Sul e Sudeste {rho_sse:.2f}")
    print(f"[OK] {len(list(MAPS.glob('*.png')))} visuais em {MAPS}")


def main() -> None:
    MAPS.mkdir(parents=True, exist_ok=True)
    data = build_dataset()
    geo = base_geo(data)
    plt.rcParams.update({"font.family": "Arial", "font.size": 9})
    save_bivariate_map(geo)
    choropleth_panel(geo)
    scatter_panel(data)
    overlap_scatter(data)
    sse_stacked_bar(data)
    print_checks(data)


if __name__ == "__main__":
    main()
