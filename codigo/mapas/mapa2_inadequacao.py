# -*- coding: utf-8 -*-
"""Mapa 2 - Inadequacao habitacional (driver da autoconstrucao), Censo 2022, por municipio (Fase 17, P2).

Le possivel_ma/dados/demanda_habitacao.csv (Censo 2022 via SIDRA: esgoto inadequado, sem banheiro exclusivo,
sem rede de agua), calcula a distancia de cada municipio a fabrica Tigre ATIVA-CONFIRMADA mais proxima,
marca os que estao fora do raio de 600 km e desenha a coropleta nacional + o raio.
Saida: coropleta PNG, HTML folium (raio + top municipios de demanda fora do raio) e a base enriquecida.
"""
import sys, csv
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import (POSSIVEL_MA, carrega_uf_geojson, carrega_mun_geojson, centroides_municipios,
                    plantas_tigre_br_ativas, dist_min_km, circulo_geodesico)

CSV = POSSIVEL_MA / "dados" / "demanda_habitacao.csv"
SAIDA = POSSIVEL_MA / "mapas"
RAIO = 600.0
COR_TIGRE = "#c8102e"


def enriquece_distancia(rows):
    cen = centroides_municipios()
    plantas = plantas_tigre_br_ativas(incluir_indicio=False)  # 4 confirmadas = cobertura real
    for r in rows:
        xy = cen.get(r["cod_mun"])
        if xy:
            d = dist_min_km(xy[0], xy[1], plantas)
            r["dist_tigre_km"] = round(d)
            r["fora_raio_600"] = "sim" if d > RAIO else "nao"
            r["_xy"] = xy
        else:
            r["dist_tigre_km"] = ""; r["fora_raio_600"] = ""; r["_xy"] = None
    return rows


def main():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    for r in rows:
        r["domicilios"] = int(r["domicilios"]); r["esg_inad_n"] = int(r["esg_inad_n"])
        r["indice_inadeq_pct"] = float(r["indice_inadeq_pct"]); r["esg_inad_pct"] = float(r["esg_inad_pct"])
    enriquece_distancia(rows)

    # regrava csv com as colunas novas
    campos = [c for c in rows[0].keys() if not c.startswith("_")]
    with open(CSV, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)

    _coropleta(rows)
    _html(rows)
    _tabelas(rows)


def _coropleta(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    import matplotlib.cm as cm, matplotlib.colors as mcolors

    val = {r["cod_mun"]: r["indice_inadeq_pct"] for r in rows}
    gj = carrega_mun_geojson()
    polys, vals = [], []
    for f in gj["features"]:
        v = val.get(f["properties"]["cod_mun"])
        if v is None:
            continue
        geom = f["geometry"]
        partes = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for p in partes:
            polys.append([(x, y) for x, y in p[0]]); vals.append(v)

    fig, ax = plt.subplots(figsize=(11, 11))
    norm = mcolors.Normalize(vmin=0, vmax=max(40.0, min(70, max(vals))))
    pc = PolyCollection(polys, array=np.array(vals), cmap="YlOrRd", norm=norm,
                        edgecolors="#ffffff", linewidths=0.04)
    ax.add_collection(pc)
    # contorno das UFs
    for f in carrega_uf_geojson()["features"]:
        geom = f["geometry"]
        partes = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for p in partes:
            xs = [q[0] for q in p[0]]; ys = [q[1] for q in p[0]]
            ax.plot(xs, ys, color="#6b6b6b", lw=0.4, zorder=3)
    # plantas Tigre ativas-confirmadas + raio 600 km
    plantas = plantas_tigre_br_ativas(incluir_indicio=False)
    for la, lo in plantas:
        c = circulo_geodesico(la, lo, RAIO)
        ax.plot([p[0] for p in c], [p[1] for p in c], color=COR_TIGRE, lw=1.4, zorder=4)
        ax.scatter(lo, la, c=COR_TIGRE, s=70, edgecolors="white", linewidths=0.8, zorder=5, marker="s")
    ax.set_xlim(-74, -33); ax.set_ylim(-34, 6); ax.set_aspect(1.0)
    ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Inadequacao habitacional domiciliar por municipio - indice Censo 2022 [% dos domicilios]",
                 fontsize=13, y=0.93, x=0.12, ha="left")
    ax.set_title("A demanda de autoconstrucao mora fora do raio da Tigre: Norte, interior do NE e Centro-Oeste. "
                 "Quadrado = fabrica ativa; circulo = 600 km.",
                 fontsize=9, loc="left", color="#333", pad=6)
    cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap="YlOrRd"), ax=ax, shrink=0.5, pad=0.01)
    cb.set_label("indice de inadequacao (% dos domicilios)", fontsize=8)
    fig.text(0.01, 0.02,
             "Fonte: IBGE, Censo 2022 - Resultados do Universo (tabelas SIDRA 6803, 6805, 6806), via API de agregados; acesso 09/10/2026. "
             "Esgoto inadequado = total menos 'rede geral/pluvial/fossa ligada a rede'. Indice e composicao do analista [est].",
             fontsize=7, color="#555")
    out = SAIDA / "mapa2_inadequacao.png"
    fig.savefig(out, dpi=150, bbox_inches="tight"); print("[PNG]", out)


