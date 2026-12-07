# -*- coding: utf-8 -*-
"""F52 (21/10/2026) — Autoconstrução e reforma por região: Sudeste, Sul e Nordeste no mesmo nível; Norte e Centro-Oeste em proxy.

Junta, por UF e por região, o que o projeto já tinha (FJP 2024, PNAD 2025, PMC por UF, frete por player) com a POF 2017-2018 do SIDRA
(tabela 6715: despesa média mensal familiar com manutenção do lar e com reforma de imóvel, todas as 27 UF). Produz:
  - teses_finais/Brasil/dados/autoconstrucao/f52/f52_uf.csv e f52_regiao.csv (matriz)
  - f52_mercado_regiao.csv (mercado por região nos três métodos e nas duas chaves de rateio) [est]
  - f52_pmc_regiao.csv (PMC por UF disponível: 2025 contra 2021 e jan-jul 2026 contra jan-jul 2025)
  - mapas em teses_finais/Brasil/dados/autoconstrucao/mapas_f52/
  - f52_resultado.json (números citados no texto, para a conferência)
Nada aqui é dado da Tigre por região: a receita e o share regionais da Tigre não são publicados.
"""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
WEB = RAIZ / "06_dados" / "web"
OUT = RAIZ / "teses_finais" / "Brasil" / "dados" / "autoconstrucao" / "f52"
MAPS = RAIZ / "teses_finais" / "Brasil" / "dados" / "autoconstrucao" / "mapas_f52"
GEO = RAIZ / "06_dados" / "geo" / "br_uf.geojson"
OUT.mkdir(parents=True, exist_ok=True)
MAPS.mkdir(parents=True, exist_ok=True)

UF_NOME = {
    "RO": "Rondônia", "AC": "Acre", "AM": "Amazonas", "RR": "Roraima", "PA": "Pará", "AP": "Amapá", "TO": "Tocantins",
    "MA": "Maranhão", "PI": "Piauí", "CE": "Ceará", "RN": "Rio Grande do Norte", "PB": "Paraíba", "PE": "Pernambuco",
    "AL": "Alagoas", "SE": "Sergipe", "BA": "Bahia", "MG": "Minas Gerais", "ES": "Espírito Santo", "RJ": "Rio de Janeiro",
    "SP": "São Paulo", "PR": "Paraná", "SC": "Santa Catarina", "RS": "Rio Grande do Sul", "MS": "Mato Grosso do Sul",
    "MT": "Mato Grosso", "GO": "Goiás", "DF": "Distrito Federal",
}
ORDEM_REG = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]

# Mercado Brasil de tubos e conexões no balcão, 2024, nos três métodos da F45 (01_autoconstrucao.md §3) [est]
MERCADO_BR = {
    "M1 receita Tigre ÷ share": 2946.9 * 0.641 / 0.35,
    "M2 receita do setor por canal": 6865.0,
    "M3 produção × preço": 7396.0,
}


def carrega_base() -> pd.DataFrame:
    fjp = pd.read_csv(WEB / "fjp_2024_deficit_componentes_uf.csv")
    pof = pd.read_csv(OUT / "pof_sidra6715_despesa_reforma_uf.csv")
    pof = pof[pof["nivel"] == "N3"].pivot_table(index="local", columns="tipo", values="valor", aggfunc="first").reset_index()
    pof = pof.rename(columns={
        "local": "uf_nome", "1 Despesa total": "pof_despesa_total_mes", "2.1.2 Habitação": "pof_habitacao_mes",
        "2.1.2.4 Manutenção do lar": "pof_manutencao_lar_mes", "2.3.2 Imóvel (reforma)": "pof_reforma_imovel_mes",
    })
    df = fjp.merge(pof, on="uf_nome", how="left", validate="one_to_one")
    assert df["pof_manutencao_lar_mes"].notna().all(), "UF sem POF"
    df["pof_reforma_mais_manutencao_mes"] = df["pof_manutencao_lar_mes"] + df["pof_reforma_imovel_mes"]
    # Pool anual de gasto (R$ de 2018 por família × domicílios de 2024): chave de rateio, não mercado de tubo
    df["pool_pof_rs_mi"] = df["pof_reforma_mais_manutencao_mes"] * 12 * df["domicilios_ocupados_2024_n"] / 1e6
    # Poder de compra: domicílios × renda domiciliar per capita (PNAD 2025): chave da F45
    df["poder_compra_idx"] = df["domicilios_ocupados_2024_n"] * df["rendimento_domiciliar_per_capita_2025_rs"]
    df["pof_reforma_pct_despesa"] = df["pof_reforma_mais_manutencao_mes"] / df["pof_despesa_total_mes"]
    return df


