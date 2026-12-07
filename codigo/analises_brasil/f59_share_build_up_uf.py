# -*- coding: utf-8 -*-
"""F59 (22/10/2026) — share da Tigre na autoconstrução e na irrigação por cadeias de proxies, e o build-up da receita Brasil por driver,
por UF e por ano, com o repasse de preço.

Ideia: a receita da Tigre por driver e região continua a da Tese Brasil (Teses_Brasil do Excel do grupo, F57; VPL não muda). O que este
script acrescenta é (1) o share medido sem usar o share como premissa (três cadeias por driver), (2) o mercado por região e por UF
dimensionado com esse share, (3) a abertura por UF da receita da Tigre com uma chave de demanda × um fator de frete (gravidade calibrada
na elasticidade-preço da própria Tigre) e (4) o repasse de preço: preço da Tigre pelo IPCA contra o ritmo de 2023-25, com o efeito no
share. Tudo é [est].

Saídas: aba `Build_Up_UF` no Excel do grupo (COM, f53_aplica_com.ps1 -Depois Teses_Brasil), f59_resultado.json, CSV longo por
driver × UF × ano e o CSV das distâncias. Colunas da aba: B rótulo, C 2025A, D a K 2026E-2033E, L nota.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
GRUPO = Path("modelo_do_grupo_versao_de_trabalho.xlsx")  # versão de trabalho do modelo (não publicada)
D59 = RAIZ / "teses_finais" / "Brasil" / "dados" / "build_up" / "f59"
INS = D59 / "insumos"
OPS = RAIZ / "codigo" / "analises_brasil" / "f59_ops"
OPS.mkdir(exist_ok=True)
F52UF = RAIZ / "teses_finais/Brasil/dados/autoconstrucao/f52/f52_uf.csv"
F54UF = RAIZ / "teses_finais/Brasil/dados/irrigacao/f54/f54_uf.csv"
SINISA = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados/sinisa_uf_longo.csv"
OSRM = RAIZ / "01_entregas/entrega_3/guidance/dados/distancia_frete.csv"
TB = json.loads((RAIZ / "codigo/analises_brasil/f57_ops/teses_brasil_v2.json").read_text(encoding="utf-8"))["nomes"]
N53 = json.loads((RAIZ / "codigo/analises_brasil/f53_ops/tese_autoconstrucao_grupo.json").read_text(encoding="utf-8"))["nomes"]
N55 = json.loads((RAIZ / "codigo/analises_brasil/f55_ops/tese_irrigacao_grupo.json").read_text(encoding="utf-8"))["nomes"]
NF = json.loads((RAIZ / "codigo/analises_brasil/f60_ops/tese_brasil_final_grupo.json").read_text(encoding="utf-8"))["nomes"]
FS = lambda c: f"Tese_Brasil_Final!{c}{NF['sem']}/Teses_Brasil!{c}{TB['ts']}"
FC = lambda c: f"Tese_Brasil_Final!{c}{NF['com']}/Teses_Brasil!{c}{TB['tc']}"

ANOS = list(range(2025, 2034))
YC = list("CDEFGHIJK")                     # 2025A..2033E nesta aba e na Teses_Brasil
SRC = {c: chr(ord(c) - 1) for c in YC[1:]}  # 2026E..2033E nas abas das teses (2026 = C)
REG = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]
DRV = ["Autoconstrução", "Incorporadoras", "Saneamento", "Irrigação"]
CUR = {"Autoconstrução": "au", "Incorporadoras": "in", "Saneamento": "sa", "Irrigação": "ir"}
SSE_UF = {"SP": 23, "RJ": 24, "MG": 25, "ES": 26, "PR": 27, "SC": 28, "RS": 29}   # Tese_Brasil1, investimento por UF

# ------------------------------------------------------------------ premissas (valor, fonte)
A = {
    "rb24": (2946.926, "receita do segmento Brasil 2024 [R$ mi], Modelo!F18 do grupo (DFP 2025, nota de segmentos)"),
    "vc24": (285.165, "volume consolidado 2024 [kt], RA DFP 2024 p.5 (KPIs!E9 do repo)"),
    "ibpvc_con": (807.0, "PVC na construção civil 2024 [kt de resina], IBPVC indicadores 2024 p.16 (Setor_demanda!C6 do repo)"),
    "ibpvc_tc": (0.686, "tubos e conexões na construção civil, IBPVC release FEICON 2025 (Setor_demanda!B32)"),
    "ibpvc_inf": (133.0, "PVC na infraestrutura (majoritariamente saneamento) 2024 [kt], IBPVC p.16 (Setor_demanda!C7)"),
    "ibpvc_agr": (67.0, "PVC no agropecuário 2024 [kt], IBPVC p.16 (Setor_demanda!C8)"),
    "r_con": (0.85, "teor de resina no composto da construção (água, esgoto e conexões) [premissa; faixa 0,75 a 0,93]"),
    "r_pre": (0.93, "teor de resina no tubo de pressão: 100 phr de resina + até 5 phr de CaCO3 + ~2 phr de aditivos (PPI TR-2, via USPTO 7915366)"),
    "canal": (0.497 + 0.304, "varejo + atacado na demanda final doméstica de materiais (ABRAMAT, Perfil da Cadeia 2025; Setor_demanda!C42:C43)"),
    "ibge": (10700.0, "receita líquida da indústria de tubos e conexões de plástico 2024 [R$ mi], IBGE (Setor_demanda!B64; localizador [A PRODUZIR])"),
    "p_tigre_pub": (21.99, "mediana da Tigre, tubo soldável 25 mm × 6 m em compras públicas [R$/tubo] (Mercado_geografia!D5)"),
    "p_todas_pub": (18.60, "mediana de todas as marcas, mesmo item (Mercado_geografia!D14)"),
    "pmc25": (-0.0004, "varejo de materiais em volume 2025 contra 2024, média das UF ponderada pelo pool POF (f52_regiao.csv; PMC SIDRA 8757)"),
    "s_au_tese": (None, "share médio da tese de autoconstrução (Tese_Autoconstrucao!E24: 35% no SE, S e NE; 20% no N e CO)"),
    "s_ir_tese": (None, "share da tese de irrigação (Tese_Irrigacao!C7)"),
    "carga": (6.75, "carga por carreta de tubo [t] (p3_distancia_frete.py; Mercado_geografia B)"),
    "r_km": (6.71, "frete por km [R$] (Logistica!B6, faixa ANTT)"),
    "r_viagem": (635.0, "carga e descarga por viagem [R$] (Logistica!B7)"),
    "san_rest": ({"Nordeste": 333.0, "Centro-Oeste": 170.0, "Norte": 74.0},
                 "mercado de tubo de saneamento 2024 [R$ mi] = investimento SINISA × 7,46% (06_regioes_N_NE_CO.md §2)"),
}
PLANTAS = {   # (cidade, UF) → coordenadas do arquivo do IBGE compilado (kelvins); só tubos e conexões
    "Tigre": [("Joinville", "SC"), ("Rio Claro", "SP"), ("Escada", "PE"), ("Manaus", "AM")],
    "Concorrente": [("Joinville", "SC"), ("Marechal Deodoro", "AL"), ("Aparecida de Goiânia", "GO"),          # Krona
                    ("Sumaré", "SP"), ("Ipojuca", "PE"), ("Anápolis", "GO"), ("Ribeirão das Neves", "MG"),    # Amanco Wavin
                    ("São José dos Campos", "SP"),
                    ("Camaçari", "BA"), ("Cabo de Santo Agostinho", "PE"), ("Pacajus", "CE")],               # Fortlev
}
UF_COD = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE",
          27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES", 33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}


def geod(lat1, lon1, lat2, lon2):
    """Distância de grande círculo [km] (esfera de 6.371 km)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return 6371.0 * math.acos(max(-1.0, min(1.0, c)))


