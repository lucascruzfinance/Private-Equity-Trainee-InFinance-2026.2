"""P1 (Fase 29) - organiza PNAD Continua (6731, 6735, 7192) por UF/ano e Censo 2022 (6803, 6805) por municipio,
a partir dos JSON da API do SIDRA ja baixados em dados/. Saidas: pnad_uf_ano.csv e censo22_municipios.csv."""
import csv, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

D = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
SIG = {"1": "BR", "3": "REG_SE", "4": "REG_S", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR", "42": "SC", "43": "RS"}


def series(fn):
    for var in json.load(open(D / fn, encoding="utf-8")):
        for res in var["resultados"]:
            cat = {c["id"]: list(c["categoria"].values())[0] for c in res["classificacoes"]}
            for s in res["series"]:
                for per, v in s["serie"].items():
                    yield var["id"], var["variavel"], cat, s["localidade"], per, v


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def pnad():
    out = []
    for fn, tema in [("pnad_6731_agua.json", "agua"), ("pnad_6735_esgoto.json", "esgoto"), ("pnad_7192_esgoto.json", "esgoto")]:
        for vid, vnome, cat, loc, per, v in series(fn):
            out.append([tema, fn.split("_")[1], vid, vnome, cat.get("825") or cat.get("11558"), SIG.get(loc["id"], loc["id"]), per, num(v)])
    with open(D / "pnad_uf_ano.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["tema", "tabela", "var_id", "variavel", "categoria", "uf", "ano", "valor"])
        w.writerows(out)
    return out


def censo():
    mun = {}
    for fn, tema in [("censo22_6805_esgoto_mun.json", "esg"), ("censo22_6803_agua_mun.json", "agua")]:
        for vid, vnome, cat, loc, per, v in series(fn):
            k = loc["id"]
            m = mun.setdefault(k, {"cod": k, "nome": loc["nome"]})
            c = list(cat.values())[0]
            m[f"{tema}|{c}"] = num(v)
    cols = sorted({c for m in mun.values() for c in m} - {"cod", "nome"})
    with open(D / "censo22_municipios.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["cod_ibge", "municipio", "uf"] + cols)
        for m in mun.values():
            w.writerow([m["cod"], m["nome"], SIG.get(m["cod"][:2], m["cod"][:2])] + [m.get(c) for c in cols])
    return mun, cols


if __name__ == "__main__":
    p = pnad()
    m, c = censo()
    print(len(p), "linhas PNAD;", len(m), "municipios;", c)