def pmc_por_uf() -> pd.DataFrame:
    m = pd.read_csv(WEB / "pmc_uf" / "pmc_mensal_uf_2019_2026.csv", dtype={"mes": int, "ano": int})
    ult = int(m[m["ano"] == 2026]["mes"].max())
    linhas = []
    for uf, g in m.groupby("uf"):
        a = g.groupby("ano")["indice_volume_2022_100"].mean()
        j26 = g[(g["ano"] == 2026) & (g["mes"] <= ult)]["indice_volume_2022_100"].mean()
        j25 = g[(g["ano"] == 2025) & (g["mes"] <= ult)]["indice_volume_2022_100"].mean()
        linhas.append({"uf": uf, "pmc_2021": a.get(2021), "pmc_2025": a.get(2025), "pmc_2025_vs_2021": a.get(2025) / a.get(2021) - 1,
                       "pmc_2024_vs_2023": a.get(2024) / a.get(2023) - 1, "pmc_2025_vs_2024": a.get(2025) / a.get(2024) - 1,
                       "pmc_jan_ult_2026_vs_2025": j26 / j25 - 1, "meses_2026": ult})
    return pd.DataFrame(linhas)


def frete_por_regiao() -> pd.DataFrame:
    # Excel_Trainee_Tigre.xlsx, aba Mercado_geografia, bloco B (linhas 18 a 35): OSRM + ANTT, peso = inadequação
    d = {
        ("Tigre", "Norte"): (1382, 0.073), ("Tigre", "Nordeste"): (653, 0.037), ("Tigre", "Sudeste"): (401, 0.025),
        ("Tigre", "Sul"): (320, 0.021), ("Tigre", "Centro-Oeste"): (910, 0.050),
        ("Krona", "Norte"): (2860, 0.147), ("Krona", "Nordeste"): (687, 0.039), ("Krona", "Sudeste"): (785, 0.044),
        ("Krona", "Sul"): (320, 0.021), ("Krona", "Centro-Oeste"): (1449, 0.077),
        ("Amanco Wavin", "Norte"): (2686, 0.138), ("Amanco Wavin", "Nordeste"): (669, 0.038), ("Amanco Wavin", "Sudeste"): (353, 0.022),
        ("Amanco Wavin", "Sul"): (837, 0.046), ("Amanco Wavin", "Centro-Oeste"): (966, 0.053),
    }
    rows = [{"player": p, "regiao": r, "km_medio": v[0], "frete_pct_preco": v[1]} for (p, r), v in d.items()]
    return pd.DataFrame(rows)