# ------------------------------------------------------------------ 1. distâncias por UF (média ponderada pela população dos municípios)
def distancias():
    mun = pd.read_csv(INS / "municipios_coordenadas_kelvins.csv")
    pop = json.loads((INS / "sidra4709_pop_municipio_2022.json").read_text(encoding="utf-8"))[1:]
    pop = pd.DataFrame({"codigo_ibge": [int(x["D1C"]) for x in pop], "pop": [float(x["V"]) for x in pop]})
    mun = mun.merge(pop, on="codigo_ibge", how="left")
    mun["uf"] = mun["codigo_uf"].map(UF_COD)
    def coord(cidade, uf):
        x = mun[(mun["nome"] == cidade) & (mun["uf"] == uf)]
        assert len(x) == 1, (cidade, uf, len(x))
        return float(x["latitude"].iloc[0]), float(x["longitude"].iloc[0])
    pl = {k: [coord(*c) for c in v] for k, v in PLANTAS.items()}
    # fator rodoviário: km do OSRM ÷ grande círculo, nos pares Tigre × capital do arquivo da F12
    cap = mun[mun["capital"] == 1].set_index("nome")
    osrm = pd.read_csv(OSRM, sep=";")
    nome_pl = {"Joinville (SC)": ("Joinville", "SC"), "Rio Claro (SP)": ("Rio Claro", "SP"), "Escada (PE)": ("Escada", "PE"), "Manaus (AM)": ("Manaus", "AM")}
    razoes = []
    for _, r in osrm[osrm["player"] == "Tigre"].iterrows():
        if r["planta"] not in nome_pl or r["capital"] not in cap.index:
            continue
        la, lo = coord(*nome_pl[r["planta"]])
        g = geod(la, lo, cap.loc[r["capital"], "latitude"], cap.loc[r["capital"], "longitude"])
        if g > 50:
            razoes.append(r["km_rodoviario"] / g)
    fator = float(np.median(razoes))
    mun = mun.dropna(subset=["pop"])
    for k, pts in pl.items():
        mun[f"km_{k}"] = [min(geod(a, b, p[0], p[1]) for p in pts) * fator for a, b in zip(mun["latitude"], mun["longitude"])]
    uf = mun.groupby("uf").apply(lambda d: pd.Series({
        "pop": d["pop"].sum(),
        "km_tigre": np.average(d["km_Tigre"], weights=d["pop"]),
        "km_conc": np.average(d["km_Concorrente"], weights=d["pop"])}), include_groups=False).reset_index()
    return uf, fator, len(razoes)


# ------------------------------------------------------------------ 2. leitura do Excel do grupo
def le_grupo():
    wb = openpyxl.load_workbook(GRUPO, read_only=True, data_only=True)
    t, au, ir, bu, t1 = wb["Teses_Brasil"], wb["Tese_Autoconstrucao"], wb["Tese_Irrigacao"], wb["Build_Up_Receita"], wb["Tese_Brasil1"]
    v = lambda ws, a: ws[a.replace("$", "")].value
    g = {"ipca25": wb["Macro"]["G6"].value, "rb24_grupo": wb["Modelo"]["F18"].value / 1000}
    for k in ["rec25", "mix_auto", "mix_inc", "mix_san", "mix_irr", "vbr22", "vc22", "vc25", "inc_sse", "inc_se", "share_inc", "g_resto",
              "san_sse", "inv25", "p_pred", "p_san", "p_irr", "mp_t", "dvv", "p_hist", "eus", "vbr25"]:
        g[k] = v(t, TB[k])
    g["idx"] = np.array([t[f"{c}{TB['idx']}"].value for c in YC], dtype=float)
    for d in DRV:
        for k in REG:
            for s, pre in (("sem", "s_"), ("com", "c_")):
                g[f"{d}|{k}|{s}"] = np.array([t[f"{c}{TB[f'{pre}{d}_{k}']}"].value for c in YC], dtype=float)
        g[f"{d}|tc"] = np.array([t[f"{c}{TB[f'tc_{d}']}"].value for c in YC], dtype=float)
    # F60 (22/10/2026): a receita da Tigre por mercado e região é a da Teses_Brasil reescalada para a receita final (Tese_Brasil_Final)
    fin = wb["Tese_Brasil_Final"]
    ts = np.array([t[f"{c}{TB['ts']}"].value for c in YC], dtype=float)
    tc = np.array([t[f"{c}{TB['tc']}"].value for c in YC], dtype=float)
    f_sem = np.array([fin[f"{c}{NF['sem']}"].value for c in YC], dtype=float) / ts
    f_com = np.array([fin[f"{c}{NF['com']}"].value for c in YC], dtype=float) / tc
    g["f_sem"], g["f_com"] = f_sem, f_com
    for d in DRV:
        g[f"{d}|tc"] = g[f"{d}|tc"] * f_com
        for k in REG:
            g[f"raw|{d}|{k}|sem"] = g[f"{d}|{k}|sem"].copy()       # o mercado usa a receita da F57 (não depende do início das decisões)
            g[f"{d}|{k}|sem"] = g[f"{d}|{k}|sem"] * f_sem
            g[f"{d}|{k}|com"] = g[f"{d}|{k}|com"] * f_com
    for k in REG:
        g[f"au_m|{k}"] = np.array([au[f"G{N53[f'r_{k}']}"].value] + [au[f"{SRC[c]}{N53[f'm_{k}']}"].value for c in YC[1:]], dtype=float)
        g[f"ir_m|{k}"] = np.array([ir[f"F{N55[f'r_{k}']}"].value] + [ir[f"{SRC[c]}{N55[f'm_{k}']}"].value for c in YC[1:]], dtype=float)
    g["s_au_tese"] = au["E24"].value
    g["s_ir_tese"] = v(ir, N55["s0"])
    lin = lambda ws, r: np.array([ws[f"{SRC[c]}{r}"].value for c in YC[1:]], dtype=float)
    g["bu_idx"], g["bu_inv"], g["bu_msan"], g["bu_minc"] = lin(bu, 32), lin(bu, 33), lin(bu, 34), lin(bu, 42)
    g["inv_uf"] = {u: lin(t1, r) for u, r in SSE_UF.items()}
    return g