def _html(rows):
    import folium
    fora = [r for r in rows if r["fora_raio_600"] == "sim" and r["_xy"]]
    fora.sort(key=lambda r: -r["esg_inad_n"])
    fmap = folium.Map(location=[-14, -52], zoom_start=4, tiles="OpenStreetMap", control_scale=True)
    for la, lo in plantas_tigre_br_ativas(incluir_indicio=False):
        folium.Circle([la, lo], radius=RAIO * 1000, color=COR_TIGRE, weight=1, fill=True, fill_opacity=0.03).add_to(fmap)
        folium.CircleMarker([la, lo], radius=5, color=COR_TIGRE, fill=True, fill_opacity=0.9,
                            tooltip="Tigre (ativa)").add_to(fmap)
    import math
    for r in fora[:60]:
        lo, la = r["_xy"]
        folium.CircleMarker([la, lo], radius=3 + math.sqrt(r["esg_inad_n"]) / 90,
                            color="#7a0177", fill=True, fill_opacity=0.6, weight=0.5,
                            popup=folium.Popup(f"<b>{r['municipio']}/{r['uf']}</b><br>"
                                               f"domicilios: {r['domicilios']:,}<br>"
                                               f"esgoto inadequado: {r['esg_inad_n']:,} ({r['esg_inad_pct']}%)<br>"
                                               f"indice inadequacao: {r['indice_inadeq_pct']}%<br>"
                                               f"dist. Tigre ativa: {r['dist_tigre_km']} km", max_width=300),
                            tooltip=f"{r['municipio']}/{r['uf']}").add_to(fmap)
    out = SAIDA / "mapa2_inadequacao.html"
    fmap.save(str(out)); print("[HTML]", out)


def _tabelas(rows):
    fora = [r for r in rows if r["fora_raio_600"] == "sim"]
    dentro = [r for r in rows if r["fora_raio_600"] == "nao"]
    nd = sum(r["domicilios"] for r in fora); ne = sum(r["esg_inad_n"] for r in fora)
    td = sum(r["domicilios"] for r in rows); te = sum(r["esg_inad_n"] for r in rows)
    print(f"\n== Municipios FORA do raio de 600 km (Tigre ativa): {len(fora)} de {len(rows)} ==")
    print(f"   domicilios fora: {nd:,} ({100*nd/td:.0f}% do Brasil) | esgoto inadequado fora: {ne:,} ({100*ne/te:.0f}% do total nacional)")
    print("\n   Top 15 por DEMANDA (domicilios com esgoto inadequado) FORA do raio:")
    for r in sorted(fora, key=lambda r: -r["esg_inad_n"])[:15]:
        print(f"     {r['municipio']:<22}/{r['uf']:<2} esg_inad {r['esg_inad_n']:>8,} ({r['esg_inad_pct']:>4}%) idx {r['indice_inadeq_pct']:>4}% dist {r['dist_tigre_km']} km")


if __name__ == "__main__":
    main()
