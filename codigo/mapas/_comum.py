# -*- coding: utf-8 -*-
"""Funcoes comuns dos mapas da pasta possivel_ma (Fase 17, P1).

Acha a raiz pelo Tese.md (paths.py). Carrega a malha de UFs do IBGE (06_dados/geo/br_uf.geojson),
desenha o buffer geodesico de 600 km (pyproj.Geod, nao em graus) e geocodifica cidade->lat/long com
cache local (Nominatim/OSM, 1 req/s). Nenhuma coordenada e inventada: o que nao geocodificar fica vazio
e o script avisa.
"""
import sys, json, time, csv
from pathlib import Path

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
sys.path.insert(0, str(RAIZ / "codigo"))
from paths import DADOS, ANALISES  # noqa

POSSIVEL_MA = ANALISES / "possivel_ma"
GEO = DADOS / "geo"
CACHE_GEO = POSSIVEL_MA / "dados" / "_geocode_cache.csv"

# IBGE: codigo da UF -> sigla (a malha so traz 'codarea')
UF_COD_SIGLA = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
    "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
    "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}


def carrega_uf_geojson():
    """Retorna o GeoJSON das UFs com a sigla em properties['sigla']."""
    gj = json.loads((GEO / "br_uf.geojson").read_text(encoding="utf-8"))
    for f in gj["features"]:
        cod = str(f["properties"].get("codarea", "")).zfill(2)
        f["properties"]["sigla"] = UF_COD_SIGLA.get(cod, cod)
    return gj


def circulo_geodesico(lat, lon, raio_km=600.0, n=180):
    """Lista de (lon, lat) de um circulo geodesico de raio_km em torno de (lat, lon).
    Usa pyproj.Geod (distancia real sobre o elipsoide WGS84), nunca buffer em graus."""
    from pyproj import Geod
    g = Geod(ellps="WGS84")
    pts = []
    for i in range(n + 1):
        az = 360.0 * i / n
        lon2, lat2, _ = g.fwd(lon, lat, az, raio_km * 1000.0)
        pts.append((lon2, lat2))
    return pts


def _le_cache():
    cache = {}
    if CACHE_GEO.exists():
        with open(CACHE_GEO, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                cache[row["chave"]] = (row["lat"], row["lon"], row["fonte"])
    return cache


def _grava_cache(cache):
    CACHE_GEO.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_GEO, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chave", "lat", "lon", "fonte"])
        for k, (la, lo, fo) in sorted(cache.items()):
            w.writerow([k, la, lo, fo])


def geocodifica(consultas, user_agent="tigre_pep_possivel_ma"):
    """consultas: lista de (chave, texto_busca). Retorna {chave: (lat, lon, fonte)}.
    Usa cache; so bate no Nominatim o que falta, a 1 req/s. O que nao resolver fica fora do dict."""
    from geopy.geocoders import Nominatim
    cache = _le_cache()
    ge1 = Nominatim(user_agent=user_agent, timeout=20)
    novos = 0
    for chave, texto in consultas:
        if chave in cache:
            continue
        try:
            loc = ge1.geocode(texto, country_codes=None)
            time.sleep(1.1)
        except Exception as e:
            print("  [geocode ERRO]", chave, "->", e)
            continue
        if loc:
            cache[chave] = (f"{loc.latitude:.6f}", f"{loc.longitude:.6f}", f"Nominatim/OSM ({texto})")
            novos += 1
            print(f"  [geocode OK] {chave}: {loc.latitude:.4f},{loc.longitude:.4f}")
        else:
            print("  [geocode VAZIO]", chave, "->", texto)
    if novos:
        _grava_cache(cache)
    return {k: (float(v[0]), float(v[1]), v[2]) for k, v in cache.items()}


def carrega_mun_geojson():
    """GeoJSON dos 5.571 municipios do IBGE; properties['cod_mun'] = codarea (7 digitos)."""
    gj = json.loads((GEO / "br_municipios.geojson").read_text(encoding="utf-8"))
    for f in gj["features"]:
        f["properties"]["cod_mun"] = str(f["properties"].get("codarea", ""))
    return gj


def centroides_municipios():
    """{cod_mun: (lon, lat)} via shapely (centroide do poligono)."""
    from shapely.geometry import shape
    out = {}
    for f in carrega_mun_geojson()["features"]:
        try:
            c = shape(f["geometry"]).centroid
            out[f["properties"]["cod_mun"]] = (c.x, c.y)
        except Exception:
            pass
    return out


def plantas_tigre_br_ativas(incluir_indicio=True, somente_tubos=True):
    """Lista plantas Tigre ativas; por padrao, apenas origens de tubos acabados.

    Castro produz ferramentas/pinceis e Marechal Deodoro produz composto. Esses sitios
    nao podem reduzir mecanicamente o gap logistico de tubos e conexoes.
    """
    import csv as _csv
    cache = geocodifica([])
    plantas = []
    with open(POSSIVEL_MA / "dados" / "fabricas.csv", encoding="utf-8") as fh:
        for r in _csv.DictReader(fh):
            if r["grupo"] != "Tigre" or r["pais"].strip() != "Brasil":
                continue
            if r["status"].startswith("fechada"):
                continue
            if somente_tubos and r["marca"].strip() != "Tubos e Conexoes":
                continue
            if (not incluir_indicio) and r["status"].startswith("indicio"):
                continue
            ch = f"{r['cidade'].strip()}|{r['uf'].strip()}|Brasil"
            if ch in cache:
                la, lo, _ = cache[ch]
                plantas.append((la, lo))
    return plantas


def dist_min_km(lon, lat, plantas_latlon):
    """Menor distancia geodesica (km) de (lon,lat) ate uma lista de plantas (lat,lon)."""
    from pyproj import Geod
    g = Geod(ellps="WGS84")
    return min(g.inv(lon, lat, pl[1], pl[0])[2] / 1000.0 for pl in plantas_latlon)


def desenha_uf_contorno(ax, cor="#6b6b6b", lw=0.4):
    for f in carrega_uf_geojson()["features"]:
        g = f["geometry"]
        partes = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in partes:
            ax.plot([q[0] for q in p[0]], [q[1] for q in p[0]], color=cor, lw=lw, zorder=3)


def coropleta_municipios(ax, val_por_cod, cmap, norm, edge="#ffffff", lw=0.04):
    """Desenha a coropleta municipal; val_por_cod = {cod_mun: valor}. Retorna a PolyCollection."""
    import numpy as np
    from matplotlib.collections import PolyCollection
    polys, vals = [], []
    for f in carrega_mun_geojson()["features"]:
        v = val_por_cod.get(f["properties"]["cod_mun"])
        if v is None:
            continue
        g = f["geometry"]
        partes = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in partes:
            polys.append([(x, y) for x, y in p[0]]); vals.append(v)
    pc = PolyCollection(polys, array=np.array(vals), cmap=cmap, norm=norm, edgecolors=edge, linewidths=lw)
    ax.add_collection(pc)
    return pc


def desenha_tigre_raio(ax, raio_km=600.0, cor="#c8102e"):
    for la, lo in plantas_tigre_br_ativas(incluir_indicio=False):
        c = circulo_geodesico(la, lo, raio_km)
        ax.plot([p[0] for p in c], [p[1] for p in c], color=cor, lw=1.4, zorder=4)
        ax.scatter(lo, la, c=cor, s=70, edgecolors="white", linewidths=0.8, zorder=5, marker="s")