# ------------------------------------------------------------------ 3. share por cadeias de proxies (2024) e passagem para 2025
def share(g):
    P = {k: v[0] for k, v in A.items()}
    s = {}
    vbr24 = P["vc24"] * g["vbr22"] / g["vc22"]
    pbr24, pbr25 = P["rb24"] / vbr24, g["rec25"] / g["vbr25"]
    p25 = {"Autoconstrução": g["p_pred"], "Incorporadoras": g["p_pred"], "Saneamento": g["p_san"], "Irrigação": g["p_irr"]}
    mix = {"Autoconstrução": g["mix_auto"], "Incorporadoras": g["mix_inc"], "Saneamento": g["mix_san"], "Irrigação": g["mix_irr"]}
    p24 = {d: p25[d] * pbr24 / pbr25 for d in DRV}
    kt24 = {d: P["rb24"] * mix[d] / p24[d] for d in DRV}
    ktp = {"con": P["ibpvc_con"] * P["ibpvc_tc"] / P["r_con"], "inf": P["ibpvc_inf"] / P["r_pre"], "agr": P["ibpvc_agr"] / P["r_pre"]}
    val = {"con": ktp["con"] * g["p_pred"], "inf": ktp["inf"] * g["p_san"], "agr": ktp["agr"] * g["p_irr"]}
    w = {k: x / sum(val.values()) for k, x in val.items()}
    prem = P["p_tigre_pub"] / P["p_todas_pub"]
    rec24 = {d: P["rb24"] * mix[d] for d in DRV}
    s["A1"] = rec24["Autoconstrução"] / (P["ibge"] * w["con"] * P["canal"])
    s["A2"] = kt24["Autoconstrução"] / (ktp["con"] * P["canal"]) * prem
    s["A2_vol"] = kt24["Autoconstrução"] / (ktp["con"] * P["canal"])
    s["A3"] = g["s_au_tese"]
    s["I1"] = rec24["Irrigação"] / (P["ibge"] * w["agr"])
    s["I2"] = kt24["Irrigação"] / ktp["agr"] * prem
    s["I2_vol"] = kt24["Irrigação"] / ktp["agr"]
    s["I3"] = g["s_ir_tese"]
    s["X_inc1"] = rec24["Incorporadoras"] / (P["ibge"] * w["con"] * (1 - P["canal"]))
    s["X_inc2"] = kt24["Incorporadoras"] / (ktp["con"] * (1 - P["canal"])) * prem
    s["X_san1"] = rec24["Saneamento"] / (P["ibge"] * w["inf"])
    s["X_san2"] = kt24["Saneamento"] / ktp["inf"] * prem
    s["tot_val"] = P["rb24"] / P["ibge"]
    s["tot_vol"] = sum(kt24.values()) * 1.0 / sum(ktp.values())
    # FECHAMENTO (método escolhido): o mercado total é o da indústria; incorporadoras, saneamento e irrigação são medidos por fora
    # (VGV × tubo, investimento × 7,46% de PVC, IBPVC); o balcão é o resto. Assim a média ponderada dos quatro shares é o share total.
    # As cadeias de valor por toneladas (A1, I1) repartem a indústria pelo preço da própria Tigre e põem só R$ 0,9 bi no saneamento,
    # contra R$ 2,8 bi pelo investimento: ficam como registro, não entram no central.
    om = mercados_outros(g)
    s["m_inc25"] = sum(om[("Incorporadoras", k)][0] for k in REG)
    s["m_san25"] = sum(om[("Saneamento", k)][0] for k in REG)
    s["m_irr25"] = sum(om[("Irrigação", k)][0] for k in REG)
    s["T25"] = P["ibge"] * (1 + g["ipca25"]) * (1 + P["pmc25"])          # indústria 2025: 2024 × IPCA × volume do varejo
    s["T25_alt"] = g["rec25"] / s["tot_val"]                             # alternativa: share total da Tigre igual ao de 2024
    rb_au25 = g["rec25"] * g["mix_auto"]
    s["m_au25"] = s["T25"] - s["m_inc25"] - s["m_san25"] - s["m_irr25"]
    s["au25"] = rb_au25 / s["m_au25"]
    s["au25_alt"] = rb_au25 / (s["T25_alt"] - s["m_inc25"] - s["m_san25"] - s["m_irr25"])
    s["tot25"] = g["rec25"] / s["T25"]
    # faixa: irrigação pela cadeia de volume de 2025 (mercado maior) e saneamento ±20%
    p_irr_mkt = g["p_irr"] / prem
    s["m_irr25_vol"] = ktp["agr"] * p_irr_mkt
    s["au_lo"] = rb_au25 / (s["T25_alt"] - s["m_inc25"] - s["m_san25"] * 0.8 - s["m_irr25"])
    s["au_hi"] = rb_au25 / (s["T25"] - s["m_inc25"] - s["m_san25"] * 1.2 - s["m_irr25_vol"])
    # irrigação: a cadeia de volume de 2025 confirma a tese (Tigre 11,7 kt ÷ 72 kt × prêmio)
    s["I2_25"] = (g["rec25"] * g["mix_irr"] / g["p_irr"]) / ktp["agr"] * prem
    s["ir25"] = g["s_ir_tese"]
    s["k_au"] = s["au25"] / g["s_au_tese"]
    s["k_ir"] = 1.0
    # volume do balcão implícito: a Tigre vende 79 kt no balcão; o share em valor implica um prêmio sobre a média (alerta de coerência)
    kt_au25 = rb_au25 / g["p_pred"]
    s["prem_impl_au"] = s["au25"] / (kt_au25 / (ktp["con"] * P["canal"]))
    s["au24"], s["ir24"] = s["A1"], s["I2"]
    s.update(vbr24=vbr24, pbr24=pbr24, pbr25=pbr25, p24=p24, kt24=kt24, ktp=ktp, w=w, prem=prem, rec24=rec24)
    return s


def mercados_outros(g):
    """Mercado por região e ano (2025-2033) de incorporadoras, saneamento e irrigação (o da tese, k = 1)."""
    P = {k: v[0] for k, v in A.items()}
    idx = g["idx"]
    mk = {}
    for k in REG:
        mk[("Irrigação", k)] = g[f"ir_m|{k}"]
    inc25_sse = g["rec25"] * g["mix_inc"] * g["inc_sse"] / g["share_inc"]
    m_sse = np.concatenate([[inc25_sse], g["bu_minc"] * g["bu_idx"]])
    mk[("Incorporadoras", "Sudeste")] = m_sse * g["inc_se"]
    mk[("Incorporadoras", "Sul")] = m_sse * (1 - g["inc_se"])
    for k in ["Nordeste", "Centro-Oeste", "Norte"]:
        mk[("Incorporadoras", k)] = g[f"raw|Incorporadoras|{k}|sem"] / g["share_inc"]
    inv_se = sum(g["inv_uf"][x] for x in ["SP", "RJ", "MG", "ES"])
    inv_s = sum(g["inv_uf"][x] for x in ["PR", "SC", "RS"])
    w_se = inv_se / (inv_se + inv_s)
    w_se = np.concatenate([[w_se[0]], w_se])
    msan = np.concatenate([[g["inv25"] * g["bu_msan"][0] / g["bu_inv"][0]], g["bu_msan"] * g["bu_idx"]])
    mk[("Saneamento", "Sudeste")] = msan * w_se
    mk[("Saneamento", "Sul")] = msan * (1 - w_se)
    cresc = np.cumprod([(1 + g["g_resto"]) * (1 + x) for x in [g["ipca25"]] + list(idx[1:] / idx[:-1] - 1)])
    for k, m24 in P["san_rest"].items():
        mk[("Saneamento", k)] = m24 * cresc
    return mk


