"""P3 (Fase 29) - de onde sai o tubo e quanto custa levar: distancia ponderada pela demanda de cada UF ate a fabrica mais proxima da
Tigre e das concorrentes com planta conhecida, e o frete calibrado no gasto real da Tigre.

Distancia: linha reta (haversine) entre o centroide do municipio (malha IBGE, 06_dados/geo/br_municipios.geojson) e a fabrica
(05_analises_e_teses/possivel_ma/dados/fabricas.csv + _geocode_cache.csv), na mesma metrica do modelo da camada 2.
Pesos: (a) populacao 2024 do municipio (SINISA 2024; proxy de reposicao e manutencao) e (b) domicilios que faltam ligar ao esgoto
para chegar a 90% (Censo 2022, dados/p1_municipios_gap.csv; proxy de expansao).
Frete calibrado [est]: logistica + veiculos da Tigre em 2025 = R$ 115,9 mm (DFP 2025, nota de custos por natureza) / 246,0 kt =
R$ 471/t, sobre a distancia media de 471 km ponderada por domicilios (CAMADA2 §14.2) -> R$ 1,00 por t.km em linha reta. Supoe que todo
o gasto de logistica e frete de saida e proporcional a distancia (limite: parte do frete pode estar nas despesas de venda).
Saida: dados/p3_distancias_uf.csv. Uso: python -I p3_frete_distancias.py"""
import csv, json, math, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

D = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
PM = RAIZ / "05_analises_e_teses/possivel_ma/dados"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
FRETE_RS_T_KM = 115.9e6 / 246_022 / 471   # R$ por t.km em linha reta [est]
PLANTAS_TUBO = {  # so plantas de tubo ativas no Brasil, do fabricas.csv
    "Tigre": ["Rio Claro|SP", "Joinville|SC"],          # Escada (PE) e Manaus (AM) fora do raio do Sul/Sudeste
    "Amanco Wavin": ["Sumare|SP", "Sao Jose dos Campos|SP", "Ribeirao das Neves|MG", "Joinville|SC", "Anapolis|GO"],
    "Krona": ["Joinville|SC", "Aparecida de Goiania|GO"],
}


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def centroide(geom):
    anel = geom["coordinates"][0] if geom["type"] == "Polygon" else max((p[0] for p in geom["coordinates"]), key=len)
    xs, ys = [p[0] for p in anel], [p[1] for p in anel]
    return sum(ys) / len(ys), sum(xs) / len(xs)


def main():
    geo = {}
    cache = {r["chave"]: (float(r["lat"]), float(r["lon"])) for r in csv.DictReader(open(PM / "_geocode_cache.csv", encoding="utf-8"))}
    plantas = {g: [cache[f"{p}|Brasil"] for p in ps] for g, ps in PLANTAS_TUBO.items()}
    for ft in json.load(open(RAIZ / "06_dados/geo/br_municipios.geojson", encoding="utf-8"))["features"]:
        geo[ft["properties"]["codarea"]] = centroide(ft["geometry"])
    pop = {r["cod_ibge"]: (r["uf"], float(r["pop_total"] or 0)) for r in csv.DictReader(open(D / "p2_municipios_prestadores.csv", encoding="utf-8"))}
    gapm = {r["cod_ibge"]: float(r["domicilios_faltando_ate_90pct"] or 0) for r in csv.DictReader(open(D / "p1_municipios_gap.csv", encoding="utf-8"))}
    acc = defaultdict(lambda: defaultdict(float))
    for cod, (uf, p) in pop.items():
        if uf not in UFS or cod not in geo:
            continue
        c = geo[cod]
        g = gapm.get(cod, 0.0)
        for grupo, pls in plantas.items():
            d = min(hav(c, x) for x in pls)
            acc[uf][f"{grupo}|pop"] += d * p
            acc[uf][f"{grupo}|gap"] += d * g
            if grupo == "Tigre":
                acc[uf]["tigre_rc"] += hav(c, plantas["Tigre"][0]) * p
                acc[uf]["tigre_jv"] += hav(c, plantas["Tigre"][1]) * p
        acc[uf]["pop"] += p
        acc[uf]["gap"] += g
    linhas = []
    for uf in UFS:
        a = acc[uf]
        lin = {"uf": uf}
        for grupo in plantas:
            lin[f"km_{grupo.split()[0].lower()}_pop"] = round(a[f"{grupo}|pop"] / a["pop"], 0)
            lin[f"km_{grupo.split()[0].lower()}_gap"] = round(a[f"{grupo}|gap"] / a["gap"], 0) if a["gap"] else ""
        lin["fabrica_tigre_mais_proxima"] = "Rio Claro" if a["tigre_rc"] <= a["tigre_jv"] else "Joinville"
        lin["frete_tigre_rs_t_pop"] = round(lin["km_tigre_pop"] * FRETE_RS_T_KM, 0)
        lin["frete_tigre_rs_t_gap"] = round(lin["km_tigre_gap"] * FRETE_RS_T_KM, 0) if lin["km_tigre_gap"] != "" else ""
        lin["vantagem_km_amanco_menos_tigre_pop"] = round(lin["km_amanco_pop"] - lin["km_tigre_pop"], 0)
        linhas.append(lin)
    with open(D / "p3_distancias_uf.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    print("frete R$/t.km linha reta:", round(FRETE_RS_T_KM, 3))
    for l in linhas:
        print(l)


if __name__ == "__main__":
    main()
