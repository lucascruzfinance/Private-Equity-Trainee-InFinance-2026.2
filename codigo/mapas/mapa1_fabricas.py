# -*- coding: utf-8 -*-
"""Mapa 1 - A oferta: fabricas de Tigre, Krona e Amanco (Fase 17, P1).

Le possivel_ma/dados/fabricas.csv (curado e com fonte), geocodifica cidade->lat/long (cache),
e desenha:
  - Brasil: pontos das 3 marcas (cor por grupo, forma por status) + circulo geodesico de 600 km
    somente nas quatro origens confirmadas de tubos acabados da Tigre;
  - Americas: pontos das unidades no exterior (Tigre por pais; Dura/EUA por cidade);
  - versao interativa em HTML (folium).
Nenhuma coordenada inventada: o que nao geocodificar nao vira ponto e sai avisado.
Saidas em possivel_ma/mapas/.
"""
import sys, csv
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import POSSIVEL_MA, carrega_uf_geojson, circulo_geodesico, geocodifica

CSV_FAB = POSSIVEL_MA / "dados" / "fabricas.csv"
SAIDA = POSSIVEL_MA / "mapas"
SAIDA.mkdir(parents=True, exist_ok=True)

COR = {"Tigre": "#c8102e", "Krona": "#0033a0", "Amanco Wavin": "#00843d"}
RAIO_KM = 600.0


def chave_e_busca(r):
    pais = r["pais"].strip()
    cidade = r["cidade"].strip()
    uf = r["uf"].strip()
    logr = r["logradouro"].strip()
    if cidade:  # Brasil ou EUA -> nivel cidade (o logradouro fica no csv como fonte do endereco)
        ch = f"{cidade}|{uf}|{pais}"
        if pais == "Estados Unidos":
            txt = f"{cidade}, {uf}, USA"
        else:
            txt = f"{cidade}, {uf}, Brasil"
    else:  # exterior nivel pais
        ch = f"|{'' }|{pais}"
        txt = pais
    return ch, txt


def main():
    rows = list(csv.DictReader(open(CSV_FAB, encoding="utf-8")))
    consultas = []
    vistos = set()
    for r in rows:
        ch, txt = chave_e_busca(r)
        if ch not in vistos:
            vistos.add(ch)
            consultas.append((ch, txt))
    print(f"[1] {len(rows)} linhas, {len(consultas)} locais unicos a geocodificar")
    coords = geocodifica(consultas)

    for r in rows:
        ch, _ = chave_e_busca(r)
        r["_xy"] = coords.get(ch)  # (lat, lon, fonte) ou None
    faltam = [r for r in rows if r["_xy"] is None]
    if faltam:
        print(f"[!] {len(faltam)} sem coordenada (nao plotadas):",
              [f'{x["grupo"]}/{x["cidade"] or x["pais"]}' for x in faltam])

    _plot_png(rows)
    _plot_html(rows)
    _resumo(rows)


def _marcador(status):
    if status.startswith("ativa"):
        return "o", 1.0, 70
    if status.startswith("indicio"):
        return "o", 0.40, 55
    if status.startswith("fechada"):
        return "X", 0.65, 70
    return "o", 0.8, 55