def main() -> None:
    df = carrega_base()
    pmc = pmc_por_uf()
    df = df.merge(pmc, on="uf", how="left")

    # Agregação regional
    soma = ["domicilios_ocupados_2024_n", "deficit_total_2024_n", "habitacao_precaria_2024_n", "coabitacao_2024_n", "onus_aluguel_2024_n",
            "inadequacao_edilicia_n", "agua_inadequada_n", "esgoto_inadequado_n", "pool_pof_rs_mi", "poder_compra_idx"]
    reg = df.groupby("regiao")[soma].sum()
    reg["renda_pc_2025_pond"] = df.assign(w=df["rendimento_domiciliar_per_capita_2025_rs"] * df["domicilios_ocupados_2024_n"]).groupby("regiao")["w"].sum() / reg["domicilios_ocupados_2024_n"]
    reg["desocupacao_4t25_pond"] = df.assign(w=df["taxa_desocupacao_4t25_pct"] * df["domicilios_ocupados_2024_n"]).groupby("regiao")["w"].sum() / reg["domicilios_ocupados_2024_n"]
    reg["pof_reforma_manut_por_familia_ano_2018"] = reg["pool_pof_rs_mi"] * 1e6 / reg["domicilios_ocupados_2024_n"]
    reg["pct_domicilios"] = reg["domicilios_ocupados_2024_n"] / reg["domicilios_ocupados_2024_n"].sum()
    reg["chave_pof"] = reg["pool_pof_rs_mi"] / reg["pool_pof_rs_mi"].sum()
    reg["chave_poder_compra"] = reg["poder_compra_idx"] / reg["poder_compra_idx"].sum()
    reg["chave_media"] = (reg["chave_pof"] + reg["chave_poder_compra"]) / 2
    reg["inadequacao_edilicia_pct"] = reg["inadequacao_edilicia_n"] / reg["domicilios_ocupados_2024_n"]
    reg["esgoto_inadequado_pct"] = reg["esgoto_inadequado_n"] / reg["domicilios_ocupados_2024_n"]
    reg["agua_inadequada_pct"] = reg["agua_inadequada_n"] / reg["domicilios_ocupados_2024_n"]
    reg["deficit_pct"] = reg["deficit_total_2024_n"] / reg["domicilios_ocupados_2024_n"]
    reg["pct_inadequacao_br"] = reg["inadequacao_edilicia_n"] / reg["inadequacao_edilicia_n"].sum()
    reg["pct_esgoto_inadequado_br"] = reg["esgoto_inadequado_n"] / reg["esgoto_inadequado_n"].sum()
    # POF região (N2) direto do SIDRA, para conferir a agregação por domicílio
    pofn = pd.read_csv(OUT / "pof_sidra6715_despesa_reforma_uf.csv")
    pofr = pofn[pofn["nivel"] == "N2"].pivot_table(index="local", columns="tipo", values="valor", aggfunc="first")
    reg["pof_sidra_N2_reforma_manut_mes"] = pofr["2.1.2.4 Manutenção do lar"] + pofr["2.3.2 Imóvel (reforma)"]

    # PMC regional: média ponderada pelo pool POF das UF publicadas na tabela 8757 (amostra, não a região inteira)
    pub = df[df["pmc_2025_vs_2021"].notna()].copy()
    pmc_reg = []
    for r, g in pub.groupby("regiao"):
        w = g["pool_pof_rs_mi"]
        pmc_reg.append({"regiao": r, "ufs_publicadas": ",".join(g["uf"]), "cobertura_pool": w.sum() / reg.loc[r, "pool_pof_rs_mi"],
                        "pmc_2025_vs_2021": np.average(g["pmc_2025_vs_2021"], weights=w),
                        "pmc_2024_vs_2023": np.average(g["pmc_2024_vs_2023"], weights=w),
                        "pmc_2025_vs_2024": np.average(g["pmc_2025_vs_2024"], weights=w),
                        "pmc_jan_ult_2026_vs_2025": np.average(g["pmc_jan_ult_2026_vs_2025"], weights=w)})
    pmc_reg = pd.DataFrame(pmc_reg).set_index("regiao")
    br = pmc[pmc["uf"] == "BR"].iloc[0]
    reg = reg.join(pmc_reg)

    # Mercado por região: três métodos × chave recomendada (média das duas chaves) e as alternativas [est]
    merc = []
    for metodo, total in MERCADO_BR.items():
        for chave in ["chave_pof", "chave_poder_compra", "chave_media"]:
            for r in ORDEM_REG:
                merc.append({"metodo": metodo, "chave": chave, "regiao": r, "mercado_2024_rs_mi": total * reg.loc[r, chave]})
    merc = pd.DataFrame(merc)

    frete = frete_por_regiao()

    # Saídas
    df.to_csv(OUT / "f52_uf.csv", index=False, encoding="utf-8-sig")
    reg.loc[ORDEM_REG].to_csv(OUT / "f52_regiao.csv", encoding="utf-8-sig")
    merc.to_csv(OUT / "f52_mercado_regiao.csv", index=False, encoding="utf-8-sig")
    pmc.to_csv(OUT / "f52_pmc_uf.csv", index=False, encoding="utf-8-sig")
    frete.to_csv(OUT / "f52_frete_regiao.csv", index=False, encoding="utf-8-sig")

    res = {
        "mercado_br": MERCADO_BR,
        "chaves": reg.loc[ORDEM_REG, ["pct_domicilios", "chave_pof", "chave_poder_compra", "chave_media"]].round(4).to_dict(),
        "mercado_m1_chave_media": merc[(merc.metodo.str.startswith("M1")) & (merc.chave == "chave_media")].set_index("regiao")["mercado_2024_rs_mi"].round(1).to_dict(),
        "faixa_mercado_chave_media": {r: [round(merc[(merc.regiao == r) & (merc.chave == "chave_media")]["mercado_2024_rs_mi"].min(), 1),
                                          round(merc[(merc.regiao == r) & (merc.chave == "chave_media")]["mercado_2024_rs_mi"].max(), 1)] for r in ORDEM_REG},
        "pmc_regiao": pmc_reg.round(4).to_dict(),
        "pmc_br": {"2025_vs_2021": round(br["pmc_2025_vs_2021"], 4), "jan_ult_2026_vs_2025": round(br["pmc_jan_ult_2026_vs_2025"], 4), "meses_2026": int(br["meses_2026"])},
        "regiao": reg.loc[ORDEM_REG, ["renda_pc_2025_pond", "desocupacao_4t25_pond", "pof_reforma_manut_por_familia_ano_2018", "pof_sidra_N2_reforma_manut_mes",
                                       "inadequacao_edilicia_pct", "esgoto_inadequado_pct", "agua_inadequada_pct", "deficit_pct", "pct_inadequacao_br", "pct_esgoto_inadequado_br"]].round(4).to_dict(),
    }
    (OUT / "f52_resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")

    # Mapas: quatro painéis por UF (só dado observado; o rótulo diz a base)
    geo = gpd.read_file(GEO)
    code_to_uf = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE",
                  27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES", 33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}
    geo["uf"] = geo["codarea"].astype(float).astype(int).map(code_to_uf)
    g = geo.merge(df, on="uf", how="left", validate="one_to_one")
    g["pof_ano"] = g["pof_reforma_mais_manutencao_mes"] * 12
    g["pmc_pct"] = g["pmc_2025_vs_2021"] * 100
    paineis = [
        ("pof_ano", "Gasto Anual com Reforma e Manutenção [R$ por família]", "POF 2017-2018, SIDRA 6715, valores de 2018", "YlOrBr"),
        ("rendimento_domiciliar_per_capita_2025_rs", "Renda Domiciliar per Capita [R$ por mês]", "PNAD Contínua 2025", "Blues"),
        ("inadequacao_edilicia_pct", "Domicílios com Inadequação Edilícia [%]", "FJP, Inadequação 2023", "Reds"),
        ("pmc_pct", "Varejo de Materiais em Volume [% 2025 contra 2021]", "PMC, SIDRA 8757; UF sem cor = não publicada", "RdYlGn"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(13, 12))
    for ax, (col, tit, fonte, cmap) in zip(axes.flat, paineis):
        kw = {"vmin": -15, "vmax": 15} if col == "pmc_pct" else {}
        g.plot(column=col, ax=ax, cmap=cmap, edgecolor="white", linewidth=0.5, legend=True,
               missing_kwds={"color": "#E0E0E0", "label": "sem dado"}, legend_kwds={"shrink": 0.6}, **kw)
        g[g["regiao"].isin(["Sudeste", "Sul", "Nordeste"])].dissolve(by="regiao").boundary.plot(ax=ax, color="#1F3864", linewidth=1.4)
        for _, row in g.iterrows():
            p = row.geometry.representative_point()
            ax.annotate(row["uf"], (p.x, p.y), ha="center", va="center", fontsize=6.5, color="#263238")
        ax.set_title(tit, fontsize=10, fontweight="bold")
        ax.text(0.01, 0.01, fonte, transform=ax.transAxes, fontsize=7, color="#555555")
        ax.set_axis_off()
    fig.suptitle("Reforma e Autoconstrução por UF, contorno nas três regiões da tese", fontsize=12)
    fig.tight_layout()
    fig.savefig(MAPS / "f52_mapas_uf_quatro_paineis.png", dpi=150)
    plt.close(fig)

    # Barras: participação de cada região em domicílios, gasto POF, poder de compra, inadequação e esgoto inadequado
    cols = [("pct_domicilios", "Domicílios"), ("chave_pof", "Gasto POF com reforma"), ("chave_poder_compra", "Poder de compra"),
            ("pct_inadequacao_br", "Inadequação edilícia"), ("pct_esgoto_inadequado_br", "Esgoto inadequado")]
    fig, ax = plt.subplots(figsize=(11, 5))
    x = np.arange(len(ORDEM_REG))
    for i, (c, lab) in enumerate(cols):
        vals = reg.loc[ORDEM_REG, c].values * 100
        ax.bar(x + (i - 2) * 0.16, vals, width=0.16, label=lab)
        for xi, v in zip(x + (i - 2) * 0.16, vals):
            ax.text(xi, v + 0.5, f"{v:.0f}", ha="center", fontsize=7)
    ax.set_xticks(x, ORDEM_REG)
    ax.set_ylabel("% do Brasil")
    ax.set_title("Participação de Cada Região no Brasil [%]", fontweight="bold")
    ax.legend(fontsize=8, ncol=3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "Fontes: FJP 2024 e Inadequação 2023; POF 2017-2018 (SIDRA 6715); PNAD Contínua 2025. Elaboração própria.", fontsize=7)
    fig.tight_layout()
    fig.savefig(MAPS / "f52_participacao_regioes.png", dpi=150)
    plt.close(fig)

    pd.set_option("display.width", 250)
    print(reg.loc[ORDEM_REG, ["pct_domicilios", "chave_pof", "chave_poder_compra", "chave_media", "renda_pc_2025_pond", "pof_reforma_manut_por_familia_ano_2018",
                              "pof_sidra_N2_reforma_manut_mes", "inadequacao_edilicia_pct", "esgoto_inadequado_pct", "pct_inadequacao_br", "pct_esgoto_inadequado_br"]].round(3).to_string())
    print(pmc_reg.round(3).to_string())
    print("BR PMC", res["pmc_br"])
    print(merc.pivot_table(index="regiao", columns=["metodo", "chave"], values="mercado_2024_rs_mi").loc[ORDEM_REG].round(0).T.to_string())
    print(df[["uf", "regiao", "pof_reforma_mais_manutencao_mes", "rendimento_domiciliar_per_capita_2025_rs", "inadequacao_edilicia_pct", "esgoto_inadequado_pct",
              "pmc_2025_vs_2021", "pmc_jan_ult_2026_vs_2025", "pool_pof_rs_mi"]].sort_values(["regiao", "pool_pof_rs_mi"], ascending=[True, False]).round(3).to_string())


if __name__ == "__main__":
    main()
