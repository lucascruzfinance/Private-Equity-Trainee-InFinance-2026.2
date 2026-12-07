# -*- coding: utf-8 -*-
"""Mapa 6 - EUA: a Dura e a consolidacao de conexoes de PVC (Fase 17, P5).

Plota as 3 plantas da Dura (Beaumont/CA, Celina/TN, Janesville/WI), os concorrentes/alvos e os canais
(distribuidores), com um raio economico de ~500 km (premissa declarada) em torno de cada planta da Dura.
A leitura: as plantas estao dispersas (sem cluster) e os alvos ao redor ja foram consolidados (LASCO=Westlake)
ou sao grandes (Spears). Saida PNG + HTML (folium, com basemap).
"""
import sys, csv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import POSSIVEL_MA, geocodifica, circulo_geodesico

CSV = POSSIVEL_MA / "alvos" / "alvos_eua.csv"
SAIDA = POSSIVEL_MA / "mapas"
RAIO = 500.0  # premissa: raio economico de conexoes injetadas (produto de maior valor/peso que tubo)

COR = {"planta propria": "#c8102e", "concorrente": "#f08a24", "concorrente (consolidado)": "#999999",
       "adjacente": "#f0c330", "cliente/distribuidor": "#2166ac", "parceiro/JV": "#5aa469"}


def main():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    consultas = [(f"{r['cidade']}|{r['estado']}", f"{r['cidade']}, {r['estado']}, USA") for r in rows]
    coords = geocodifica(consultas)
    for r in rows:
        r["_xy"] = coords.get(f"{r['cidade']}|{r['estado']}")
    _png(rows)
    _html(rows)
    _resumo(rows)


def _png(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    fig, ax = plt.subplots(figsize=(13, 8))
    # raios em torno das plantas Dura
    for r in rows:
        if r["papel"] == "planta propria" and r["_xy"]:
            lat, lon, _ = r["_xy"]
            c = circulo_geodesico(lat, lon, RAIO)
            ax.plot([p[0] for p in c], [p[1] for p in c], color="#c8102e", lw=1.2, alpha=0.7, zorder=2)
            ax.fill([p[0] for p in c], [p[1] for p in c], color="#c8102e", alpha=0.05, zorder=1)
    for r in rows:
        if not r["_xy"]:
            continue
        lat, lon, _ = r["_xy"]
        cor = COR.get(r["papel"], "#444")
        mk = "s" if r["papel"] == "planta propria" else "o"
        ax.scatter(lon, lat, c=cor, s=90 if mk == "s" else 60, marker=mk,
                   edgecolors="white", linewidths=0.7, zorder=4)
        ax.annotate(r["entidade"].split(" (")[0].split(" / ")[0], (lon, lat), fontsize=7.5,
                    xytext=(4, 3), textcoords="offset points", zorder=5)
    ax.set_xlim(-125, -67); ax.set_ylim(24, 50); ax.set_aspect(1.25)
    ax.grid(True, color="#eee", lw=0.5); ax.set_xlabel("longitude"); ax.set_ylabel("latitude")
    fig.suptitle("EUA - a Dura (Tigre) e a consolidacao de conexoes de PVC [localizacao; raio ~500 km]",
                 fontsize=12.5, y=0.98, x=0.09, ha="left")
    ax.set_title("As 3 plantas da Dura estao dispersas (CA, TN, WI) - nao ha cluster. Ao lado de Celina esta a LASCO, "
                 "ja da Westlake; perto de Beaumont, a Spears (grande). Poucos bolt-ons independentes.",
                 fontsize=8.5, loc="left", color="#333", pad=6)
    leg = [Line2D([0], [0], marker="s", color="w", markerfacecolor="#c8102e", markersize=10, label="Dura (Tigre)"),
           Line2D([0], [0], marker="o", color="w", markerfacecolor="#f08a24", markersize=9, label="concorrente (alvo possivel)"),
           Line2D([0], [0], marker="o", color="w", markerfacecolor="#999999", markersize=9, label="concorrente ja consolidado (Westlake)"),
           Line2D([0], [0], marker="o", color="w", markerfacecolor="#f0c330", markersize=9, label="adjacente (Fernco)"),
           Line2D([0], [0], marker="o", color="w", markerfacecolor="#2166ac", markersize=9, label="cliente/distribuidor (canal)"),
           Line2D([0], [0], marker="o", color="w", markerfacecolor="#5aa469", markersize=9, label="parceiro/JV (ADS)")]
    ax.legend(handles=leg, loc="lower left", fontsize=7.5, framealpha=0.9)
    fig.text(0.09, 0.02,
             "Fonte: RAS Tigre 2023 (plantas Dura); sites e catalogos das empresas; 8-K SEC (Pool, SiteOne, ADS); canais_da_dura_2026.md. "
             "Raio de 500 km = premissa de alcance economico de conexoes injetadas [premissa, declarada]. LASCO = Westlake desde 2021.",
             fontsize=7, color="#555")
    out = SAIDA / "mapa6_dura.png"
    fig.savefig(out, dpi=150, bbox_inches="tight"); print("[PNG]", out)


def _html(rows):
    import folium
    fmap = folium.Map(location=[39, -96], zoom_start=4, tiles="OpenStreetMap", control_scale=True)
    for r in rows:
        if not r["_xy"]:
            continue
        lat, lon, _ = r["_xy"]
        cor = {"planta propria": "red", "concorrente": "orange", "concorrente (consolidado)": "gray",
               "adjacente": "beige", "cliente/distribuidor": "blue", "parceiro/JV": "green"}.get(r["papel"], "black")
        if r["papel"] == "planta propria":
            folium.Circle([lat, lon], radius=RAIO * 1000, color="#c8102e", weight=1, fill=True, fill_opacity=0.04).add_to(fmap)
        folium.CircleMarker([lat, lon], radius=6, color=cor, fill=True, fill_opacity=0.85,
                            popup=folium.Popup(f"<b>{r['entidade']}</b><br>{r['cidade']}/{r['estado']}<br>"
                                               f"{r['o_que_faz']}<br>status: {r['status_m&a']}", max_width=300),
                            tooltip=r["entidade"]).add_to(fmap)
    out = SAIDA / "mapa6_dura.html"
    fmap.save(str(out)); print("[HTML]", out)


def _resumo(rows):
    faltam = [r["entidade"] for r in rows if not r["_xy"]]
    print("sem coordenada:", faltam or "nenhum")


if __name__ == "__main__":
    main()