# ------------------------------------------------------------------ 4. chaves por UF e fator de frete
def chaves(dist, g):
    f52 = pd.read_csv(F52UF)
    f54 = pd.read_csv(F54UF)
    si = pd.read_csv(SINISA)
    si["valor"] = pd.to_numeric(si["valor"], errors="coerce")
    inv24 = si[(si["ano"] == 2024) & si["codigo"].isin(["GFI2024", "GFI2124"])].groupby("uf")["valor"].sum() / 1e9
    u = f52[["uf", "regiao", "pool_pof_rs_mi", "poder_compra_idx", "deficit_total_2024_n"]].merge(
        f54[["uf", "area_tubo_eq", "cred_2024", "cred_2025"]], on="uf", how="left")
    u = u.merge(dist, on="uf", how="left")
    u["inv_san24"] = u["uf"].map(inv24).fillna(0.0)
    sh = lambda col: u[col] / u[col].sum()
    u["k_au"] = (sh("pool_pof_rs_mi") + sh("poder_compra_idx")) / 2                       # chave da F52 (média POF × poder de compra)
    u["k_in"] = (sh("deficit_total_2024_n") + sh("poder_compra_idx")) / 2                 # MCMV (déficit) e SBPE (renda) [proxy da proxy]
    u["cred"] = u["cred_2024"].fillna(0) + u["cred_2025"].fillna(0)
    u["k_ir"] = (sh("area_tubo_eq") + sh("cred")) / 2                                     # chave da F54 (área de tubo × crédito)
    u["k_sa"] = sh("inv_san24")                                                           # SINISA 2024 (fora do S e SE)
    P = {k: v[0] for k, v in A.items()}
    u["frete_t"] = (P["r_km"] * u["km_tigre"] + P["r_viagem"]) / P["carga"]
    u["frete_c"] = (P["r_km"] * u["km_conc"] + P["r_viagem"]) / P["carga"]
    preco = {"au": g["p_pred"], "in": g["p_pred"], "sa": g["p_san"], "ir": g["p_irr"]}
    for c, p in preco.items():
        u[f"f_{c}"] = (1 + (u["frete_t"] - u["frete_c"]) / (p * 1000)) ** g["eus"]       # fator de share pelo frete relativo
        u[f"fr_{c}"] = u["frete_t"] / (p * 1000)                                          # frete da Tigre em % do preço
    ordem = {k: i for i, k in enumerate(REG)}
    u = u.sort_values(["regiao", "uf"], key=lambda s: s.map(ordem) if s.name == "regiao" else s).reset_index(drop=True)
    return u


# ------------------------------------------------------------------ 5. build-up por UF
def build(g, s, u):
    out = {"reg": {}, "uf": {}}
    idx = g["idx"]
    P = {k: v[0] for k, v in A.items()}
    # mercado por região e ano
    mk = mercados_outros(g)
    for k in REG:
        mk[("Autoconstrução", k)] = g[f"au_m|{k}"] / s["k_au"]
        mk[("Irrigação", k)] = g[f"ir_m|{k}"] / s["k_ir"]
    for d in DRV:
        for k in REG:
            out["reg"][(d, k)] = {"mercado": mk[(d, k)], "sem": g[f"{d}|{k}|sem"], "com": g[f"{d}|{k}|com"],
                                  "share_sem": g[f"{d}|{k}|sem"] / mk[(d, k)], "share_com": g[f"{d}|{k}|com"] / mk[(d, k)]}
    # chaves por ano (saneamento no S e SE muda com o investimento de cada UF)
    key = {}
    for d in DRV:
        c = CUR[d]
        base = np.repeat(u[f"k_{c}"].values[:, None], 9, axis=1)
        if d == "Saneamento":
            for i, uf in enumerate(u["uf"]):
                if uf in SSE_UF:
                    inv = g["inv_uf"][uf]
                    base[i, :] = np.concatenate([[inv[0]], inv])
        key[d] = base
    preco = {"Autoconstrução": g["p_pred"], "Incorporadoras": g["p_pred"], "Saneamento": g["p_san"], "Irrigação": g["p_irr"]}
    for d in DRV:
        c = CUR[d]
        peso = key[d] * u[f"f_{c}"].values[:, None]
        for i, row in u.iterrows():
            k = row["regiao"]
            sel = (u["regiao"] == k).values
            wk = key[d][i] / key[d][sel].sum(axis=0)
            wp = peso[i] / peso[sel].sum(axis=0)
            R = out["reg"][(d, k)]
            m = R["mercado"] * wk
            sem, com = R["sem"] * wp, R["com"] * wp
            out["uf"][(d, row["uf"])] = {"regiao": k, "chave": key[d][i] / key[d][sel].sum(axis=0), "peso": wp, "mercado": m, "sem": sem,
                                         "com": com, "share_sem": np.divide(sem, m, out=np.zeros(9), where=m > 0), "share_com": np.divide(com, m, out=np.zeros(9), where=m > 0),
                                         "vol_com": com / (preco[d] * idx),
                                         "fator_frete": float(row[f"f_{c}"]), "frete_pct": float(row[f"fr_{c}"]),
                                         "contrib": 1 - g["mp_t"] / preco[d] - g["dvv"] - float(row[f"fr_{c}"])}
    # repasse de preço por driver: IPCA (a decisão) contra o ritmo de 2023-25, com a elasticidade de longo prazo
    ih = np.array([(1 + g["p_hist"]) ** (a - 2025) for a in ANOS]) / idx - 1
    vf = np.maximum(1 + g["eus"] * ih, 0)
    out["repasse"] = {"exc": ih, "vf": vf}
    for d in DRV:
        com = g[f"{d}|tc"]
        merc = sum(out["reg"][(d, k)]["mercado"] for k in REG)
        out["repasse"][d] = {"com": com, "alt": com * (1 + ih) * vf, "share_com": com / merc, "share_alt": com * (1 + ih) * vf / merc,
                             "vol_com": com / (preco[d] * idx), "vol_alt": com * vf / (preco[d] * idx), "mercado": merc}
    out["preco"] = preco
    return out


# ------------------------------------------------------------------ 6. operações da aba (fórmulas)
M1 = r"#,##0.0;\-#,##0.0;\-"
M0 = r"#,##0;\-#,##0;\-"
P1 = "0.0%"
N3 = "0.000"


