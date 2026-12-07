# -*- coding: utf-8 -*-
"""Mapa 4 - Saneamento: deficit de rede de agua (Marco Legal), Censo 2022, por municipio (Fase 17, P3).

O Marco Legal (Lei 14.026/2020) poe a meta de 99% de agua e 90% de esgoto ate 2033. A demanda de tubo da
CONCESSIONARIA e o gap de rede. Aqui o recorte e AGUA: % de domicilios sem ligacao a rede geral (Censo 2022,
tabela SIDRA 6803), por municipio, que e o indicador distinto da inadequacao do Mapa 2. Overlay do raio de 600 km.
Diferenca-chave do comprador: rede e comprada por licitacao/contrato-quadro, onde a marca Tigre vale menos (premio 13%).
"""
import sys, csv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import (POSSIVEL_MA, coropleta_municipios, desenha_uf_contorno, desenha_tigre_raio,
                    plantas_tigre_br_ativas, centroides_municipios, dist_min_km)

CSV = POSSIVEL_MA / "dados" / "demanda_habitacao.csv"
SAIDA = POSSIVEL_MA / "mapas"
RAIO = 600.0


def main():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    for r in rows:
        r["agua_semrede_pct"] = float(r["agua_semrede_pct"]); r["agua_semrede_n"] = int(r["agua_semrede_n"])
        r["esg_inad_n"] = int(r["esg_inad_n"])
    _coropleta(rows)
    _resumo(rows)


def _coropleta(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.cm as cm, matplotlib.colors as mcolors
    val = {r["cod_mun"]: r["agua_semrede_pct"] for r in rows}
    fig, ax = plt.subplots(figsize=(11, 11))
    norm = mcolors.Normalize(vmin=0, vmax=60)
    coropleta_municipios(ax, val, "GnBu", norm)
    desenha_uf_contorno(ax)
    desenha_tigre_raio(ax, RAIO)
    ax.set_xlim(-74, -33); ax.set_ylim(-34, 6); ax.set_aspect(1.0); ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Saneamento - domicilios sem rede geral de agua por municipio, Censo 2022 [% dos domicilios]",
                 fontsize=13, y=0.93, x=0.12, ha="left")
    ax.set_title("Marco Legal (Lei 14.026/2020): meta de 99% de agua ate 2033. O gap de rede esta no Norte, no "
                 "semiarido e no interior - fora do raio. Quadrado = fabrica Tigre.", fontsize=9, loc="left", color="#333", pad=6)
    cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap="GnBu"), ax=ax, shrink=0.5, pad=0.01)
    cb.set_label("domicilios sem ligacao a rede geral de agua (%)", fontsize=8)
    fig.text(0.01, 0.02,
             "Fonte: IBGE, Censo 2022 - Resultados do Universo (tabela SIDRA 6803, 'nao possui ligacao com a rede geral'), via API; acesso 09/10/2026. "
             "Meta de rede = Marco Legal do Saneamento (Lei 14.026/2020). A rede e comprada por licitacao/contrato-quadro (premio da marca cai a ~13%).",
             fontsize=7, color="#555")
    out = SAIDA / "mapa4_saneamento.png"
    fig.savefig(out, dpi=150, bbox_inches="tight"); print("[PNG]", out)


def _resumo(rows):
    cen = centroides_municipios(); plantas = plantas_tigre_br_ativas(incluir_indicio=False)
    fora_n = fora_tot = tot_a = 0
    detalhe = []
    for r in rows:
        xy = cen.get(r["cod_mun"])
        if not xy:
            continue
        d = dist_min_km(xy[0], xy[1], plantas); fora = d > RAIO
        tot_a += r["agua_semrede_n"]
        if fora:
            fora_n += r["agua_semrede_n"]
            detalhe.append((r["municipio"], r["uf"], r["agua_semrede_n"], r["agua_semrede_pct"], round(d)))
    print(f"\n== Saneamento (agua) ==")
    print(f"Brasil domicilios sem rede de agua: {tot_a:,}")
    print(f"  fora do raio de 600 km: {fora_n:,} ({100*fora_n/tot_a:.0f}%)")
    print("  Top 12 (absoluto) fora do raio:")
    for m, u, n, p, dd in sorted(detalhe, key=lambda x: -x[2])[:12]:
        print(f"    {m:<22}/{u:<2} sem rede agua {n:>7,} ({p:>4}%) dist {dd} km")


if __name__ == "__main__":
    main()