def _plot_png(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    gj = carrega_uf_geojson()
    fig, (axbr, axam) = plt.subplots(1, 2, figsize=(16.5, 8.2))

    def desenha_ufs(ax):
        for f in gj["features"]:
            geom = f["geometry"]
            polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
            for poly in polys:
                ext = poly[0]
                xs = [p[0] for p in ext]
                ys = [p[1] for p in ext]
                ax.fill(xs, ys, facecolor="#f2f2ef", edgecolor="#b9b9b9", linewidth=0.5, zorder=1)

    # --- Painel Brasil ---
    desenha_ufs(axbr)
    # circulos de 600 km das fabricas Tigre no Brasil
    for r in rows:
        if r["grupo"] != "Tigre" or r["pais"] != "Brasil" or r["_xy"] is None:
            continue
        if r["status"].startswith("fechada") or r["marca"] != "Tubos e Conexoes":
            continue
        lat, lon, _ = r["_xy"]
        circ = circulo_geodesico(lat, lon, RAIO_KM)
        xs = [p[0] for p in circ]
        ys = [p[1] for p in circ]
        tracej = r["status"].startswith("indicio")
        axbr.plot(xs, ys, color=COR["Tigre"], lw=1.1, ls="--" if tracej else "-",
                  alpha=0.5 if tracej else 0.75, zorder=2)
        axbr.fill(xs, ys, color=COR["Tigre"], alpha=0.05, zorder=1)
    # pontos BR
    for r in rows:
        if r["pais"] != "Brasil" or r["_xy"] is None:
            continue
        lat, lon, _ = r["_xy"]
        m, a, s = _marcador(r["status"])
        axbr.scatter(lon, lat, c=COR.get(r["grupo"], "#444"), marker=m, s=s, alpha=a,
                     edgecolors="white", linewidths=0.6, zorder=4)
        if r["grupo"] == "Tigre" and not r["status"].startswith("fechada"):
            axbr.annotate(r["cidade"], (lon, lat), fontsize=7.5, xytext=(4, 3),
                          textcoords="offset points", zorder=5)
    axbr.set_title("Fábricas no Brasil + cobertura das plantas de tubos da Tigre [raio 600 km]",
                   fontsize=10.5, loc="left")
    axbr.set_xlim(-74, -33); axbr.set_ylim(-34, 6)
    axbr.set_aspect(1.0); axbr.set_xticks([]); axbr.set_yticks([])

    # --- Painel Americas (exterior) ---
    # fundo simples: so os pontos; sem malha mundial (evitar dado nao citado)
    for r in rows:
        if r["pais"] == "Brasil" or r["_xy"] is None:
            continue
        lat, lon, _ = r["_xy"]
        m, a, s = _marcador(r["status"])
        axam.scatter(lon, lat, c=COR.get(r["grupo"], "#444"), marker=m, s=s + 20, alpha=a,
                     edgecolors="white", linewidths=0.6, zorder=4)
        rotulo = r["cidade"] if r["cidade"] else r["pais"]
        axam.annotate(rotulo, (lon, lat), fontsize=7.5, xytext=(4, 3),
                      textcoords="offset points", zorder=5)
    axam.set_title("Unidades no exterior - Tigre por pais; Dura (EUA) por cidade [localizacao]",
                   fontsize=10.5, loc="left")
    axam.set_xlim(-128, -33); axam.set_ylim(-58, 52)
    axam.set_aspect(1.0); axam.grid(True, color="#eee", lw=0.5)
    axam.set_xlabel("longitude"); axam.set_ylabel("latitude")

    leg_grupo = [Patch(facecolor=COR[g], label=g) for g in COR]
    leg_status = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#555", markersize=9, label="ativa (fonte atual)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#555", markersize=9, alpha=0.4, label="indicio 2010 (confirmar)"),
        Line2D([0], [0], marker="X", color="w", markerfacecolor="#555", markersize=9, label="fechada (historica)"),
        Line2D([0], [0], color=COR["Tigre"], lw=1.2, label="raio 600 km (Tigre, tubos acabados)"),
    ]
    axbr.legend(handles=leg_grupo + leg_status, loc="lower right", fontsize=7.5, framealpha=0.9)

    fig.suptitle("Mapa 1 - A oferta instalada: Tigre x Krona x Amanco Wavin (fabricas de PVC)",
                 fontsize=13, y=0.99, x=0.01, ha="left")
    fig.text(0.01, 0.012,
             "Fonte: Tigre, Relatorio de Sustentabilidade 2023 (unidades e enderecos, p.9 e p.93) e FRE 2025; Receita Federal (CNPJ); "
             "manuais/certificados Wavin e Orbia Careers; Krona institucional (ver fabricas.csv). Círculos Tigre somente em Joinville, Rio Claro, "
             "Escada e Manaus; Castro (pincéis) e Marechal Deodoro (composto) são pontos adjacentes sem raio. EUA: Beaumont/CA, Celina/TN, Janesville/WI.",
             fontsize=7, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    out = SAIDA / "mapa1_fabricas.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    print("[PNG]", out)


def _plot_html(rows):
    import folium
    centro = [-15.8, -52.0]
    fmap = folium.Map(location=centro, zoom_start=4, tiles="OpenStreetMap", control_scale=True)
    for r in rows:
        if r["_xy"] is None:
            continue
        lat, lon, fonte = r["_xy"]
        cor = {"Tigre": "red", "Krona": "blue", "Amanco Wavin": "green"}.get(r["grupo"], "gray")
        fechada = r["status"].startswith("fechada")
        popup = (f"<b>{r['grupo']}</b> - {r['marca']}<br>"
                 f"{r['cidade'] or ''} {r['uf'] or ''} {r['pais']}<br>"
                 f"status: {r['status']}<br>fonte: {r['fonte']}")
        folium.CircleMarker([lat, lon], radius=5, color=cor, weight=1,
                            fill=True, fill_opacity=0.25 if r["status"].startswith("indicio") else 0.85,
                            fill_color=cor, popup=folium.Popup(popup, max_width=320),
                            tooltip=f"{r['grupo']}: {r['cidade'] or r['pais']}").add_to(fmap)
        if fechada:
            folium.Marker([lat, lon], icon=folium.DivIcon(html='<div style="font:700 13px sans-serif;color:#555">x</div>')).add_to(fmap)
        if r["grupo"] == "Tigre" and r["pais"] == "Brasil" and not fechada and r["marca"] == "Tubos e Conexoes":
            folium.Circle([lat, lon], radius=RAIO_KM * 1000, color="#c8102e", weight=1,
                          dash_array="6" if r["status"].startswith("indicio") else None,
                          fill=True, fill_opacity=0.04).add_to(fmap)
    out = SAIDA / "mapa1_fabricas.html"
    fmap.save(str(out))
    print("[HTML]", out)


def _resumo(rows):
    def cont(cond):
        return sum(1 for r in rows if cond(r))
    print("\n== RESUMO ==")
    for g in COR:
        br = cont(lambda r: r["grupo"] == g and r["pais"] == "Brasil")
        ex = cont(lambda r: r["grupo"] == g and r["pais"] != "Brasil")
        print(f"  {g}: {br} no Brasil, {ex} no exterior (linhas no csv)")
    semxy = cont(lambda r: r["_xy"] is None)
    print(f"  sem coordenada: {semxy}")


if __name__ == "__main__":
    main()