class Aba:
    def __init__(self):
        self.ops, self.r, self.nomes = [], 1, {}

    def put(self, a, v=None, f=None, fmt=None, b=False, hdr=False, inp=False):
        o = {"a": a}
        if f is not None:
            o["f"] = f
        elif v is not None:
            o["v"] = v
        if fmt:
            o["fmt"] = fmt
        if b:
            o["b"] = True
        if hdr:
            o["hdr"] = True
        if inp:
            o["inp"] = True
        self.ops.append(o)

    def header(self, titulo, anos=True, nota="Fonte / conta"):
        self.r += 1
        self.put(f"B{self.r}", titulo, b=True, hdr=True)
        if anos:
            for c, a in zip(YC, ANOS):
                self.put(f"{c}{self.r}", f"{a}{'A' if a == 2025 else 'E'}", b=True, hdr=True)
        else:
            self.put(f"C{self.r}", "Valor", b=True, hdr=True)
        self.put(f"L{self.r}", nota, b=True, hdr=True)
        self.r += 1

    def prem(self, nome, rot, v, fmt, fonte, inp=True):
        self.put(f"B{self.r}", rot)
        if isinstance(v, str) and v.startswith("="):
            self.put(f"C{self.r}", f=v, fmt=fmt)
        else:
            self.put(f"C{self.r}", v, fmt=fmt, inp=inp)
        self.put(f"L{self.r}", fonte)
        self.nomes[nome] = f"$C${self.r}"
        self.r += 1

    def linha(self, nome, rot, forms, fmt, nota="", b=False):
        self.put(f"B{self.r}", rot, b=b)
        for c, f in zip(YC, forms):
            if isinstance(f, str) and f.startswith("="):
                self.put(f"{c}{self.r}", f=f, fmt=fmt)
            else:
                self.put(f"{c}{self.r}", f, fmt=fmt, inp=True)
        if nota:
            self.put(f"L{self.r}", nota)
        self.nomes[nome] = self.r
        self.r += 1
        return self.r - 1


