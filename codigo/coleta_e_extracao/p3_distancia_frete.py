"""P3 (Fase 12) — distância rodoviária e frete das plantas de tubo até a demanda, por player e por região (F1.12, F2.16).

Insumos (todos lidos em memória, nada é baixado como arquivo):
  - Municípios com latitude/longitude e capital: github.com/kelvins/municipios-brasileiros (csv/municipios.csv), compilado do
    IBGE — confiabilidade MÉDIA (derivado; coordenadas das sedes municipais).
  - População por UF, Censo 2022: API SIDRA do IBGE, tabela 4709, variável 93 — ALTA.
  - Domicílios urbanos inadequados por região (FJP, ref. 2023): aba Setor_construcao_civil B6:B10 do Excel — ALTA.
  - Distância RODOVIÁRIA: OSRM (router.project-osrm.org, serviço "table", dados OpenStreetMap) — MÉDIA (malha OSM).
  - Frete por viagem = R$ 635 (carga e descarga) + R$ 6,71 por km (aba Logistica, coeficientes reconstruídos dentro da faixa
    da tabela ANTT) ÷ carga por carreta de tubo (5,4 / 6,75 / 8,1 t; tubo é oco).
Plantas (só as verificadas no repositório e no cadastro de CNPJ):
  Tigre — Joinville (SC), Rio Claro (SP), Escada (PE), Manaus (AM) [tubos]; Marechal Deodoro (AL) [composto, opção B do Unit
  Economics]. Krona — Joinville (SC), Marechal Deodoro (AL). Amanco Wavin — Sumaré (SP), Ipojuca/Suape (PE).
Demanda: as 27 capitais como ponto de cada UF; peso = população da UF (Censo 2022) ou inadequação (região da FJP repartida
pela população da UF dentro da região).
Saídas: 01_entregas/entrega_3/guidance/dados/distancia_frete.csv (pares planta × capital) e distancia_frete_resumo.csv (por player e região).
Uso: python p3_distancia_frete.py
"""
import csv
import io
import json
import os
import urllib.request

import openpyxl

UA = {"User-Agent": "PEP InFinance research (estudo academico)"}
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))  # raiz do repo (P2, 08/10/2026)
DADOS = os.path.join(str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists())), "01_entregas", "entrega_3", "guidance", "dados")
REGIAO = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
PLANTAS = [  # (player, rótulo, código IBGE do município)
    ("Tigre", "Joinville (SC)", 4209102), ("Tigre", "Rio Claro (SP)", 3543907), ("Tigre", "Escada (PE)", 2605202),
    ("Tigre", "Manaus (AM)", 1302603), ("Tigre — opção B", "Marechal Deodoro (AL)", 2704708),
    ("Krona", "Joinville (SC)", 4209102), ("Krona", "Marechal Deodoro (AL)", 2704708),
    ("Amanco Wavin", "Sumaré (SP)", 3552403), ("Amanco Wavin", "Ipojuca / Suape (PE)", 2607208)]
R_KM, R_VIAGEM, PRECO_T = 6.71, 635.0, 20037.0
CARGAS = (5.4, 6.75, 8.1)


def ler(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def main():
    mun = list(csv.DictReader(io.StringIO(ler(
        "https://raw.githubusercontent.com/kelvins/municipios-brasileiros/main/csv/municipios.csv").decode("utf-8"))))
    porcod = {int(m["codigo_ibge"]): m for m in mun}
    capitais = [m for m in mun if m["capital"] == "1"]
    pop = {}
    for x in json.loads(ler("https://apisidra.ibge.gov.br/values/t/4709/n3/all/v/93/p/2022"))[1:]:
        pop[x["D1C"]] = float(x["V"])
    wb = openpyxl.load_workbook(os.path.join(RAIZ, "Excel_Trainee_Tigre.xlsx"), data_only=True)
    ws = wb["Setor_construcao_civil"]
    inad = {ws.cell(r, 1).value: ws.cell(r, 2).value for r in range(6, 11)}
    pop_reg = {}
    for c in capitais:
        reg = REGIAO[str(c["codigo_uf"])[0]]
        pop_reg[reg] = pop_reg.get(reg, 0) + pop[str(c["codigo_uf"])]
    destinos = []
    for c in capitais:
        uf = str(c["codigo_uf"])
        reg = REGIAO[uf[0]]
        destinos.append({"capital": c["nome"], "uf_cod": uf, "regiao": reg, "lat": float(c["latitude"]), "lon": float(c["longitude"]),
                         "pop": pop[uf], "inad": inad[reg] * pop[uf] / pop_reg[reg]})
    orig = [(p, rot, float(porcod[cod]["latitude"]), float(porcod[cod]["longitude"])) for p, rot, cod in PLANTAS]
    coords = ";".join(f"{o[3]},{o[2]}" for o in orig) + ";" + ";".join(f"{d['lon']},{d['lat']}" for d in destinos)
    src = ";".join(str(i) for i in range(len(orig)))
    dst = ";".join(str(len(orig) + j) for j in range(len(destinos)))
    tab = json.loads(ler(f"https://router.project-osrm.org/table/v1/driving/{coords}?sources={src}&destinations={dst}"
                         "&annotations=distance,duration"))
    assert tab.get("code") == "Ok", tab.get("code")
    pares = []
    for i, (p, rot, _, _) in enumerate(orig):
        for j, d in enumerate(destinos):
            km = tab["distances"][i][j] / 1000
            fr = [(R_VIAGEM + R_KM * km) / c for c in CARGAS]
            pares.append([p, rot, d["capital"], d["regiao"], round(km, 1), round(tab["durations"][i][j] / 3600, 1),
                          round(fr[1], 0), round(fr[1] / PRECO_T, 4), round(d["pop"]), round(d["inad"], 4)])
    with open(os.path.join(DADOS, "distancia_frete.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["player", "planta", "capital", "regiao", "km_rodoviario", "horas", "frete_R$_por_t_carga_6,75t",
                    "frete_pct_do_preco", "populacao_uf_2022", "inadequacao_mi_uf_est"])
        w.writerows(pares)
    # resumo: para cada player, a planta MAIS PERTO de cada capital; média ponderada por região e Brasil
    resumo = []
    for player in ("Tigre", "Krona", "Amanco Wavin", "Tigre + opção B"):
        plantas = [o for o in orig if o[0] == player or (player == "Tigre + opção B" and o[0].startswith("Tigre"))]
        idx = [orig.index(o) for o in plantas]
        for reg in ("Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste", "Brasil"):
            ds = [(j, d) for j, d in enumerate(destinos) if reg == "Brasil" or d["regiao"] == reg]
            for peso in ("pop", "inad"):
                tot = sum(d[peso] for _, d in ds)
                km = sum(min(tab["distances"][i][j] for i in idx) / 1000 * d[peso] for j, d in ds) / tot
                fr = (R_VIAGEM + R_KM * km) / CARGAS[1]
                resumo.append([player, reg, peso, round(km, 0), round(fr, 0), round(fr / PRECO_T, 4)])
    with open(os.path.join(DADOS, "distancia_frete_resumo.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["player", "regiao", "peso", "km_medio_ate_a_planta_mais_proxima", "frete_R$_por_t", "frete_pct_do_preco"])
        w.writerows(resumo)
    for l in resumo:
        if l[2] == "inad":
            print(l)


if __name__ == "__main__":
    main()
