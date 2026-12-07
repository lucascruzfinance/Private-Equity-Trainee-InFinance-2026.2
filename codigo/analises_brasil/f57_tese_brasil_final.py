# -*- coding: utf-8 -*-
"""F57 (21/10/2026) — Tese Brasil definitiva: Teses_Brasil v2 (blocos 1 a 9 da F56, recalculados com a rampa de três anos e a base de 393,8,
mais os blocos 10 a 13), sensibilidades do conjunto e ponte para o fundo.

Blocos novos:
  10 decomposição do crescimento (IPCA + mercado real + share), por driver e Brasil
  11 margem do saneamento pela cadeia de proxies e EBITDA Brasil explícito (matéria-prima por driver, CPV fixo, despesas variáveis, SG&A fixo)
  12 alavanca de preço: preço pelo IPCA contra o ritmo de 2023-25, com a elasticidade de longo prazo da própria Tigre (2021-25, ajustada pelo mercado)
  13 capex de capacidade de 15 kt em 2031, VPL do conjunto, bear/base/bull, tornado, breakeven, cenário de juros e ponte para o fundo
As sensibilidades replicam em Python as abas Build_Up_Receita (saneamento e incorporadoras), Tese_Autoconstrucao e Tese_Irrigacao
(f53 e f55) e entram na aba como valores, com a base conferida contra as fórmulas.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import openpyxl

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
sys.path.insert(0, str(Path(__file__).resolve().parent))
import f53_modelo_autoconstrucao as m53  # noqa: E402
import f55_modelo_irrigacao as m55  # noqa: E402
import f56_build_up_brasil as m56  # noqa: E402

GRUPO = m56.GRUPO
OUTD = RAIZ / "codigo" / "analises_brasil" / "f57_ops"
OUTD.mkdir(exist_ok=True)
RES = RAIZ / "teses_finais" / "Brasil" / "dados" / "build_up" / "f57_resultado.json"
ANOS = m56.ANOS
YP = m56.YP
DRV = m56.DRV

# --------------------------- âncoras e cadeias de proxy ---------------------------
A = {
    # margem do saneamento (C1)
    "preco_pregao": 9.14, "tigre_pregao": 21.99, "todas_pregao": 18.60,          # R$/kg líquido (F29 P3); medianas por tubo (Mercado_geografia!D5, D14)
    "pvc_asia": 685.0, "cambio": 5.5855, "tarifa": 0.20, "fator_composto": 1.10,  # US$/t 2025 (Braskem release 2025); PTAX média 2025 (Macro!F7); TEC; premissa
    "dvv_san": 0.0966 / 2,                                                         # metade das despesas variáveis do balcão [premissa]
    # alavanca de preço (B1)
    "preco_t_21": 18796.7, "preco_t_23": 18015.6, "preco_t_25": 20033.0,           # KPIs!B11, D11, F11
    "vol_21": 300.781, "vol_25": 246.022, "pmc_25_21": 1 - 0.0621,                 # KPIs!B9, F9; PMC Brasil 2025 contra 2021 (SIDRA 8757)
    "vol_var_25": -0.14, "preco_var_25": 0.18,                                     # DADOS_TIGRE §4 (2025)
    # capex de capacidade (D2)
    "krona_capex": 70.0, "krona_kt": 15.6, "capex_kt": 15.0, "ano_capex": 2031,    # nordeste_fabricas_concorrencia.md (2012)
    "ipca_hist": [0.0591, 0.0641, 0.1067, 0.0629, 0.0295, 0.0375, 0.0431, 0.0452, 0.1006, 0.0579, 0.0462, 0.0483, 0.0426],  # IBGE, SIDRA 1737, dez/2013 a dez/2025
    # ponte para o fundo (E5)
    "eq_advent": 5400.0, "dl_21": 572.632 + 1299.355 - 645.818, "ebitda_21": 994.0,  # DADOS_TIGRE §17; Modelo!C68, C73, C49; EBITDA divulgado 2021
    "eq_saida": 7000.0, "dl_25": 997.8, "ebitda_25": 818.4,                          # Morgan Stanley (jul/2026); DL e EBITDA divulgados 2025
}
SAN_BEAR = [32.10, 27.75, 25.44, 24.85, 21.95, 21.55, 21.71, 21.86]   # F40, Investimento_UF linha 23
SAN_BULL = [40.59, 36.22, 34.56, 34.52, 31.40, 31.20, 31.79, 32.39]   # F40, Investimento_UF linha 33


def cadeias():
    c = {}
    c["preco_san_kg"] = A["preco_pregao"] * A["tigre_pregao"] / A["todas_pregao"]
    c["mp_san_kg"] = A["pvc_asia"] * A["cambio"] * (1 + A["tarifa"]) * A["fator_composto"] / 1000
    c["contrib_san"] = 1 - c["mp_san_kg"] / c["preco_san_kg"] - A["dvv_san"]
    # elasticidade de longo prazo: volume relativo ao mercado contra preço, 2021-2025 (log)
    vol_rel = (A["vol_25"] / A["vol_21"]) / A["pmc_25_21"]
    c["elast_lp"] = math.log(vol_rel) / math.log(A["preco_t_25"] / A["preco_t_21"])
    c["elast_cp"] = math.log(1 + A["vol_var_25"]) / math.log(1 + A["preco_var_25"])
    c["p_hist"] = (A["preco_t_25"] / A["preco_t_23"]) ** 0.5 - 1
    fat = np.prod([1 + x for x in A["ipca_hist"]])
    c["ipca_13_25"] = float(fat)
    c["mult_entrada"] = (A["eq_advent"] + A["dl_21"]) / A["ebitda_21"]
    c["mult_saida"] = (A["eq_saida"] + A["dl_25"]) / A["ebitda_25"]
    c["mult"] = min(c["mult_entrada"], c["mult_saida"])
    return c


# --------------------------- réplica do Build_Up_Receita ---------------------------
def le_bu():
    wb = openpyxl.load_workbook(GRUPO, read_only=True, data_only=True)
    bu = wb["Build_Up_Receita"]
    v = lambda c: bu[c].value
    lin = lambda r: np.array([bu[f"{c}{r}"].value for c in "CDEFGHIJ"], dtype=float)
    return {"rec": v("C4") / 1000, "mg": v("C7"), "ir": v("C9"), "dias": v("C10"), "giro": v("C11"), "wacc": v("C12"), "k_san": v("C16"),
            "s_san": v("C17"), "a_san": v("C18"), "rp_san": v("C19"), "vgv26": v("C23"), "g_vgv": v("C24"), "k_inc": v("C25"),
            "s_inc": v("C26"), "a_inc": v("C27"), "rp_inc": v("C28"), "idx": lin(32), "inv": lin(33), "isan": lin(36), "iinc": lin(44),
            "cx": lin(53), "vpl_san": v("C61"), "vpl_inc": v("D61"), "pmr": wb["Modelo"]["G123"].value, "pme": wb["Modelo"]["G126"].value,
            "pmp": wb["Modelo"]["G129"].value, "cpv_rec": -wb["Modelo"]["G23"].value / wb["Modelo"]["G22"].value}


def bu_calc(b, k=1.0, dm=0.0, rampa=3, inv=None, g_vgv=None, vgv_mult=1.0, dias=None, wacc=None):
    dias = b["dias"] if dias is None else dias
    wacc = b["wacc"] if wacc is None else wacc
    inv = b["inv"] if inv is None else np.array(inv)
    g_vgv = b["g_vgv"] if g_vgv is None else g_vgv
    giro = (b["pmr"] + dias + (b["pme"] - b["pmp"]) * b["cpv_rec"]) / 365
    ramp = np.array([min((i + 1) / rampa, 1) for i in range(8)])
    m_san = inv * b["k_san"] * 1000
    vgv = b["vgv26"] * vgv_mult * np.cumprod([1] + [1 + g_vgv] * 7)
    m_inc = vgv * 1000 * b["k_inc"]
    out = {}
    for nome, merc, ganho, rp in (("san", m_san, (b["a_san"] - b["s_san"]) * k, b["rp_san"]), ("inc", m_inc, (b["a_inc"] - b["s_inc"]) * k, b["rp_inc"])):
        inc = merc * ganho * ramp * b["idx"]
        lu = inc * (b["mg"] + dm) * (1 - b["ir"])
        pz = -np.diff(np.concatenate([[0], inc])) * giro
        pz[0] -= dias * rp / 365
        cx = lu + pz
        fat = np.array([1 / (1 + wacc) ** (i + 1) for i in range(8)])
        out[nome] = {"inc": inc, "cx": cx, "vpl": float((cx * fat).sum()), "eb": inc * (b["mg"] + dm)}
    return out


def vpl_conjunto(b, k=1.0, dm=0.0, rampa=3, inv=None, g_vgv=None, vgv_mult=1.0, dias=None, wacc=None, g_auto_delta=0.0):
    wacc_ = b["wacc"] if wacc is None else wacc
    r = bu_calc(b, k, dm, rampa, inv, g_vgv, vgv_mult, dias, wacc)
    p53 = {"erosao": m53.P["erosao"] * k, "margem": m53.P["margem"] + dm, "wacc": wacc_}
    g53 = {kk: v + g_auto_delta for kk, v in m53.G.items()}
    au = m53.calcula(p=p53, g=g53)["tot"]["vpl"]
    p55 = {"alvo": m55.P["s0"] + (m55.P["alvo"] - m55.P["s0"]) * k, "margem": m55.P["margem"] + dm, "wacc": wacc_}
    ir = m55.calcula(p=p55)["tot"]["vpl"]
    return r["san"]["vpl"] + r["inc"]["vpl"] + au + ir, {"san": r["san"]["vpl"], "inc": r["inc"]["vpl"], "auto": au, "irr": ir}


# --------------------------- cálculo ---------------------------
def calcula():
    g = m56.le_grupo()
    r = m56.calcula(g)
    b = le_bu()
    c = cadeias()
    idx, fator = r["idx"], r["fator"]
    ipca = np.array(g["ipca"])
    out = {"cadeias": c, "anc": A}
    # 10 · decomposição
    dec = {}
    for nome, sem, com, base25 in [("Brasil", r["tot"]["sem"], r["tot"]["com"], g["rec25"])] + \
            [(d, r["por_drv"][d]["sem"], r["por_drv"][d]["com"], r["r25"][d]) for d in DRV]:
        sem_p = np.concatenate([[base25], sem[:-1]])
        com_p = np.concatenate([[base25], com[:-1]])
        g_com = com / com_p - 1
        real = (sem / sem_p) / (1 + ipca) - 1
        share = (com / sem) / (com_p / sem_p) - 1
        dec[nome] = {"g_com": g_com, "ipca": ipca, "real": real, "share": share, "resid": g_com - ((1 + ipca) * (1 + real) * (1 + share) - 1)}
    out["dec"] = dec
    # 11 · EBITDA explícito
    vol25 = {d: r["r25"][d] / r["preco"][d] for d in DRV}
    mp_tot25 = m56.PREM["mp_t"][0] * r["vbr25"]
    mp_t = {"Saneamento": c["mp_san_kg"]}
    outros = mp_tot25 - vol25["Saneamento"] * c["mp_san_kg"]
    v_out = sum(vol25[d] for d in DRV if d != "Saneamento")
    for d in DRV:
        if d != "Saneamento":
            mp_t[d] = outros / v_out
    dvv_tot = m56.PREM["dvv"][0] * g["rec25"]
    dvv = {"Saneamento": A["dvv_san"]}
    for d in DRV:
        if d != "Saneamento":
            dvv[d] = (dvv_tot - A["dvv_san"] * r["r25"]["Saneamento"]) / (g["rec25"] - r["r25"]["Saneamento"])
    fixo25 = m56.PREM["oc_t"][0] * r["vbr25"]
    eb25 = g["mg_ebitda"] * g["rec25"]
    mp25 = sum(vol25[d] * mp_t[d] for d in DRV)
    dv25 = sum(dvv[d] * r["r25"][d] for d in DRV)
    sga25 = g["rec25"] - mp25 - fixo25 - dv25 - eb25
    ebx = {}
    for t in ("sem", "com"):
        rec = r["tot"][t]
        mp = sum(r["vol_drv"][d][t] * mp_t[d] * idx for d in DRV)
        dv = sum(r["por_drv"][d][t] * dvv[d] for d in DRV)
        sf = (r["vol"][t] / r["vbr25"]) ** m56.PREM["el_fixo"][0]
        eb = rec - mp - fixo25 * idx * sf - dv - sga25 * idx * sf
        ebx[t] = {"rec": rec, "mp": mp, "fixo": fixo25 * idx * sf, "dvv": dv, "sga": sga25 * idx * sf, "ebitda": eb, "mg": eb / rec}
    out.update(mp_t=mp_t, dvv=dvv, fixo25=fixo25, sga25=sga25, eb25=eb25, ebx=ebx, mp25=mp25, dv25=dv25)
    # 12 · alavanca de preço (contra o preço no ritmo de 2023-25)
    pl = {}
    for nome, e in (("base (média)", (c["elast_lp"] + c["elast_cp"]) / 2), ("longo prazo", c["elast_lp"]), ("curto prazo 2025", c["elast_cp"])):
        idx_h = np.array([(1 + c["p_hist"]) ** (a - 2025) for a in ANOS])
        exc = idx_h / idx - 1
        vf = np.maximum(1 + e * exc, 0)
        rec_alt = r["tot"]["com"] * (1 + exc) * vf
        mp_com = ebx["com"]["mp"]
        mp_alt = mp_com * vf
        dv_alt = ebx["com"]["dvv"] * (1 + exc) * vf
        eb_alt = rec_alt - mp_alt - ebx["com"]["fixo"] - dv_alt - ebx["com"]["sga"]
        d_eb = ebx["com"]["ebitda"] - eb_alt
        d_rec = r["tot"]["com"] - rec_alt
        giro = (b["pmr"] + (b["pme"] - b["pmp"]) * b["cpv_rec"]) / 365
        d_cx = d_eb * (1 - g["ir"]) - np.diff(np.concatenate([[0], d_rec])) * giro
        pl[nome] = {"elast": e, "exc": exc, "vol_fator": vf, "d_rec": d_rec, "d_eb": d_eb, "d_cx": d_cx, "vpl": float((d_cx * fator).sum())}
    out["preco"] = pl
    # 13 · capex, VPL do conjunto, sensibilidades
    ipca_ate = np.prod([1 + x for x in ipca[: A["ano_capex"] - 2025]])
    capex = A["capex_kt"] * A["krona_capex"] / A["krona_kt"] * c["ipca_13_25"] * ipca_ate
    capex_arr = np.array([capex if a == A["ano_capex"] else 0 for a in ANOS])
    cx_teses = r["cx"]
    vpl_teses = float((cx_teses * fator).sum())
    vpl_capex = float((-capex_arr * fator).sum())
    vpl_preco = pl["longo prazo"]["vpl"]
    out.update(capex=capex, capex_arr=capex_arr, vpl_teses=vpl_teses, vpl_capex=vpl_capex, vpl_preco=vpl_preco,
               vpl_total=vpl_teses + vpl_capex + vpl_preco, cx_total=cx_teses - capex_arr + pl["longo prazo"]["d_cx"])
    base, partes = vpl_conjunto(b)
    out["vpl_replica"], out["partes"] = base, partes
    extra = vpl_capex + vpl_preco
    cen = {
        "bear": vpl_conjunto(b, k=0.5, dm=-0.03, inv=SAN_BEAR, g_vgv=0.03, g_auto_delta=-0.01)[0] + vpl_capex,
        "base": base + extra,
        "bull": vpl_conjunto(b, k=1.0, dm=0.03, rampa=2, inv=SAN_BULL, g_vgv=0.136)[0] + extra,
    }
    out["cenarios"] = cen
    tor = {}
    tests = {
        "Ganho de share (±30%)": (dict(k=0.7), dict(k=1.3)),
        "Margem incremental (±3 pontos)": (dict(dm=-0.03), dict(dm=0.03)),
        "Rampa (4 e 2 anos)": (dict(rampa=4), dict(rampa=2)),
        "Investimento em saneamento (bear e bull da F40)": (dict(inv=SAN_BEAR), dict(inv=SAN_BULL)),
        "Lançamentos (3% e 13,6% a.a.)": (dict(g_vgv=0.03), dict(g_vgv=0.136)),
        "Dias de prazo (15 e 6)": (dict(dias=15), dict(dias=6)),
        "WACC (17,5% e 13,5%)": (dict(wacc=0.175), dict(wacc=0.135)),
    }
    for nome, (lo, hi) in tests.items():
        tor[nome] = (vpl_conjunto(b, **lo)[0] + extra, vpl_conjunto(b, **hi)[0] + extra)
    tor["Elasticidade de preço (curto prazo de 2025 e média)"] = (base + vpl_capex + pl["curto prazo 2025"]["vpl"], base + vpl_capex + pl["base (média)"]["vpl"])
    out["tornado"] = tor
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if vpl_conjunto(b, k=mid)[0] + vpl_capex < 0:
            lo = mid
        else:
            hi = mid
    out["breakeven_k"] = hi
    out["juros"] = vpl_conjunto(b, g_auto_delta=-0.005, g_vgv=b["g_vgv"] - 0.01, vgv_mult=0.95)[0] + extra
    # ponte para o fundo
    i30 = ANOS.index(2030)
    d_eb30 = ebx["com"]["ebitda"][i30] - ebx["sem"]["ebitda"][i30]
    capital = -sum(r["giro"][: i30 + 1]) + capex_arr[: i30 + 1].sum()
    out["ponte"] = {"d_ebitda_2030": float(d_eb30), "mult": c["mult"], "valor": float(d_eb30 * c["mult"]), "capital": float(capital),
                    "multiplo_capital": float(d_eb30 * c["mult"] / capital) if capital else None,
                    "d_ebitda_2030_teses": float(r["eb_inc"][i30])}
    out["r56"] = r
    out["g"] = g
    out["b"] = {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in b.items()}
    return out


# --------------------------- blocos novos da aba ---------------------------
def monta(o):
    s = m56.monta()
    N = s.n
    M1, P1, M2 = m56.M1, m56.P1, m56.M2
    c = o["cadeias"]
    s.r += 2
    ip, tc, ts = N["ipca"], N["tc"], N["ts"]
    # 10
    s.header("10 · Decomposição do crescimento: IPCA + mercado real + share", extra="média 28-33")
    for nome, cs, cc in [("Brasil", N["ts"], N["tc"])] + [(d, N["ts_" + d], N["tc_" + d]) for d in DRV]:
        s.put(f"B{s.r}", nome, hdr=True)
        s.r += 1
        gco = s.linha(f"dg_{nome}", "Crescimento nominal com a decisão", None, [f"={c_}{cc}/{chr(ord(c_) - 1)}{cc}-1" for c_ in YP], P1, "=AVERAGE(F{r}:K{r})".replace("{r}", str(s.r)), b=True)
        s.linha(f"di_{nome}", "IPCA", None, [f"={c_}{ip}" for c_ in YP], P1, f"=AVERAGE(F{s.r}:K{s.r})")
        s.linha(f"dr_{nome}", "Mercado real (sem a decisão, tirado o IPCA)", None,
                [f"=({c_}{cs}/{chr(ord(c_) - 1)}{cs})/(1+{c_}{ip})-1" for c_ in YP], P1, f"=AVERAGE(F{s.r}:K{s.r})")
        s.linha(f"ds_{nome}", "Efeito do share (com ÷ sem)", None,
                [f"=({c_}{cc}/{c_}{cs})/({chr(ord(c_) - 1)}{cc}/{chr(ord(c_) - 1)}{cs})-1" for c_ in YP], P1, f"=AVERAGE(F{s.r}:K{s.r})")
        s.linha(f"dx_{nome}", "Checagem: (1+IPCA)(1+real)(1+share) − (1+nominal) (deve ser 0)", None,
                [f"=(1+{c_}{s.r - 3})*(1+{c_}{s.r - 2})*(1+{c_}{s.r - 1})-(1+{c_}{gco})" for c_ in YP], "0.0000")
    s.r += 1
    # 11
    s.header("11 · Margem do saneamento (cadeia de proxies) e EBITDA Brasil explícito", anos=False)
    s.prem("pp", "Preço do tubo de rede em compra pública [R$/kg líquido]", A["preco_pregao"], M2, "Compras.gov.br (F29 P3)")
    s.prem("pt", "Mediana da Tigre no pregão [R$/tubo]", A["tigre_pregao"], M2, "Excel_Trainee_Tigre, Mercado_geografia!D5")
    s.prem("pa", "Mediana de todas as marcas no pregão [R$/tubo]", A["todas_pregao"], M2, "Mercado_geografia!D14")
    s.prem("psk", "Preço do tubo de saneamento da Tigre [R$/kg] [est]", f"={N['pp']}*{N['pt']}/{N['pa']}", M2, "pregão × prêmio da Tigre (+18%)", inp=False)
    s.prem("pvc", "PVC Ásia 2025 [US$/t]", A["pvc_asia"], "0", "Braskem, release 2025 (03_setor/pvc_e_resina/braskem/_RESUMO.md §2)")
    s.prem("fx", "Câmbio médio 2025 [R$/US$]", A["cambio"], "0.0000", "BCB PTAX média (Excel_Trainee_Tigre, Macro!F7)")
    s.prem("tar", "Tarifa de importação do PVC", A["tarifa"], P1, "06_dados/web/notas/comercio_exterior_resina_tubos.md")
    s.prem("fc", "Fator de composto e perda", A["fator_composto"], M2, "[premissa]")
    s.prem("mpk", "Matéria-prima do tubo de rede [R$/kg] [est]", f"={N['pvc']}*{N['fx']}*(1+{N['tar']})*{N['fc']}/1000", M2, "paridade de importação", inp=False)
    s.prem("dvs", "Despesas variáveis do saneamento", A["dvv_san"], P1, "metade das do balcão: venda por contrato [premissa]")
    s.prem("ctb", "Contribuição do saneamento [est]", f"=1-{N['mpk']}/{N['psk']}-{N['dvs']}", P1,
           "≥ 22,8% da margem incremental: a margem da tese se sustenta", inp=False)
    s.prem("chk_ps", "Checagem: preço calibrado do build-up ÷ preço da cadeia − 1", f"={N['p_san']}/{N['psk']}-1", P1, "duas proxies independentes; próximo de 0 confirma", inp=False)
    s.r += 1
    s.prem("mp_out", "Matéria-prima dos outros drivers [R$ mil/t] (calibrada no total de 2025)",
           f"=({N['mp_t']}*{N['vbr25']}-C{N['vcom_Saneamento']}*{N['mpk']})/({N['vbr25']}-C{N['vcom_Saneamento']})", M2, "", inp=False)
    s.prem("dv_out", "Despesas variáveis dos outros drivers", f"=({N['dvv']}*{N['rec25']}-{N['dvs']}*{N['r_san']})/({N['rec25']}-{N['r_san']})", P1, "", inp=False)
    s.prem("sga25", "SG&A fixo caixa do Brasil 2025 [R$ mi] (calibrado para EBITDA de 17,1%)",
           f"={N['rec25']}-({N['mp_t']}*{N['vbr25']})-{N['fixo25']}-({N['dvv']}*{N['rec25']})-{N['mg']}*{N['rec25']}", M1,
           "proxy: margem consolidada de 2025 aplicada ao Brasil", inp=False)
    s.r += 1
    s.header("EBITDA Brasil explícito [R$ mi]", extra="2026-33")
    for t, pref, vref in (("sem", "ts_", "vsem_"), ("com", "tc_", "vcom_")):
        s.put(f"B{s.r}", f"{t.capitalize()} a decisão", hdr=True)
        s.r += 1
        rr = s.linha(f"x_rec_{t}", "Receita", f"=C{N[pref[:-1]]}" if False else f"=C{N['t' + pref[1] if False else (ts if t == 'sem' else tc)]}" if False else f"=C{ts if t == 'sem' else tc}",
                     [f"={c_}{ts if t == 'sem' else tc}" for c_ in YP], M1, "sum")
        mpl = s.linha(f"x_mp_{t}", "Matéria-prima",
                      f"=-(C{N[vref + 'Saneamento']}*{N['mpk']}+(C{N['v' + t]}-C{N[vref + 'Saneamento']})*{N['mp_out']})*C{N['idx']}",
                      [f"=-({c_}{N[vref + 'Saneamento']}*{N['mpk']}+({c_}{N['v' + t]}-{c_}{N[vref + 'Saneamento']})*{N['mp_out']})*{c_}{N['idx']}" for c_ in YP], M1, "sum")
        sfm = lambda col: f"({col}{N['v' + t]}/{N['vbr25']})^{N['el_fixo']}"
        fx = s.linha(f"x_fx_{t}", "CPV fixo de fábrica (semifixo)", f"=-{N['fixo25']}*C{N['idx']}*{sfm('C')}", [f"=-{N['fixo25']}*{c_}{N['idx']}*{sfm(c_)}" for c_ in YP], M1, "sum")
        dvl = s.linha(f"x_dv_{t}", "Despesas variáveis",
                      f"=-({N['dvs']}*C{N[pref + 'Saneamento']}+{N['dv_out']}*(C{rr}-C{N[pref + 'Saneamento']}))",
                      [f"=-({N['dvs']}*{c_}{N[pref + 'Saneamento']}+{N['dv_out']}*({c_}{rr}-{c_}{N[pref + 'Saneamento']}))" for c_ in YP], M1, "sum")
        sg = s.linha(f"x_sg_{t}", "SG&A fixo caixa (semifixo)", f"=-{N['sga25']}*C{N['idx']}*{sfm('C')}", [f"=-{N['sga25']}*{c_}{N['idx']}*{sfm(c_)}" for c_ in YP], M1, "sum")
        eb = s.linha(f"x_eb_{t}", "EBITDA", f"=C{rr}+C{mpl}+C{fx}+C{dvl}+C{sg}", [f"={c_}{rr}+{c_}{mpl}+{c_}{fx}+{c_}{dvl}+{c_}{sg}" for c_ in YP], M1, "sum", b=True)
        s.linha(f"x_mg_{t}", "Margem EBITDA", f"=C{eb}/C{rr}", [f"={c_}{eb}/{c_}{rr}" for c_ in YP], P1)
    s.linha("x_inc", "EBITDA incremental explícito (com − sem)", None, [f"={c_}{N['x_eb_com']}-{c_}{N['x_eb_sem']}" for c_ in YP], M1, "sum", b=True)
    s.linha("x_inc_teses", "EBITDA incremental das teses (margem de 22,8%)", None, [f"={c_}{N['dre_ebi']}" for c_ in YP], M1, "sum")
    s.linha("x_chk25", "Checagem: margem EBITDA 2025 − 17,1% (deve ser 0)", f"=C{N['x_mg_com']}-{N['mg']}", [], "0.0000")
    s.r += 1
    # 12
    s.header("12 · Alavanca de preço: IPCA contra o ritmo de 2023-2025", anos=False)
    s.prem("p21", "Preço médio por tonelada 2021 [R$]", A["preco_t_21"], "#,##0", "KPIs!B11")
    s.prem("p25", "Preço médio por tonelada 2025 [R$]", A["preco_t_25"], "#,##0", "KPIs!F11")
    s.prem("v21", "Volume consolidado 2021 [kt]", A["vol_21"], "0.0", "KPIs!B9")
    s.prem("v25", "Volume consolidado 2025 [kt]", A["vol_25"], "0.0", "KPIs!F9")
    s.prem("pmc", "Varejo de materiais 2025 ÷ 2021 (PMC)", A["pmc_25_21"], "0.000", "IBGE SIDRA 8757")
    s.prem("elp", "Elasticidade de longo prazo (volume relativo ao mercado ÷ preço, 2021-25) [est]",
           f"=LN(({N['v25']}/{N['v21']})/{N['pmc']})/LN({N['p25']}/{N['p21']})", "0.00", "consolidado; inclui saídas do exterior (limitado)", inp=False)
    s.prem("ecp", "Elasticidade de curto prazo (2025: volume −14%, preço +18%)", "=LN(1-0.14)/LN(1+0.18)", "0.00", "DADOS_TIGRE §4", inp=False)
    s.prem("eus", "Elasticidade usada = longo prazo [est]", f"={N['elp']}", "0.00",
           "a política de preço é de oito anos, então vale a reação de prazo longo; a de 2025 e a média estão no tornado", inp=False)
    s.r += 1
    s.header("Efeito de manter o preço no IPCA (com a decisão) contra o ritmo de 2023-25", extra="2026-33")
    ih = s.linha("pl_idx", "Preço no ritmo de 2023-25 ÷ preço pelo IPCA − 1", None, [f"=(1+{N['p_hist']})^{c_}{N['ano']}/{c_}{N['idx']}-1" for c_ in YP], P1)
    vf = s.linha("pl_vf", "Volume com o preço de 2023-25 ÷ volume com o IPCA (elasticidade usada)", None, [f"=MAX(1+{N['eus']}*{c_}{ih},0)" for c_ in YP], "0.000")
    ra = s.linha("pl_rec", "Receita com o preço de 2023-25", None, [f"={c_}{tc}*(1+{c_}{ih})*{c_}{vf}" for c_ in YP], M1, "sum")
    ea = s.linha("pl_eb", "EBITDA com o preço de 2023-25", None,
                 [f"={c_}{ra}+{c_}{N['x_mp_com']}*{c_}{vf}+{c_}{N['x_fx_com']}+{c_}{N['x_dv_com']}*(1+{c_}{ih})*{c_}{vf}+{c_}{N['x_sg_com']}" for c_ in YP], M1, "sum")
    deb = s.linha("pl_deb", "EBITDA que o preço pelo IPCA preserva (+) ou custa (−)", None, [f"={c_}{N['x_eb_com']}-{c_}{ea}" for c_ in YP], M1, "sum", b=True)
    s.linha("pl_dcx", "Caixa da alavanca de preço (depois de IR e capital de giro)", None,
            [f"={c_}{deb}*(1-{N['ir']})-({c_}{tc}-{c_}{ra}-IF({c_}{N['ano']}=1,0,{chr(ord(c_) - 1)}{tc}-{chr(ord(c_) - 1)}{ra}))*Tese_Autoconstrucao!$C$12" for c_ in YP], M1, "sum", b=True)
    s.r += 1
    return s


def sens_ops(s, o):
    """Bloco 13 com valores calculados em Python (sensibilidades e ponte)."""
    M1, P1 = m56.M1, m56.P1
    N = s.n
    s.header("13 · Capex de capacidade, VPL do conjunto, cenários, tornado e ponte para o fundo", anos=False)
    c = o["cadeias"]
    s.prem("cx_kt", "Capex de capacidade [kt]", A["capex_kt"], "0", "desgargalamento no Brasil em 2031 (utilização do Brasil de 86% em 2033)")
    s.prem("cx_rt", "Custo por t/ano de capacidade, 2012 [R$ mil]", f"={A['krona_capex']}/{A['krona_kt']}", "0.00", "Krona Alagoas: R$ 70 mi para 15,6 kt/ano (2012)", inp=False)
    s.prem("cx_ipca", "IPCA acumulado 2013-2025", c["ipca_13_25"], "0.000", "IBGE, SIDRA 1737")
    s.prem("cx_val", "Capex em 2031 [R$ mi] [est]", f"={N['cx_kt']}*{N['cx_rt']}*{N['cx_ipca']}*I{N['idx']}",
           M1, "× IPCA do grupo de 2026 a 2031 (índice de 2031)", inp=False)
    s.prem("cx_valpy", "Capex em 2031 calculado em Python (confere)", o["capex"], M1, "", inp=False)
    s.r += 1
    s.prem("v_teses", "VPL das teses de share (soma das abas)", f"={N['vpl']}", M1, "Build_Up_Receita + Tese_Autoconstrucao + Tese_Irrigacao", inp=False)
    s.prem("v_preco", "VPL da alavanca de preço (elasticidade de longo prazo)", f"=SUMPRODUCT(D{N['pl_dcx']}:K{N['pl_dcx']},D{N['fd']}:K{N['fd']})", M1, "", inp=False)
    s.prem("v_capex", "VPL do capex de capacidade", f"=-{N['cx_val']}*1/(1+{N['wacc']})^6", M1, "2031 = ano 6", inp=False)
    s.prem("v_total", "VPL da Tese Brasil", f"={N['v_teses']}+{N['v_preco']}+{N['v_capex']}", M1, "número-síntese", inp=False)
    s.r += 1
    s.put(f"B{s.r}", "Cenários do conjunto (premissa escrita) [R$ mi]", hdr=True)
    s.r += 1
    for nome, txt in (("bear", "metade do ganho de share, margem −3 pontos, saneamento bear da F40, lançamentos +3% a.a., PMC real −1 ponto"),
                      ("base", "o desta fase"),
                      ("bull", "ganho cheio em dois anos, margem +3 pontos, saneamento bull da F40, lançamentos +13,6% a.a.")):
        s.prem(f"c_{nome}", f"VPL {nome}", o["cenarios"][nome], M1, txt, inp=False)
    s.r += 1
    s.put(f"B{s.r}", "Tornado do VPL da Tese Brasil (uma premissa por vez) [R$ mi]", hdr=True)
    s.put(f"C{s.r}", "Ruim", hdr=True)
    s.put(f"D{s.r}", "Bom", hdr=True)
    s.r += 1
    for nome, (lo, hi) in sorted(o["tornado"].items(), key=lambda kv: -abs(kv[1][1] - kv[1][0])):
        s.put(f"B{s.r}", nome, b=True)
        s.put(f"C{s.r}", lo, fmt=M1)
        s.put(f"D{s.r}", hi, fmt=M1)
        s.r += 1
    s.r += 1
    s.prem("be", "Fração do ganho de share que zera o VPL (com o capex, sem a alavanca de preço)", o["breakeven_k"], P1, "molde Hologic: a tese empata com esta fração", inp=False)
    s.prem("juros", "VPL com a Selic 2 pontos acima (PMC −0,5 ponto real a.a., lançamentos −1 ponto e −5% em 2026)", o["juros"], M1,
           "proxy da eleição de 2026", inp=False)
    s.r += 1
    p = o["ponte"]
    s.prem("m_ent", "EV/EBITDA na entrada da Advent (2022)", c["mult_entrada"], "0.0x", "(R$ 5,4 bi de equity + DL 2021) ÷ EBITDA 2021 divulgado", inp=False)
    s.prem("m_sai", "EV/EBITDA no alvo de saída (> R$ 7 bi)", c["mult_saida"], "0.0x", "(R$ 7 bi + DL 2025) ÷ EBITDA 2025 divulgado", inp=False)
    s.prem("m_use", "Múltiplo usado (o menor)", f"=MIN({N['m_ent']},{N['m_sai']})", "0.0x", "conservador", inp=False)
    s.prem("d_eb30", "ΔEBITDA Brasil 2030 das decisões (explícito)", f"=H{N['x_inc']}", M1, "bloco 11", inp=False)
    s.prem("v_cria", "Valor criado em 2030 pela Tese Brasil [R$ mi]", f"={N['d_eb30']}*{N['m_use']}", M1, "ΔEBITDA × múltiplo", inp=False)
    s.prem("cap_cons", "Capital consumido até 2030 (capital de giro e prazo)", f"=-SUM(D{N['g_tot']}:H{N['g_tot']})", M1, "bloco 7", inp=False)
    s.prem("mult_cap", "Valor criado ÷ capital consumido", f"={N['v_cria']}/{N['cap_cons']}", "0.0x", "", inp=False)
    return s


def main():
    o = calcula()
    s = monta(o)
    s = sens_ops(s, o)
    spec = {"aba": "Teses_Brasil", "ops": s.ops, "tabelas": [], "nomes": s.n, "larguras": {"A": 2, "B": 62, "C:L": 10}}
    (OUTD / "teses_brasil_v2.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    r = o["r56"]
    L = lambda a: [float(x) for x in a]
    res = {
        "cadeias": o["cadeias"], "anc": A, "tot": {k: L(v) for k, v in r["tot"].items()}, "cresc": {k: L(v) for k, v in r["cresc"].items()},
        "por_drv": {d: {k: L(v) for k, v in x.items()} for d, x in r["por_drv"].items()}, "por_reg": {d: {k: L(v) for k, v in x.items()} for d, x in r["por_reg"].items()},
        "vol": {k: L(v) for k, v in r["vol"].items()}, "util_cons": {k: L(v) for k, v in r["util_cons"].items()}, "util_br": {k: L(v) for k, v in r["util_br"].items()},
        "dec": {n: {k: L(v) for k, v in x.items()} for n, x in o["dec"].items()},
        "ebx": {t: {k: L(v) for k, v in x.items()} for t, x in o["ebx"].items()}, "mp_t": o["mp_t"], "dvv": o["dvv"], "sga25": o["sga25"],
        "preco": {n: {k: (L(v) if isinstance(v, np.ndarray) else v) for k, v in x.items()} for n, x in o["preco"].items()},
        "capex": o["capex"], "vpl_teses": o["vpl_teses"], "vpl_capex": o["vpl_capex"], "vpl_preco": o["vpl_preco"], "vpl_total": o["vpl_total"],
        "vpl_replica": o["vpl_replica"], "partes": o["partes"], "cenarios": o["cenarios"], "tornado": o["tornado"], "breakeven_k": o["breakeven_k"],
        "juros": o["juros"], "ponte": o["ponte"], "giro": L(r["giro"]), "cx": L(r["cx"]), "inc_rec": L(r["inc_rec"]), "eb_inc": L(r["eb_inc"]),
        "vbr25": r["vbr25"], "preco_drv": r["preco"], "r25": r["r25"], "reg25": r["reg25"], "rec_drv_reg": {d: {k: [L(r["rec"][d][k][0]), L(r["rec"][d][k][1])] for k in m56.REG} for d in DRV},
    }
    RES.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    c = o["cadeias"]
    print("cadeias", {k: round(v, 4) for k, v in c.items()})
    print("receita com", [round(x, 1) for x in r["tot"]["com"]]); print("cresc com", [round(x * 100, 1) for x in r["cresc"]["com"]])
    print("cresc sem", [round(x * 100, 1) for x in r["cresc"]["sem"]])
    d = o["dec"]["Brasil"]; print("real", [round(x * 100, 1) for x in d["real"]], "share", [round(x * 100, 1) for x in d["share"]])
    for dv in DRV:
        print(dv, "real", [round(x * 100, 1) for x in o["dec"][dv]["real"]], "share", [round(x * 100, 1) for x in o["dec"][dv]["share"]])
    print("EBITDA sem", [round(x, 1) for x in o["ebx"]["sem"]["ebitda"]], "com", [round(x, 1) for x in o["ebx"]["com"]["ebitda"]])
    print("mg com", [round(x * 100, 1) for x in o["ebx"]["com"]["mg"]], "mg sem", [round(x * 100, 1) for x in o["ebx"]["sem"]["mg"]])
    print("mp_t", {k: round(v, 2) for k, v in o["mp_t"].items()}, "dvv", {k: round(v, 4) for k, v in o["dvv"].items()}, "sga25", round(o["sga25"], 1))
    for n, x in o["preco"].items():
        print("preço", n, round(x["elast"], 2), "d_eb", [round(v, 1) for v in x["d_eb"]], "VPL", round(x["vpl"], 1))
    print("capex", round(o["capex"], 1), "VPL teses", round(o["vpl_teses"], 1), "replica", round(o["vpl_replica"], 1), o["partes"])
    print("VPL capex", round(o["vpl_capex"], 1), "preço", round(o["vpl_preco"], 1), "TOTAL", round(o["vpl_total"], 1))
    print("cenários", {k: round(v, 1) for k, v in o["cenarios"].items()}, "breakeven", round(o["breakeven_k"], 3), "juros", round(o["juros"], 1))
    print("tornado", {k: (round(a, 1), round(b_, 1)) for k, (a, b_) in o["tornado"].items()})
    print("ponte", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in o["ponte"].items()})
    print("util cons", [round(x * 100, 1) for x in r["util_cons"]["com"]], "util br", [round(x * 100, 1) for x in r["util_br"]["com"]])


if __name__ == "__main__":
    main()