def monta(g, s, u, res, fator_rod, n_rod):
    S = Aba()
    T = lambda k: f"Teses_Brasil!{TB[k]}"
    S.put("B1", "Build_Up_UF — share da Tigre por cadeias de proxies e build-up da receita Brasil por driver, UF e ano, com o repasse de preço (F59) · "
          "R$ mi nominais · [est]", b=True)
    S.r = 2
    # ---- bloco 1: share
    S.header("1 · Insumos do share: IBPVC, IBGE, compras públicas e a irrigação pela cadeia de volume [est]", anos=False)
    for k in ["rb24", "vc24", "ibpvc_con", "ibpvc_tc", "ibpvc_inf", "ibpvc_agr", "r_con", "r_pre", "canal", "ibge", "p_tigre_pub", "p_todas_pub", "pmc25"]:
        v, fonte = A[k]
        fmt = P1 if k in ("ibpvc_tc", "canal", "pmc25") else (N3 if k.startswith("r_") else M1)
        if k == "rb24":
            S.prem(k, "Receita do segmento Brasil 2024 [R$ mi]", "=Modelo!F18/1000", M1, A[k][1])
            continue
        rot = {"vc24": "Volume consolidado 2024 [kt]", "ibpvc_con": "PVC na construção civil 2024 [kt de resina]", "ibpvc_tc": "Tubos e conexões na construção",
               "ibpvc_inf": "PVC na infraestrutura 2024 [kt]", "ibpvc_agr": "PVC no agropecuário 2024 [kt]", "r_con": "Teor de resina, construção [premissa]",
               "r_pre": "Teor de resina, tubo de pressão", "canal": "Varejo + atacado na demanda final de materiais", "ibge": "Indústria de tubos e conexões de plástico 2024 [R$ mi]",
               "p_tigre_pub": "Tigre em compras públicas [R$ por tubo]", "p_todas_pub": "Todas as marcas em compras públicas [R$ por tubo]",
               "pmc25": "Varejo de materiais em volume 2025 contra 2024"}[k]
        S.prem(k, rot, v, fmt, fonte)
    N = S.nomes
    S.prem("vbr24", "Volume Brasil 2024 [kt] = consolidado × participação do Brasil em 2022", f"={N['vc24']}*{T('vbr22')}/{T('vc22')}", M1, "Teses_Brasil C13:C14", inp=False)
    S.prem("pbr24", "Preço médio Brasil 2024 [R$ mil/t]", f"={N['rb24']}/{N['vbr24']}", "0.00", "", inp=False)
    S.prem("pbr25", "Preço médio Brasil 2025 [R$ mil/t]", f"={T('rec25')}/{T('vbr25')}", "0.00", "", inp=False)
    S.prem("prem", "Prêmio da Tigre sobre a média das marcas (compras públicas)", f"={N['p_tigre_pub']}/{N['p_todas_pub']}", "0.000", "o único prêmio medido contra todas as marcas; o online contra a Krona (37% a 53%) é teto", inp=False)
    S.prem("kcon", "Mercado de tubos da construção [kt de produto]", f"={N['ibpvc_con']}*{N['ibpvc_tc']}/{N['r_con']}", M1, "resina ÷ teor de resina", inp=False)
    S.prem("kinf", "Mercado de tubos da infraestrutura [kt de produto]", f"={N['ibpvc_inf']}/{N['r_pre']}", M1, "", inp=False)
    S.prem("kagr", "Mercado de tubos do agro [kt de produto]", f"={N['ibpvc_agr']}/{N['r_pre']}", M1, "", inp=False)
    den = f"({N['kcon']}*{T('p_pred')}+{N['kinf']}*{T('p_san')}+{N['kagr']}*{T('p_irr')})"
    kt = lambda mix, p: f"{N['rb24']}*{T(mix)}/({T(p)}*{N['pbr24']}/{N['pbr25']})"
    S.prem("kt_au", "Volume da Tigre no balcão 2024 [kt]", "=" + kt("mix_auto", "p_pred"), M1, "receita × mix ÷ preço do driver em 2024", inp=False)
    S.prem("kt_ir", "Volume da Tigre na irrigação 2024 [kt]", "=" + kt("mix_irr", "p_irr"), M1, "", inp=False)
    S.prem("tval", "Tigre no total da indústria em 2024, em valor", f"={N['rb24']}/{N['ibge']}", P1, "o share total que os quatro drivers têm de fechar", inp=False)
    S.prem("tvol", "Tigre no total em 2024, em volume (kt de produto)", f"={N['vbr24']}/({N['kcon']}+{N['kinf']}+{N['kagr']})", P1, "valor ÷ volume = prêmio de preço e de mix", inp=False)
    S.prem("A3", "Autoconstrução, premissa da tese (35% no SE, S e NE; 20% no N e CO)", "=Tese_Autoconstrucao!E24", P1, "F53", inp=False)
    S.prem("k_au", "Fator da autoconstrução: share pelo fechamento ÷ share da tese (bloco 6)", "=0", N3, "o mercado da tese ÷ este fator", inp=False)
    S.prem("I3", "Irrigação, premissa da tese", "=Tese_Irrigacao!C7", P1, "F55", inp=False)
    S.prem("I2", "Irrigação, cadeia de volume 2024: kt da Tigre ÷ kt do agro × prêmio", f"={N['kt_ir']}/{N['kagr']}*{N['prem']}", P1, "IBPVC → PPI → compras públicas", inp=False)
    S.prem("I2_25", "Irrigação, cadeia de volume 2025", f"={T('rec25')}*{T('mix_irr')}/{T('p_irr')}/{N['kagr']}*{N['prem']}", P1, "a faixa 19% a 22% contém os 20,8% da tese", inp=False)
    S.prem("k_ir", "Fator da irrigação (a tese fica: 20,8% está dentro da cadeia de volume)", 1.0, N3, "decisão F59")
    # ---- bloco 2: parâmetros do frete e da elasticidade
    S.header("2 · Frete e gravidade", anos=False)
    S.prem("r_km", "Frete por km [R$]", A["r_km"][0], "0.00", A["r_km"][1])
    S.prem("r_viagem", "Carga e descarga por viagem [R$]", A["r_viagem"][0], M0, A["r_viagem"][1])
    S.prem("carga", "Carga por carreta [t]", A["carga"][0], "0.00", A["carga"][1])
    S.prem("fator_rod", "Fator rodoviário (km do OSRM ÷ grande círculo, mediana)", round(fator_rod, 4), N3, f"{n_rod} pares Tigre × capital (distancia_frete.csv da F12)")
    S.prem("eus", "Elasticidade de longo prazo da Tigre (share contra preço relativo)", f"={T('eus')}", "0.00", "Teses_Brasil C363; o frete a mais age como preço a mais", inp=False)
    # ---- bloco 3: tabela das UF
    S.header("3 · UF: chaves de demanda, distância e fator de frete", anos=False, nota="")
    hdr = ["UF", "Região", "Chave balcão", "Chave incorp.", "Chave irrigação", "Chave saneam. (N, NE, CO)", "km Tigre", "km concorrente",
           "Frete Tigre [R$/t]", "Frete conc. [R$/t]", "Fator balcão e incorp.", "Fator saneam.", "Fator irrigação"]
    cols = list("BCDEFGHIJKLMN")
    for c, h in zip(cols, hdr):
        S.put(f"{c}{S.r}", h, b=True, hdr=True)
    S.r += 1
    u0 = S.r
    for i, row in u.iterrows():
        r = S.r
        S.put(f"B{r}", row["uf"]); S.put(f"C{r}", row["regiao"])
        for c, k in zip("DEFG", ["k_au", "k_in", "k_ir", "k_sa"]):
            S.put(f"{c}{r}", float(row[k]), fmt="0.0000", inp=True)
        S.put(f"H{r}", float(row["km_tigre"]), fmt=M0, inp=True); S.put(f"I{r}", float(row["km_conc"]), fmt=M0, inp=True)
        S.put(f"J{r}", f=f"=({N['r_km']}*H{r}+{N['r_viagem']})/{N['carga']}", fmt=M0)
        S.put(f"K{r}", f=f"=({N['r_km']}*I{r}+{N['r_viagem']})/{N['carga']}", fmt=M0)
        S.put(f"L{r}", f=f"=(1+(J{r}-K{r})/({T('p_pred')}*1000))^{N['eus']}", fmt=N3)
        S.put(f"M{r}", f=f"=(1+(J{r}-K{r})/({T('p_san')}*1000))^{N['eus']}", fmt=N3)
        S.put(f"N{r}", f=f"=(1+(J{r}-K{r})/({T('p_irr')}*1000))^{N['eus']}", fmt=N3)
        S.r += 1
    u1 = S.r - 1
    UF = {row["uf"]: u0 + i for i, row in u.iterrows()}
    S.put(f"B{S.r}", "Chaves: balcão = média POF (SIDRA 6715) × poder de compra (F52); incorporadoras = média déficit FJP 2024 × poder de compra [proxy da proxy]; "
          "irrigação = média área de tubo (Censo Agro 2017) × crédito (SICOR 2024-25) (F54); saneamento = investimento SINISA 2024 (no S e SE, o investimento "
          "por UF de cada ano da Tese_Brasil1). km = média da população dos municípios (Censo 2022) até a fábrica mais próxima × fator rodoviário. Concorrentes: "
          "Krona (Joinville, Marechal Deodoro, Aparecida de Goiânia), Amanco Wavin (Sumaré, Ipojuca, Anápolis, Ribeirão das Neves, S. J. dos Campos), Fortlev (Camaçari, "
          "Cabo, Pacajus). Fator = (1 + frete a mais ÷ preço)^elasticidade.")
    S.r += 1
    rng = lambda c: f"${c}${u0}:${c}${u1}"
    # ---- bloco 4: por driver, região e UF
    def soma_reg(col_key, reg, c):
        return f"SUMIF($C${u0}:$C${u1},\"{reg}\",{c}{{a}}:{c}{{b}})"
    for d in DRV:
        c3 = CUR[d]
        S.header(f"4 · {d}: mercado, receita da Tigre e share por região e UF [R$ mi] [est]")
        # mercado por região
        for k in REG:
            if d == "Autoconstrução":
                forms = [f"=Tese_Autoconstrucao!$G${N53[f'r_{k}']}/{N['k_au']}"] + [f"=Tese_Autoconstrucao!{SRC[c]}{N53[f'm_{k}']}/{N['k_au']}" for c in YC[1:]]
            elif d == "Irrigação":
                forms = [f"=Tese_Irrigacao!$F${N55[f'r_{k}']}/{N['k_ir']}"] + [f"=Tese_Irrigacao!{SRC[c]}{N55[f'm_{k}']}/{N['k_ir']}" for c in YC[1:]]
            elif d == "Incorporadoras":
                if k in ("Sudeste", "Sul"):
                    w = T("inc_se") if k == "Sudeste" else f"(1-{T('inc_se')})"
                    forms = [f"={T('rec25')}*{T('mix_inc')}*{T('inc_sse')}/{T('share_inc')}*{w}"] + \
                            [f"=Build_Up_Receita!{SRC[c]}42*Build_Up_Receita!{SRC[c]}32*{w}" for c in YC[1:]]
                else:
                    forms = [f"=Teses_Brasil!{c}{TB[f's_Incorporadoras_{k}']}/{T('share_inc')}" for c in YC]
            else:
                if k in ("Sudeste", "Sul"):
                    ufs = ["SP", "RJ", "MG", "ES"] if k == "Sudeste" else ["PR", "SC", "RS"]
                    wf = lambda cc: f"SUM({','.join(f'Tese_Brasil1!{cc}{SSE_UF[x]}' for x in ufs)})/Tese_Brasil1!{cc}30"
                    forms = [f"={T('inv25')}*Build_Up_Receita!C34/Build_Up_Receita!C33*{wf('C')}"] + \
                            [f"=Build_Up_Receita!{SRC[c]}34*Build_Up_Receita!{SRC[c]}32*{wf(SRC[c])}" for c in YC[1:]]
                else:
                    m24 = A["san_rest"][0][k]
                    forms = [f"={m24}*(1+{T('g_resto')})*(1+Macro!$G$6)"] + [f"={YC[i]}{{r}}*(1+{T('g_resto')})*(1+Teses_Brasil!{c}{TB['ipca']})" for i, c in enumerate(YC[1:])]
            r = S.r
            forms = [f.replace("{r}", str(r)) for f in forms]
            S.linha(f"m_{c3}_{k}", f"Mercado, {k}", forms, M1, "" if k != "Sudeste" else {"Autoconstrução": "mercado da tese ÷ fator (k)", "Irrigação": "mercado da tese ÷ fator (k)",
                    "Incorporadoras": "Build_Up_Receita (S+SE) e receita ÷ 19,8% (N, NE, CO)", "Saneamento": "Build_Up_Receita (S+SE) e SINISA × 7,46% (N, NE, CO)"}[d])
        for k in REG:
            S.linha(f"s_{c3}_{k}", f"Tigre sem a decisão, {k}", [f"=Teses_Brasil!{c}{TB[f's_{d}_{k}']}*{FS(c)}" for c in YC], M1,
                    "Teses_Brasil reescalada para a receita final (Tese_Brasil_Final)" if k == "Sudeste" else "")
            S.linha(f"c_{c3}_{k}", f"Tigre com a decisão, {k}", [f"=Teses_Brasil!{c}{TB[f'c_{d}_{k}']}*{FC(c)}" for c in YC], M1)
        for k in REG:
            S.linha(f"ss_{c3}_{k}", f"Share sem a decisão, {k}", [f"={c}{N[f's_{c3}_{k}']}/{c}{N[f'm_{c3}_{k}']}" for c in YC], P1)
            S.linha(f"sc_{c3}_{k}", f"Share com a decisão, {k}", [f"={c}{N[f'c_{c3}_{k}']}/{c}{N[f'm_{c3}_{k}']}" for c in YC], P1, b=True)
        # chave e peso por UF e ano
        kcol = {"au": "D", "in": "E", "ir": "F", "sa": "G"}[c3]
        fcol = {"au": "L", "in": "L", "ir": "N", "sa": "M"}[c3]
        S.put(f"B{S.r}", f"{d}: chave de demanda por UF e ano (normalizada na região)", b=True); S.r += 1
        k0 = S.r
        for uf, ru in UF.items():
            if d == "Saneamento" and uf in SSE_UF:
                forms = [f"=Tese_Brasil1!C{SSE_UF[uf]}"] + [f"=Tese_Brasil1!{SRC[c]}{SSE_UF[uf]}" for c in YC[1:]]
            else:
                forms = [f"=${kcol}${ru}" for _ in YC]
            S.linha(f"k_{c3}_{uf}", f"Chave, {uf}", forms, "0.0000")
        k1 = S.r - 1
        S.put(f"B{S.r}", f"{d}: peso da Tigre por UF e ano (chave × fator de frete)", b=True); S.r += 1
        p0 = S.r
        for uf, ru in UF.items():
            S.linha(f"p_{c3}_{uf}", f"Peso, {uf}", [f"={c}{N[f'k_{c3}_{uf}']}*${fcol}${ru}" for c in YC], "0.0000")
        p1 = S.r - 1
        regcol = lambda uf: u.loc[u["uf"] == uf, "regiao"].iloc[0]
        for tipo, rot, fmt, bold in [("m", "Mercado", M1, False), ("rs", "Tigre sem a decisão", M1, False), ("rc", "Tigre com a decisão", M1, True),
                                     ("shs", "Share sem a decisão", P1, False), ("shc", "Share com a decisão", P1, True), ("v", "Volume da Tigre com a decisão [kt]", M1, False)]:
            S.put(f"B{S.r}", f"{d}: {rot} por UF", b=True); S.r += 1
            for uf in UF:
                k = regcol(uf)
                regk = f"$C${u0}:$C${u1}"
                if tipo == "m":
                    forms = [f"={c}{N[f'm_{c3}_{k}']}*{c}{N[f'k_{c3}_{uf}']}/SUMIF({regk},\"{k}\",{c}{k0}:{c}{k1})" for c in YC]
                elif tipo in ("rs", "rc"):
                    src = "s" if tipo == "rs" else "c"
                    forms = [f"={c}{N[f'{src}_{c3}_{k}']}*{c}{N[f'p_{c3}_{uf}']}/SUMIF({regk},\"{k}\",{c}{p0}:{c}{p1})" for c in YC]
                elif tipo in ("shs", "shc"):
                    src = "rs" if tipo == "shs" else "rc"
                    forms = [f"=IFERROR({c}{N[f'{src}_{c3}_{uf}']}/{c}{N[f'm_{c3}_{uf}']},0)" for c in YC]
                else:
                    pr = {"au": "p_pred", "in": "p_pred", "sa": "p_san", "ir": "p_irr"}[c3]
                    forms = [f"={c}{N[f'rc_{c3}_{uf}']}/({T(pr)}*Teses_Brasil!{c}{TB['idx']})" for c in YC]
                S.linha(f"{tipo}_{c3}_{uf}", f"{rot}, {uf}", forms, fmt, b=bold)
        tot_rc = "+".join(f"{{c}}{N[f'rc_{c3}_{uf}']}" for uf in UF)
        S.linha(f"chk_{c3}", f"Checagem: Σ UF com a decisão − Teses_Brasil (deve ser 0)",
                [f"=ROUND({tot_rc.format(c=c)}-Teses_Brasil!{c}{TB[f'tc_{d}']}*{FC(c)},6)" for c in YC], M1, b=True)
    # ---- bloco 5: resumo por UF
    S.header("5 · Resumo por UF: receita da Tigre com a decisão, todos os drivers [R$ mi]")
    for uf, ru in UF.items():
        S.linha(f"tot_{uf}", f"{uf} ({u.loc[u['uf'] == uf, 'regiao'].iloc[0]})",
                [f"=" + "+".join(f"{c}{N[f'rc_{CUR[d]}_{uf}']}" for d in DRV) for c in YC], M1)
    S.linha("tot_br", "Brasil", [f"=SUM({c}{N[f'tot_{list(UF)[0]}']}:{c}{N[f'tot_{list(UF)[-1]}']})" for c in YC], M1, b=True)
    S.linha("chk_br", "Checagem: Brasil − receita final da Tese_Brasil_Final (deve ser 0)", [f"=ROUND({c}{N['tot_br']}-Tese_Brasil_Final!{c}{NF['com']},6)" for c in YC], M1, b=True)
    # ---- bloco 8: fechamento (o share do balcão é o que sobra da indústria)
    S.header("6 · Fechamento: a indústria menos os três mercados medidos por fora dá o balcão [R$ mi, 2025] [est]", anos=False)
    soma = lambda c3: "+".join(f"C{N[f'm_{c3}_{k}']}" for k in REG)
    S.prem("T25", "Indústria de tubos e conexões de plástico 2025 = IBGE 2024 × IPCA 2025 × varejo em volume", f"={N['ibge']}*(1+Macro!$G$6)*(1+{N['pmc25']})", M1, "IBGE; Macro!G6; PMC", inp=False)
    S.prem("T25a", "Alternativa: share total da Tigre igual ao de 2024", f"={T('rec25')}/{N['tval']}", M1, "", inp=False)
    S.prem("mi", "Incorporadoras (VGV × tubo por real, F41; NE, CO e N pela receita ÷ 19,8%)", "=" + soma("in"), M1, "bloco 4", inp=False)
    S.prem("ms", "Saneamento (investimento × 59% rede × 23% material × 55% PVC = 7,46%, SINISA)", "=" + soma("sa"), M1, "já é só PVC", inp=False)
    S.prem("mr", "Irrigação (mercado da tese, F55)", "=" + soma("ir"), M1, "", inp=False)
    S.prem("mrv", "Irrigação pela cadeia de volume (72 kt × preço da Tigre ÷ prêmio)", f"={N['kagr']}*{T('p_irr')}/{N['prem']}", M1, "para a faixa", inp=False)
    S.prem("ma", "Balcão = indústria − incorporadoras − saneamento − irrigação", f"={N['T25']}-{N['mi']}-{N['ms']}-{N['mr']}", M1, "", inp=False)
    S.prem("au25", "Share da Tigre no balcão 2025 (central)", f"={T('rec25')}*{T('mix_auto')}/{N['ma']}", P1, "", inp=False)
    S.prem("au25a", "Share no balcão com o share total de 2024", f"={T('rec25')}*{T('mix_auto')}/({N['T25a']}-{N['mi']}-{N['ms']}-{N['mr']})", P1, "", inp=False)
    S.prem("au_lo", "Faixa baixa: indústria de 2025, saneamento −20%, irrigação da tese", f"={T('rec25')}*{T('mix_auto')}/({N['T25a']}-{N['mi']}-{N['ms']}*0.8-{N['mr']})", P1, "", inp=False)
    S.prem("au_hi", "Faixa alta: saneamento +20% e irrigação pela cadeia de volume", f"={T('rec25')}*{T('mix_auto')}/({N['T25']}-{N['mi']}-{N['ms']}*1.2-{N['mrv']})", P1, "", inp=False)
    S.prem("tot25", "Tigre no total 2025 (média ponderada dos quatro drivers)", f"={T('rec25')}/{N['T25']}", P1, "", inp=False)
    S.prem("chk_f", "Checagem: Σ share × mercado ÷ indústria − share total (deve ser 0)",
           f"=ROUND(({T('rec25')}*{T('mix_auto')}+C{N['c_in_Sudeste']}+C{N['c_in_Sul']}+C{N['c_in_Nordeste']}+C{N['c_in_Centro-Oeste']}+C{N['c_in_Norte']}"
           f"+C{N['c_sa_Sudeste']}+C{N['c_sa_Sul']}+C{N['c_sa_Nordeste']}+C{N['c_sa_Centro-Oeste']}+C{N['c_sa_Norte']}"
           f"+C{N['c_ir_Sudeste']}+C{N['c_ir_Sul']}+C{N['c_ir_Nordeste']}+C{N['c_ir_Centro-Oeste']}+C{N['c_ir_Norte']})/{N['T25']}-{N['tot25']},6)", "0.000000", "", inp=False)
    S.prem("prem_au", "Prêmio implícito no balcão: share em valor ÷ share em volume (2025)",
           f"={N['au25']}/({T('rec25')}*{T('mix_auto')}/{T('p_pred')}/({N['kcon']}*{N['canal']}))", "0.00", "alto: a marca cobra mais no balcão, ou o balcão leva menos de 80% das toneladas", inp=False)
    for o in S.ops:
        if o["a"] == N["k_au"].replace("$", ""):
            o["f"] = f"={N['au25']}/{N['A3']}"
    return {"aba": "Build_Up_UF", "ops": S.ops, "tabelas": [], "nomes": {k: str(v) for k, v in S.nomes.items()},
            "larguras": {"A": 2, "B": 58, "C:K": 10, "L:N": 11}}


