# -*- coding: utf-8 -*-
"""Mapa 5 - Agro: area irrigada PVC-relevante por municipio, Censo Agropecuario 2017 (Fase 17, P3).

Separa o que e tubo de PVC/PE (irrigacao localizada - gotejamento/microaspersao - e aspersao convencional)
do PIVO CENTRAL (aco/aluminio), que nao e mercado da Tigre, como o autor pediu. Choropleth por municipio
da area PVC-relevante (ha) + raio de 600 km. O pivo central (aco) vai no resumo, para contraste.
"""
import sys, csv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import (POSSIVEL_MA, coropleta_municipios, desenha_uf_contorno, desenha_tigre_raio,
                    plantas_tigre_br_ativas, centroides_municipios, dist_min_km)

CSV = POSSIVEL_MA / "dados" / "demanda_agro_irrigacao.csv"
SAIDA = POSSIVEL_MA / "mapas"
RAIO = 600.0


def main():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    for r in rows:
        for k in ("area_pvc_relev_ha", "area_pivo_central_ha", "area_irrig_total_ha"):
            r[k] = int(r[k])
    _coropleta(rows)
    _resumo(rows)


def _coropleta(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.cm as cm, matplotlib.colors as mcolors
    val = {r["cod_mun"]: r["area_pvc_relev_ha"] for r in rows if r["area_pvc_relev_ha"] > 0}
    fig, ax = plt.subplots(figsize=(11, 11))
    norm = mcolors.LogNorm(vmin=100, vmax=50000)
    coropleta_municipios(ax, val, "YlGn", norm, edge="#e8e8e8", lw=0.03)
    desenha_uf_contorno(ax)
    desenha_tigre_raio(ax, RAIO)
    ax.set_xlim(-74, -33); ax.set_ylim(-34, 6); ax.set_aspect(1.0); ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Agro - area irrigada PVC-relevante por municipio, Censo Agro 2017 [hectares]",
                 fontsize=13, y=0.93, x=0.12, ha="left")
    ax.set_title("PVC/PE = localizada (gotejo/microaspersao) + aspersao convencional; exclui pivo central (aco). "
                 "O PVC esta no SE e no NE (Vale do Sao Francisco), nao no CO (pivo). Quadrado = fabrica Tigre.",
                 fontsize=8.5, loc="left", color="#333", pad=6)
    cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap="YlGn"), ax=ax, shrink=0.5, pad=0.01)
    cb.set_label("area irrigada PVC-relevante (ha, escala log)", fontsize=8)
    fig.text(0.01, 0.02,
             "Fonte: IBGE, Censo Agropecuario 2017 (tabela SIDRA 6857, area irrigada por metodo), via API; acesso 09/10/2026. "
             "PVC-relevante = localizada + aspersao convencional (38% da area nacional); pivo central (aco) = 17%, excluido.",
             fontsize=7, color="#555")
    out = SAIDA / "mapa5_agro.png"
    fig.savefig(out, dpi=150, bbox_inches="tight"); print("[PNG]", out)


def _resumo(rows):
    cen = centroides_municipios(); plantas = plantas_tigre_br_ativas(incluir_indicio=False)
    tot_pvc = sum(r["area_pvc_relev_ha"] for r in rows)
    tot_pivo = sum(r["area_pivo_central_ha"] for r in rows)
    fora = 0; detalhe = []
    for r in rows:
        xy = cen.get(r["cod_mun"])
        if not xy:
            continue
        d = dist_min_km(xy[0], xy[1], plantas)
        if d > RAIO:
            fora += r["area_pvc_relev_ha"]
            detalhe.append((r["municipio"], r["uf"], r["area_pvc_relev_ha"], round(d)))
    print(f"\n== Agro (irrigacao PVC-relevante) ==")
    print(f"Brasil PVC-relevante: {tot_pvc:,} ha | pivo central (aco, fora do mercado Tigre): {tot_pivo:,} ha")
    print(f"  PVC-relevante fora do raio de 600 km: {fora:,} ha ({100*fora/tot_pvc:.0f}%)")
    print("  Top 12 municipios (area PVC-relevante) fora do raio:")
    for m, u, a, dd in sorted(detalhe, key=lambda x: -x[2])[:12]:
        print(f"    {m:<24}/{u:<2} PVC-relev {a:>7,} ha  dist {dd} km")


if __name__ == "__main__":
    main()
