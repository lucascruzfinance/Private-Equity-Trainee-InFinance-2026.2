from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "06_dados" / "web" / "series_e4" / "pmc_mat.json"
OUT = ROOT / "06_dados" / "web" / "pof_2017_2018_autoconstrucao" / "processado"
CHART = ROOT / "teses_finais" / "Brasil" / "dados" / "autoconstrucao" / "mapas" / "pmc_volume_2015_2026.png"
TARGETS = {"Brasil", "Minas Gerais", "Espírito Santo", "Rio de Janeiro", "São Paulo", "Paraná", "Santa Catarina", "Rio Grande do Sul"}


def main() -> None:
    payload = json.loads(RAW.read_text(encoding="utf-8"))
    series = payload[0]["resultados"][0]["series"]
    rows: list[dict[str, object]] = []
    for item in series:
        place = item["localidade"]["nome"]
        if place not in TARGETS:
            continue
        for period, value in item["serie"].items():
            if "201501" <= period <= "202607":
                rows.append({"localidade": place, "periodo": period, "indice_volume": float(value)})
    monthly = pd.DataFrame(rows)
    monthly["ano"] = monthly["periodo"].str[:4].astype(int)
    monthly["mes"] = monthly["periodo"].str[4:].astype(int)
    monthly.to_csv(OUT / "pmc_mensal_2015_2026.csv", index=False, encoding="utf-8-sig")

    full = monthly[monthly["ano"] <= 2025].groupby(["localidade", "ano"], as_index=False)["indice_volume"].mean()
    jan_jul = monthly[monthly["mes"] <= 7].groupby(["localidade", "ano"], as_index=False)["indice_volume"].mean()
    jan_jul = jan_jul[jan_jul["ano"].isin([2025, 2026])]
    annual = pd.concat([full, jan_jul[jan_jul["ano"] == 2026]], ignore_index=True)
    annual["variacao_aa_pct"] = annual.groupby("localidade")["indice_volume"].pct_change()
    comp = jan_jul.pivot(index="localidade", columns="ano", values="indice_volume")
    comp["jan_jul_2026_vs_2025_pct"] = comp[2026] / comp[2025] - 1
    annual = annual.merge(comp[["jan_jul_2026_vs_2025_pct"]], left_on="localidade", right_index=True, how="left")
    annual.loc[annual["ano"] == 2026, "variacao_aa_pct"] = annual.loc[annual["ano"] == 2026, "jan_jul_2026_vs_2025_pct"]
    annual.to_csv(OUT / "pmc_anual_2015_2026.csv", index=False, encoding="utf-8-sig")

    national = annual[(annual["localidade"] == "Brasil") & (annual["ano"] <= 2025)].copy()
    fig, ax = plt.subplots(figsize=(11, 5.8))
    ax.plot(national["ano"], national["indice_volume"], color="#0B5FA5", marker="o", linewidth=2.4)
    for _, row in national.iterrows():
        ax.annotate(f"{row['indice_volume']:.1f}".replace(".", ","), (row["ano"], row["indice_volume"]), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8)
    ax.axvspan(2020, 2021, color="#DCEAF7", alpha=0.65)
    ax.text(2020.5, national["indice_volume"].max() + 5, "pico de reformas na pandemia", ha="center", fontsize=8, color="#355C7D")
    ax.set_title("Varejo de materiais perdeu o pico da pandemia", loc="left", fontsize=15, fontweight="bold")
    ax.set_ylabel("Índice de volume, média mensal, 2022 igual a 100")
    ax.set_xlabel("")
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    jan_jul_change = comp.loc["Brasil", "jan_jul_2026_vs_2025_pct"]
    ax.text(0.99, 0.05, f"Jan a jul de 2026 contra 2025: {jan_jul_change:.1%}".replace(".", ","), transform=ax.transAxes, ha="right", fontsize=9, fontweight="bold", color="#0B5FA5")
    ax.text(0, -0.19, "Série anual até 2025; 2026 aparece apenas como variação no mesmo período. Fonte: IBGE, PMC, SIDRA 8757", transform=ax.transAxes, fontsize=8, color="#555555")
    fig.tight_layout()
    fig.savefig(CHART, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(national.to_string(index=False))


if __name__ == "__main__":
    main()