def main():
    dist, fator_rod, n_rod = distancias()
    dist.to_csv(D59 / "f59_distancia_uf.csv", index=False, encoding="utf-8-sig")
    g = le_grupo()
    s = share(g)
    u = chaves(dist, g)
    res = build(g, s, u)
    ops = monta(g, s, u, res, fator_rod, n_rod)
    (OPS / "build_up_uf_grupo.json").write_text(json.dumps(ops, ensure_ascii=False), encoding="utf-8")
    L = lambda a: [float(x) for x in a]
    linhas = []
    for (d, uf), x in res["uf"].items():
        for i, a in enumerate(ANOS):
            linhas.append({"driver": d, "uf": uf, "regiao": x["regiao"], "ano": a, "mercado": x["mercado"][i], "tigre_sem": x["sem"][i],
                           "tigre_com": x["com"][i], "share_sem": x["share_sem"][i], "share_com": x["share_com"][i], "volume_com_kt": x["vol_com"][i],
                           "fator_frete": x["fator_frete"], "frete_pct_preco": x["frete_pct"], "contribuicao": x["contrib"]})
    pd.DataFrame(linhas).to_csv(D59 / "f59_build_up_uf_longo.csv", index=False, encoding="utf-8-sig")
    out = {"share": {k: (v if not isinstance(v, dict) else {kk: float(vv) for kk, vv in v.items()}) for k, v in s.items()},
           "fator_rodoviario": fator_rod, "n_pares_rod": n_rod,
           "reg": {f"{d}|{k}": {c: L(v) for c, v in x.items()} for (d, k), x in res["reg"].items()},
           "uf": {f"{d}|{uf}": {c: (L(v) if isinstance(v, np.ndarray) else v) for c, v in x.items()} for (d, uf), x in res["uf"].items()},
           "repasse": {k: ({c: L(v) for c, v in x.items()} if isinstance(x, dict) else L(x)) for k, x in res["repasse"].items()},
           "tc": {d: L(g[f"{d}|tc"]) for d in DRV}, "preco": res["preco"]}
    (D59 / "f59_resultado.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    # resumo na tela
    print("fator rodoviário", round(fator_rod, 3), "pares", n_rod)
    print({k: round(v, 4) for k, v in s.items() if isinstance(v, float)})
    for d in DRV:
        tot = sum(res["uf"][(d, uf)]["com"] for uf in u["uf"])
        print(d, "chk", float(np.abs(tot - g[f"{d}|tc"]).max()))
        for k in REG:
            x = res["reg"][(d, k)]
            print("  ", k, "mercado25", round(x["mercado"][0], 1), "share sem", [round(v * 100, 1) for v in x["share_sem"][[0, 3, 5, 8]]],
                  "com", [round(v * 100, 1) for v in x["share_com"][[0, 3, 5, 8]]])
    print("células", len(ops["ops"]))


if __name__ == "__main__":
    main()
