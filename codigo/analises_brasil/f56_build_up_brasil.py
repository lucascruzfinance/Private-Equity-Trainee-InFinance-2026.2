# -*- coding: utf-8 -*-
"""F56 (21/10/2026) — Teses_Brasil: build-up da receita Brasil 2025A-2033E por driver e região, volume, ociosidade, COGS e frete por região,
custo de repassar preço só pelo IPCA, caixa do prazo e premissas da DRE, DFC e BP do Brasil.

A aba é escrita no Excel do grupo (COM, f53_aplica_com.ps1, depois da Tese_Irrigacao) e LIGA por fórmula as abas de cada tese:
  - autoconstrução e irrigação: Tese_Autoconstrucao e Tese_Irrigacao (receita sem e com decisão por região; caixa e EBITDA incrementais)
  - saneamento e incorporadoras: Build_Up_Receita (o conjunto do grupo, VPL 202,3: incremental, EBITDA, lucro, prazo e caixa)
Assim os VPLs da aba são os das teses por construção. As bases "sem decisão" de saneamento e incorporadoras, que o grupo não modela para o país,
são calibradas na receita real de 2025 (mix × receita Brasil) e crescem com o motor de cada driver.

Este script (1) lê os valores das abas de origem no Excel do grupo, (2) recalcula tudo em Python (f56_resultado.json, base da conferência)
e (3) gera as operações da aba. Colunas: B rótulo, C 2025A, D a K 2026E-2033E, L total ou nota.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import openpyxl

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
GRUPO = Path("modelo_do_grupo_versao_de_trabalho.xlsx")  # versão de trabalho do modelo (não publicada)
OUTD = RAIZ / "codigo" / "analises_brasil" / "f56_ops"
OUTD.mkdir(exist_ok=True)
RES = RAIZ / "teses_finais" / "Brasil" / "dados" / "build_up" / "f56_resultado.json"
RES.parent.mkdir(exist_ok=True)
N53 = json.loads((RAIZ / "codigo/analises_brasil/f53_ops/tese_autoconstrucao_grupo.json").read_text(encoding="utf-8"))["nomes"]
N55 = json.loads((RAIZ / "codigo/analises_brasil/f55_ops/tese_irrigacao_grupo.json").read_text(encoding="utf-8"))["nomes"]

ANOS = list(range(2026, 2034))
YP = list("DEFGHIJK")            # 2026E..2033E nesta aba
SRC = {c: chr(ord(c) - 1) for c in YP}   # mesma coluna-ano nas abas das teses (2026 = C)
REG = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]
DRV = ["Autoconstrução", "Incorporadoras", "Saneamento", "Irrigação"]
SE_UF, S_UF = [23, 24, 25, 26], [27, 28, 29]  # Tese_Brasil1: SP RJ MG ES / PR SC RS

# premissas novas da F56 (valor, formato, fonte)
PREM = {
    "mix_auto": (0.641, "0.0%", "conversa com a CFO"), "mix_inc": (0.16, "0.0%", "idem"), "mix_san": (0.132, "0.0%", "idem"), "mix_irr": (0.067, "0.0%", "idem"),
    "vbr22": (174.473, "0.0", "volume Brasil 2022 [kt], RA DFP 2022 p.7-8 (Excel_Trainee_Tigre, Segmentos!B6); último ano publicado por segmento"),
    "vc22": (293.696, "0.0", "volume consolidado 2022 [kt], RA DFP 2024 p.5 (KPIs!C9)"),
    "vc25": (246.022, "0.0", "volume consolidado 2025 [kt], RA DFP 2025 p.32 (KPIs!F9)"),
    "rel_san": (9.14 / 20.037, "0.000", "tubo de rede em compras públicas R$ 9,14/kg ÷ preço médio da Tigre R$ 20,04/kg (F29 P3)"),
    "rel_irr": (14.17 / 20.037, "0.000", "tubo de irrigação R$ 14,17/kg (F55: fecha o mercado com os 67 kt do IBPVC) ÷ R$ 20,04/kg"),
    "cap": (386.7, "0.0", "capacidade teórica consolidada [kt], proxy pelo salário (03_saneamento.md §4)"),
    "umax": (82.074 * 4 / 386.7, "0.0%", "pico já operado: 82,1 kt no 3T24 × 4 ÷ 386,7 (Trimestral!E28)"),
    "mp_t": (2144.602 / 246.022, "0.00", "matéria-prima 2025 ÷ volume consolidado [R$ mil/t] (Custo_natureza!F6)"),
    "oc_t": ((2869.543 - 2144.602) / 246.022, "0.00", "demais custos do CPV 2025 ÷ volume [R$ mil/t] (CPV − matéria-prima); tratados como fixos de fábrica"),
    "dvv": (475.928 / 4928.547, "0.0%", "despesas variáveis de vendas / receita 2025 (Custo_natureza!F7)"),
    "san_sse": (20.7 / 27.87, "0.0%", "Sul e Sudeste no investimento em saneamento 2024 (ABCON, a partir do SINISA; F40 Fontes)"),
    "inv25": (20.7 + 15.2 - 6.9, "0.0", "investimento 7 UF 2025 [R$ bi] [est]: 2024 realizado + aumento do capex da Sabesp (R$ 6,9 → 15,2 bi; F40 Fontes)"),
    "inc_sse": (0.73, "0.0%", "Sul e Sudeste nas vendas de imóveis 2025 (CBIC; F41)"),
    "inc_se": (248.1 / (248.1 + 91.6), "0.0%", "Sudeste dentro do S+SE nos lançamentos 2025 (CBIC 4T2025)"),
    "share_inc": (0.198, "0.0%", "share da Tigre em incorporadoras 2025 (Build_Up_Receita!C26)"),
    "g_resto": (0.02, "0.0%", "crescimento real de saneamento e incorporadoras no NE, CO e N [est] (proxy simples; F43)"),
    "p_hist": ((20033.0 / 18015.6) ** 0.5 - 1, "0.0%", "preço médio por tonelada 2023 → 2025, a.a. (KPIs!D11:F11) — o ritmo de repasse recente"),
    "p_hist2": ((20033.0 / 18796.7) ** 0.25 - 1, "0.0%", "preço médio por tonelada 2021 → 2025, a.a. (KPIs!B11:F11) — o ritmo do ciclo inteiro"),
    "dias": (9, "0", "prazo a mais nas frentes que o recebem (saneamento, incorporadoras, lojista do NE)"),
    "el_fixo": (0.5, "0.00", "custo fixo semifixo: cresce com o IPCA e com metade do crescimento do volume [premissa, F57]"),
}
SAN_REST = {"Nordeste": 333 / 577, "Centro-Oeste": 170 / 577, "Norte": 74 / 577}      # mercado de tubo 2024 (06_regioes_N_NE_CO.md §2)
INC_REST = {"Nordeste": 76.6 / 113.3, "Centro-Oeste": 23.4 / 113.3, "Norte": 13.3 / 113.3}  # lançamentos 2025 (CBIC)
FRETE = {"Sudeste": 492, "Sul": 412, "Nordeste": 743, "Centro-Oeste": 999, "Norte": 1467}   # R$/t, Mercado_geografia!D18:D22 (2025)


def le_grupo():
    wb = openpyxl.load_workbook(GRUPO, read_only=True, data_only=True)
    g = {}
    m, bu, tb = wb["Modelo"], wb["Build_Up_Receita"], wb["Tese_Brasil1"]
    g["rec25"] = m["G18"].value / 1000
    g["mg_ebitda"] = m["G45"].value
    g["ir"] = m["G14"].value
    g["pmr"], g["pme"], g["pmp"] = m["G123"].value, m["G126"].value, m["G129"].value
    g["wacc"] = wb["WACC"]["E37"].value
    g["ipca"] = [wb["Macro"][f"{c}6"].value for c in "HIJKLMNO"]
    lin = lambda ws, r: [ws[f"{c}{r}"].value for c in "CDEFGHIJ"]
    for k, r in {"bu_idx": 32, "bu_inv": 33, "bu_msan": 34, "bu_isan": 36, "bu_esan": 37, "bu_lsan": 38, "bu_psan": 39, "bu_minc": 42, "bu_iinc": 44,
                 "bu_einc": 45, "bu_linc": 46, "bu_pinc": 47, "bu_eb": 50, "bu_lu": 51, "bu_pz": 52, "bu_cx": 53}.items():
        g[k] = np.array(lin(bu, r), dtype=float)
    g["bu_vpl"] = bu["E61"].value
    g["bu_rp_san"], g["bu_rp_inc"] = bu["C19"].value, bu["C28"].value
    g["inv_se"] = np.array([sum(tb[f"{c}{r}"].value for r in SE_UF) for c in "CDEFGHIJ"], dtype=float)
    g["inv_s"] = np.array([sum(tb[f"{c}{r}"].value for r in S_UF) for c in "CDEFGHIJ"], dtype=float)
    for aba, n, pre in [("Tese_Autoconstrucao", N53, "au"), ("Tese_Irrigacao", N55, "ir")]:
        ws = wb[aba]
        for reg in REG:
            g[f"{pre}_rs_{reg}"] = np.array(lin(ws, int(n[f"rs_{reg}"])), dtype=float)
            g[f"{pre}_rc_{reg}"] = np.array(lin(ws, int(n[f"rc_{reg}"])), dtype=float)
        for k in ["t_inc", "t_eb", "t_lu", "t_gi", "t_pz", "t_cx"]:
            g[f"{pre}_{k}"] = np.array(lin(ws, int(n[k])), dtype=float)
        g[f"{pre}_vpl"] = ws[n["vpl"].replace("$", "")].value
    g["au_25"] = wb["Tese_Autoconstrucao"][N53["rb25"].replace("$", "")].value
    g["ir_25"] = wb["Tese_Irrigacao"][N55["ri25"].replace("$", "")].value
    return g


def calcula(g):
    P = {k: v[0] for k, v in PREM.items()}
    r = {}
    idx = np.cumprod([1 + x for x in g["ipca"]])
    fator = np.array([1 / (1 + g["wacc"]) ** (a - 2025) for a in ANOS])
    rec = {d: {} for d in DRV}    # driver -> região -> (sem, com) arrays 2026-33; e 2025 escalar
    r25 = {"Autoconstrução": g["rec25"] * P["mix_auto"], "Incorporadoras": g["rec25"] * P["mix_inc"], "Saneamento": g["rec25"] * P["mix_san"],
           "Irrigação": g["rec25"] * P["mix_irr"]}
    reg25 = {d: {} for d in DRV}
    # autoconstrução e irrigação: das abas das teses (2025 pela chave de cada tese: receita sem decisão de 2026 ÷ crescimento não é usado; usa a participação de 2026)
    for d, pre in [("Autoconstrução", "au"), ("Irrigação", "ir")]:
        tot26 = sum(g[f"{pre}_rs_{k}"][0] for k in REG)
        for k in REG:
            rec[d][k] = (g[f"{pre}_rs_{k}"], g[f"{pre}_rc_{k}"])
            reg25[d][k] = r25[d] * g[f"{pre}_rs_{k}"][0] / tot26
    # saneamento
    sse25 = r25["Saneamento"] * P["san_sse"]
    w_se = g["inv_se"] / (g["inv_se"] + g["inv_s"])
    w_se25 = w_se[0]
    base_sse = sse25 * g["bu_inv"] / P["inv25"] * idx
    resto = lambda v25, gr: v25 * np.cumprod([(1 + gr) * (1 + x) for x in g["ipca"]])
    rec["Saneamento"]["Sudeste"] = (base_sse * w_se, base_sse * w_se + g["bu_isan"] * w_se)
    rec["Saneamento"]["Sul"] = (base_sse * (1 - w_se), base_sse * (1 - w_se) + g["bu_isan"] * (1 - w_se))
    reg25["Saneamento"]["Sudeste"], reg25["Saneamento"]["Sul"] = sse25 * w_se25, sse25 * (1 - w_se25)
    for k, w in SAN_REST.items():
        v25 = r25["Saneamento"] * (1 - P["san_sse"]) * w
        v = resto(v25, P["g_resto"])
        rec["Saneamento"][k] = (v, v)
        reg25["Saneamento"][k] = v25
    # incorporadoras
    base_isse = g["bu_minc"] * P["share_inc"] * g["bu_idx"]
    isse25 = r25["Incorporadoras"] * P["inc_sse"]
    for k, w in [("Sudeste", P["inc_se"]), ("Sul", 1 - P["inc_se"])]:
        rec["Incorporadoras"][k] = (base_isse * w, (base_isse + g["bu_iinc"]) * w)
        reg25["Incorporadoras"][k] = isse25 * w
    for k, w in INC_REST.items():
        v25 = r25["Incorporadoras"] * (1 - P["inc_sse"]) * w
        v = resto(v25, P["g_resto"])
        rec["Incorporadoras"][k] = (v, v)
        reg25["Incorporadoras"][k] = v25
    # preços e volume
    vbr25 = P["vbr22"] * P["vc25"] / P["vc22"]
    p_pred = (r25["Autoconstrução"] + r25["Incorporadoras"] + r25["Saneamento"] / P["rel_san"] + r25["Irrigação"] / P["rel_irr"]) / vbr25  # R$ mi / kt = R$ mil/t
    preco = {"Autoconstrução": p_pred, "Incorporadoras": p_pred, "Saneamento": p_pred * P["rel_san"], "Irrigação": p_pred * P["rel_irr"]}
    out = {"r25": r25, "reg25": reg25, "vbr25": vbr25, "preco": preco, "idx": idx, "fator": fator}
    tot = {"sem": np.zeros(8), "com": np.zeros(8)}
    vol = {"sem": np.zeros(8), "com": np.zeros(8)}
    por_drv, por_reg, vol_drv, vol_reg = {}, {k: {"sem": np.zeros(8), "com": np.zeros(8)} for k in REG}, {}, {k: {"sem": np.zeros(8), "com": np.zeros(8)} for k in REG}
    for d in DRV:
        s = sum(rec[d][k][0] for k in REG)
        c = sum(rec[d][k][1] for k in REG)
        por_drv[d] = {"sem": s, "com": c}
        vol_drv[d] = {"sem": s / (preco[d] * idx), "com": c / (preco[d] * idx)}
        for k in REG:
            por_reg[k]["sem"] += rec[d][k][0]
            por_reg[k]["com"] += rec[d][k][1]
            vol_reg[k]["sem"] += rec[d][k][0] / (preco[d] * idx)
            vol_reg[k]["com"] += rec[d][k][1] / (preco[d] * idx)
        for t in ("sem", "com"):
            tot[t] += por_drv[d][t]
            vol[t] += vol_drv[d][t]
    out.update(rec=rec, por_drv=por_drv, por_reg=por_reg, vol_drv=vol_drv, vol_reg=vol_reg, tot=tot, vol=vol)
    out["cresc"] = {t: tot[t] / np.concatenate([[g["rec25"]], tot[t][:-1]]) - 1 for t in tot}
    out["cresc_vol"] = {t: vol[t] / np.concatenate([[vbr25], vol[t][:-1]]) - 1 for t in vol}
    # capacidade e ociosidade (consolidado: exterior parado no volume de 2025)
    ext = P["vc25"] - vbr25
    cap_br = P["cap"] * P["vbr22"] / P["vc22"]
    out.update(ext=ext, cap_br=cap_br)
    out["util_cons"] = {t: (vol[t] + ext) / P["cap"] for t in vol}
    out["util_br"] = {t: vol[t] / cap_br for t in vol}
    out["util_cons_25"] = P["vc25"] / P["cap"]
    # COGS e frete por região (custo por tonelada de 2025 corrigido pelo IPCA)
    fixo25 = P["oc_t"] * vbr25                      # demais custos do CPV do Brasil em 2025, fixos de fábrica
    fixo = fixo25 * idx * (vol["com"] / vbr25) ** P["el_fixo"]
    fixo_sem = fixo25 * idx * (vol["sem"] / vbr25) ** P["el_fixo"]
    out["cpv_t"] = P["mp_t"]
    out["fixo25"] = fixo25
    mb = {}
    for k in REG:
        rcom, vcom = por_reg[k]["com"], vol_reg[k]["com"]
        cpv = vcom * P["mp_t"] * idx + fixo * vcom / vol["com"]
        fr = vcom * FRETE[k] / 1000 * idx
        mb[k] = {"receita": rcom, "volume": vcom, "cpv": cpv, "frete": fr, "mb": 1 - cpv / rcom, "mb_frete": 1 - (cpv + fr) / rcom}
    out["mb_reg"] = mb
    cpv_br = vol["com"] * P["mp_t"] * idx + fixo
    out["mb_br"] = 1 - cpv_br / tot["com"]
    out["mb_br_sem"] = 1 - (vol["sem"] * P["mp_t"] * idx + fixo_sem) / tot["sem"]
    out["mb_br25"] = 1 - (vbr25 * P["mp_t"] + fixo25) / g["rec25"]
    out["mb_resina"] = {s: 1 - (vol["com"] * P["mp_t"] * (1 + s) * idx + fixo) / tot["com"] for s in (-0.1, 0.1)}  # fixo já semifixo
    out["contrib_drv"] = {d: 1 - P["mp_t"] / preco[d] - P["dvv"] for d in DRV}
    # repasse só pelo IPCA contra o ritmo de 2023-25
    idx_hist = np.array([(1 + P["p_hist"]) ** (a - 2025) for a in ANOS])
    idx_hist2 = np.array([(1 + P["p_hist2"]) ** (a - 2025) for a in ANOS])
    out["rec_hist"] = tot["com"] * idx_hist / idx
    out["custo_ipca"] = out["rec_hist"] - tot["com"]
    out["custo_ipca2"] = tot["com"] * idx_hist2 / idx - tot["com"]
    # incrementais e caixa (das abas)
    inc_rec = g["au_t_inc"] + g["ir_t_inc"] + g["bu_isan"] + g["bu_iinc"]
    eb_inc = g["au_t_eb"] + g["ir_t_eb"] + g["bu_eb"]
    lu_inc = g["au_t_lu"] + g["ir_t_lu"] + g["bu_lu"]
    giro = g["au_t_gi"] + g["au_t_pz"] + g["ir_t_gi"] + g["ir_t_pz"] + g["bu_pz"]
    cx = g["au_t_cx"] + g["ir_t_cx"] + g["bu_cx"]
    out.update(inc_rec=inc_rec, eb_inc=eb_inc, lu_inc=lu_inc, giro=giro, cx=cx, acum=np.cumsum(cx))
    out["vpl_drv"] = {"Autoconstrução": g["au_vpl"], "Irrigação": g["ir_vpl"], "Saneamento + incorporadoras (Build_Up_Receita)": g["bu_vpl"]}
    out["vpl"] = float((cx * fator).sum())
    eb_sem = tot["sem"] * g["mg_ebitda"]
    out["eb_sem"], out["eb_com"] = eb_sem, eb_sem + eb_inc
    out["mg_com"] = out["eb_com"] / tot["com"]
    # dias de prazo: receita que recebe +9 dias / receita Brasil
    rp = g["bu_rp_san"] + g["bu_rp_inc"]
    rp_ne = rec["Autoconstrução"]["Nordeste"][1] * 0.5
    out["pmr_com"] = g["pmr"] + P["dias"] * (rp * idx + rp_ne) / tot["com"]
    return out


def tir(f):
    lo, hi = -0.99, 10.0
    v = lambda x: sum(c / (1 + x) ** (i + 1) for i, c in enumerate(f))
    if v(lo) * v(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if v(lo) * v(mid) <= 0 else (mid, hi)
    return mid


# --------------------------- operações da aba ---------------------------
M1 = r"#,##0.0;\-#,##0.0;\-"
M2 = r"#,##0.00;\-#,##0.00;\-"
I0 = r"#,##0;\-#,##0;\-"
P1 = "0.0%"


class Aba:
    def __init__(self):
        self.ops, self.r, self.n = [], 2, {}

    def put(self, a, v, fmt=None, b=False, hdr=False, inp=False):
        o = {"a": a}
        if isinstance(v, str) and v.startswith("="):
            o["f"] = v
        else:
            o["v"] = v
        if fmt:
            o["fmt"] = fmt
        if b or hdr:
            o["b"] = True
        if hdr:
            o["hdr"] = True
        if inp:
            o["inp"] = True
        self.ops.append(o)

    def header(self, titulo, anos=True, extra="2026-33"):
        self.put(f"B{self.r}", titulo, hdr=True)
        if anos:
            self.put(f"C{self.r}", "2025A", hdr=True)
            for c, a in zip(YP, ANOS):
                self.put(f"{c}{self.r}", f"{a}E", hdr=True)
            self.put(f"L{self.r}", extra, hdr=True)
        else:
            self.put(f"C{self.r}", "Valor", hdr=True)
            self.put(f"D{self.r}", "Fonte", hdr=True)
        self.r += 2

    def prem(self, nome, rot, v, fmt, fonte, inp=True):
        self.put(f"B{self.r}", rot, b=True)
        self.put(f"C{self.r}", v, fmt=fmt, inp=inp and not (isinstance(v, str) and v.startswith("=")))
        self.put(f"D{self.r}", fonte)
        self.n[nome] = f"$C${self.r}"
        self.r += 1

    def linha(self, nome, rot, c25, proj, fmt, total=None, b=False):
        self.put(f"B{self.r}", rot, b=True)
        if c25 is not None:
            self.put(f"C{self.r}", c25, fmt=fmt, b=b)
        for c, v in zip(YP, proj):
            if v is not None:
                self.put(f"{c}{self.r}", v, fmt=fmt, b=b)
        if total == "sum":
            self.put(f"L{self.r}", f"=SUM(D{self.r}:K{self.r})", fmt=fmt, b=b)
        elif total == "cagr":
            self.put(f"L{self.r}", f"=(K{self.r}/C{self.r})^(1/8)-1", fmt=P1, b=b)
        elif total:
            self.put(f"L{self.r}", total, fmt=fmt, b=b)
        self.n[nome] = str(self.r)
        self.r += 1
        return self.r - 1


def monta():
    s = Aba()
    N = s.n
    s.put("B1", "Teses_Brasil — build-up da receita Brasil, volume, ociosidade e premissas do modelo (F56) · R$ mi nominais, salvo indicação · [est] a partir de 2026", b=True)
    # Bloco 1
    s.header("1 · Premissas gerais", anos=False)
    s.prem("rec25", "Receita Brasil 2025 [R$ mi]", "=Modelo!G18/1000", M1, "DFP 2025, segmento Brasil")
    for k, rot in [("mix_auto", "Mix: autoconstrução e reforma (balcão)"), ("mix_inc", "Mix: incorporadoras"), ("mix_san", "Mix: saneamento"), ("mix_irr", "Mix: irrigação")]:
        v, fmt, fonte = PREM[k]
        s.prem(k, rot, v, fmt, fonte)
    s.prem("mix_chk", "Checagem: Σ mix − 100% (deve ser 0)", f"={N['mix_auto']}+{N['mix_inc']}+{N['mix_san']}+{N['mix_irr']}-1", "0.000", "", inp=False)
    s.prem("mg", "Margem EBITDA da base (sem decisão)", "=Modelo!G45", P1, "Modelo!G45 do grupo (EBITDA 2025 ÷ receita)")
    s.prem("ir", "IR e CSLL", "=Modelo!G14", P1, "Modelo!G14")
    s.prem("wacc", "WACC", "=WACC!E37", "0.00%", "aba WACC")
    rot = {"vbr22": "Volume Brasil 2022 [kt]", "vc22": "Volume consolidado 2022 [kt]", "vc25": "Volume consolidado 2025 [kt]",
           "rel_san": "Preço do tubo de saneamento ÷ predial", "rel_irr": "Preço do tubo de irrigação ÷ predial", "cap": "Capacidade teórica consolidada [kt]",
           "umax": "Utilização máxima já operada (gatilho de capex)", "mp_t": "Matéria-prima por tonelada 2025 [R$ mil/t]", "oc_t": "Demais custos do CPV por tonelada 2025 [R$ mil/t]",
           "dvv": "Despesas variáveis de vendas / receita", "san_sse": "Sul e Sudeste no saneamento", "inv25": "Investimento em saneamento 7 UF 2025 [R$ bi] [est]",
           "inc_sse": "Sul e Sudeste em incorporadoras", "inc_se": "Sudeste dentro do S+SE em incorporadoras", "share_inc": "Share da Tigre em incorporadoras 2025",
           "g_resto": "Crescimento real de saneamento e incorporadoras no NE, CO e N", "p_hist": "Preço por tonelada da Tigre 2023-2025, a.a. (contrafactual)", "p_hist2": "Preço por tonelada da Tigre 2021-2025, a.a. (contrafactual)",
           "dias": "Dias de prazo a mais (frentes que recebem)", "el_fixo": "Elasticidade do custo fixo ao volume"}
    for k, rt in rot.items():
        v, fmt, fonte = PREM[k]
        s.prem(k, rt, v, fmt, fonte)
    s.prem("vbr25", "Volume Brasil 2025 [kt] [est]", f"={N['vbr22']}*{N['vc25']}/{N['vc22']}", "0.0", "volume Brasil 2022 × variação do consolidado 2022 → 2025 [A PRODUZIR: volume Brasil publicado]", inp=False)
    s.prem("r_auto", "Receita 2025: autoconstrução", f"={N['rec25']}*{N['mix_auto']}", M1, "conta", inp=False)
    s.prem("r_inc", "Receita 2025: incorporadoras", f"={N['rec25']}*{N['mix_inc']}", M1, "conta", inp=False)
    s.prem("r_san", "Receita 2025: saneamento", f"={N['rec25']}*{N['mix_san']}", M1, "conta", inp=False)
    s.prem("r_irr", "Receita 2025: irrigação", f"={N['rec25']}*{N['mix_irr']}", M1, "conta", inp=False)
    s.prem("p_pred", "Preço predial 2025 [R$ mil/t] (balcão e incorporadoras)",
           f"=({N['r_auto']}+{N['r_inc']}+{N['r_san']}/{N['rel_san']}+{N['r_irr']}/{N['rel_irr']})/{N['vbr25']}", M2,
           "calibrado para os quatro drivers somarem o volume Brasil 2025", inp=False)
    s.prem("p_san", "Preço do saneamento 2025 [R$ mil/t]", f"={N['p_pred']}*{N['rel_san']}", M2, "", inp=False)
    s.prem("p_irr", "Preço da irrigação 2025 [R$ mil/t]", f"={N['p_pred']}*{N['rel_irr']}", M2, "", inp=False)
    s.prem("p_br", "Preço médio Brasil 2025 [R$ mil/t]", f"={N['rec25']}/{N['vbr25']}", M2, "receita ÷ volume Brasil", inp=False)
    s.prem("cap_br", "Capacidade atribuída ao Brasil [kt] [est]", f"={N['cap']}*{N['vbr22']}/{N['vc22']}", "0.0", "mesmo peso do Brasil no volume de 2022", inp=False)
    s.prem("ext", "Volume do exterior, mantido no nível de 2025 [kt]", f"={N['vc25']}-{N['vbr25']}", "0.0", "consolidado − Brasil; não mexe nas abas dos colegas", inp=False)
    s.r += 1
    s.header("Índices", extra="")
    ip = s.linha("ipca", "IPCA", None, [f"=Macro!{c}6" for c in "HIJKLMNO"], P1)
    ix = s.linha("idx", "Índice de preço do tubo (2025 = 1)", 1, [f"=C{s.r}*(1+D{ip})"] + [f"={chr(ord(c) - 1)}{s.r}*(1+{c}{ip})" for c in YP[1:]], M2)
    s.linha("ano", "Anos desde 2025", 0, [a - 2025 for a in ANOS], I0)
    wse = s.linha("w_se", "Sudeste no investimento em saneamento do S+SE", f"=SUM(Tese_Brasil1!C23:C26)/Tese_Brasil1!C30",
                  [f"=SUM(Tese_Brasil1!{SRC[c]}23:{SRC[c]}26)/Tese_Brasil1!{SRC[c]}30" for c in YP], P1)
    s.r += 1

    # Bloco 2 — build-up
    s.header("2 · Build-up da receita por driver e região [R$ mi]", extra="CAGR 25-33")
    lin_sem, lin_com = {d: {} for d in DRV}, {d: {} for d in DRV}
    rest_rate = f"(1+{N['g_resto']})*(1+{{c}}{ip})"
    for d in DRV:
        s.put(f"B{s.r}", d, hdr=True)
        s.r += 1
        for k in REG:
            if d in ("Autoconstrução", "Irrigação"):
                aba, nn, base = ("Tese_Autoconstrucao", N53, N["r_auto"]) if d == "Autoconstrução" else ("Tese_Irrigacao", N55, N["r_irr"])
                tot26 = "+".join(f"{aba}!C{nn['rs_' + kk]}" for kk in REG)
                c25 = f"={base}*{aba}!C{nn['rs_' + k]}/({tot26})"
                sem = [f"={aba}!{SRC[c]}{nn['rs_' + k]}" for c in YP]
                com = [f"={aba}!{SRC[c]}{nn['rc_' + k]}" for c in YP]
            elif d == "Saneamento":
                if k in ("Sudeste", "Sul"):
                    w = lambda c: f"{c}{wse}" if k == "Sudeste" else f"(1-{c}{wse})"
                    c25 = f"={N['r_san']}*{N['san_sse']}*{w('C')}"
                    sem = [f"={N['r_san']}*{N['san_sse']}*Build_Up_Receita!{SRC[c]}33/{N['inv25']}*{c}{ix}*{w(c)}" for c in YP]
                    com = [f"={c}{{sem}}+Build_Up_Receita!{SRC[c]}36*{w(c)}" for c in YP]
                else:
                    c25 = f"={N['r_san']}*(1-{N['san_sse']})*{SAN_REST[k]}"
                    sem = [f"=C{{r}}*(1+{N['g_resto']})*(1+D{ip})"] + [f"={chr(ord(c) - 1)}{{r}}*(1+{N['g_resto']})*(1+{c}{ip})" for c in YP[1:]]
                    com = [f"={c}{{sem}}" for c in YP]
            else:  # incorporadoras
                if k in ("Sudeste", "Sul"):
                    w = N["inc_se"] if k == "Sudeste" else f"(1-{N['inc_se']})"
                    c25 = f"={N['r_inc']}*{N['inc_sse']}*{w}"
                    sem = [f"=Build_Up_Receita!{SRC[c]}42*{N['share_inc']}*Build_Up_Receita!{SRC[c]}32*{w}" for c in YP]
                    com = [f"={c}{{sem}}+Build_Up_Receita!{SRC[c]}44*{w}" for c in YP]
                else:
                    c25 = f"={N['r_inc']}*(1-{N['inc_sse']})*{INC_REST[k]}"
                    sem = [f"=C{{r}}*(1+{N['g_resto']})*(1+D{ip})"] + [f"={chr(ord(c) - 1)}{{r}}*(1+{N['g_resto']})*(1+{c}{ip})" for c in YP[1:]]
                    com = [f"={c}{{sem}}" for c in YP]
            rs = s.r
            s.linha(f"s_{d}_{k}", f"{k}, sem a decisão", c25, [f.format(r=rs) for f in sem], M1, "cagr")
            rc = s.r
            s.linha(f"c_{d}_{k}", f"{k}, com a decisão", f"=C{rs}", [f.format(sem=rs, r=rc) for f in com], M1, "cagr")
            lin_sem[d][k], lin_com[d][k] = rs, rc
        soma = lambda dic: "+".join(f"{{c}}{dic[k]}" for k in REG)
        s.linha(f"ts_{d}", f"{d}, sem a decisão", f"={soma(lin_sem[d]).format(c='C')}", [("=" + soma(lin_sem[d])).format(c=c) for c in YP], M1, "cagr", b=True)
        s.linha(f"tc_{d}", f"{d}, com a decisão", f"={soma(lin_com[d]).format(c='C')}", [("=" + soma(lin_com[d])).format(c=c) for c in YP], M1, "cagr", b=True)
        s.linha(f"cr_{d}", f"{d}, crescimento com a decisão", None, [f"={c}{N['tc_' + d]}/{chr(ord(c) - 1)}{N['tc_' + d]}-1" for c in YP], P1)
        s.r += 1
    s.put(f"B{s.r}", "Brasil", hdr=True)
    s.r += 1
    ts = s.linha("ts", "Receita Brasil sem a decisão", "=" + "+".join(f"C{N['ts_' + d]}" for d in DRV), ["=" + "+".join(f"{c}{N['ts_' + d]}" for d in DRV) for c in YP], M1, "cagr", b=True)
    tc = s.linha("tc", "Receita Brasil com a decisão", "=" + "+".join(f"C{N['tc_' + d]}" for d in DRV), ["=" + "+".join(f"{c}{N['tc_' + d]}" for d in DRV) for c in YP], M1, "cagr", b=True)
    s.linha("tinc", "Receita incremental das decisões", None, [f"={c}{tc}-{c}{ts}" for c in YP], M1, "sum")
    cs = s.linha("crs", "Crescimento anual sem a decisão", None, [f"={c}{ts}/{chr(ord(c) - 1)}{ts}-1" for c in YP], P1)
    cc = s.linha("crc", "Crescimento anual com a decisão", None, [f"={c}{tc}/{chr(ord(c) - 1)}{tc}-1" for c in YP], P1)
    s.linha("trava", "Trava ±20% (1 = ok)", None, [f"=IF(AND(ABS({c}{cs})<=0.2,ABS({c}{cc})<=0.2),1,0)" for c in YP], I0)
    s.linha("alerta", "Alerta fora de −5% a +12% (1 = fora; ver nota)", None, [f"=IF(OR({c}{cc}>0.12,{c}{cc}<-0.05,{c}{cs}>0.12,{c}{cs}<-0.05),1,0)" for c in YP], I0)
    s.linha("chk25", "Checagem: receita 2025 − Modelo (deve ser 0)", f"=C{tc}-{N['rec25']}", [], M2)
    for d in DRV:
        s.linha(f"mix_{d}", f"Mix com a decisão: {d}", f"=C{N['tc_' + d]}/C{tc}", [f"={c}{N['tc_' + d]}/{c}{tc}" for c in YP], P1)
    s.r += 1
    s.header("Receita por região, com a decisão [R$ mi]", extra="CAGR 25-33")
    for k in REG:
        s.linha(f"rg_{k}", k, "=" + "+".join(f"C{lin_com[d][k]}" for d in DRV), ["=" + "+".join(f"{c}{lin_com[d][k]}" for d in DRV) for c in YP], M1, "cagr")
    s.linha("rg_chk", "Checagem: Σ regiões − Brasil (deve ser 0)", "=" + "+".join(f"C{N['rg_' + k]}" for k in REG) + f"-C{tc}",
            ["=" + "+".join(f"{c}{N['rg_' + k]}" for k in REG) + f"-{c}{tc}" for c in YP], M2)
    for k in REG:
        s.linha(f"rgp_{k}", f"Peso na receita Brasil: {k}", f"=C{N['rg_' + k]}/C{tc}", [f"={c}{N['rg_' + k]}/{c}{tc}" for c in YP], P1)
    s.r += 1

    # Bloco 3 — volume
    s.header("3 · Do real à tonelada [kt]: volume = receita ÷ (preço do driver 2025 × índice do IPCA)", extra="CAGR 25-33")
    pr = {"Autoconstrução": N["p_pred"], "Incorporadoras": N["p_pred"], "Saneamento": N["p_san"], "Irrigação": N["p_irr"]}
    for t, pref in (("sem", "ts_"), ("com", "tc_")):
        for d in DRV:
            s.linha(f"v{t}_{d}", f"{d}, {t} a decisão", f"=C{N[pref + d]}/({pr[d]}*C{ix})", [f"={c}{N[pref + d]}/({pr[d]}*{c}{ix})" for c in YP], M1, "cagr")
        s.linha(f"v{t}", f"Volume Brasil {t} a decisão", "=" + "+".join(f"C{N['v' + t + '_' + d]}" for d in DRV),
                ["=" + "+".join(f"{c}{N['v' + t + '_' + d]}" for d in DRV) for c in YP], M1, "cagr", b=True)
    s.linha("vchk", "Checagem: volume Brasil 2025 − premissa (deve ser 0)", f"=C{N['vcom']}-{N['vbr25']}", [], M2)
    s.linha("cr_vol", "Crescimento do volume com a decisão", None, [f"={c}{N['vcom']}/{chr(ord(c) - 1)}{N['vcom']}-1" for c in YP], P1)
    s.linha("cr_rec", "Crescimento da receita com a decisão (para comparar)", None, [f"={c}{cc}" for c in YP], P1)
    for k in REG:
        s.linha(f"vr_{k}", f"Volume com a decisão: {k}", "=" + "+".join(f"C{lin_com[d][k]}/({pr[d]}*C{ix})" for d in DRV),
                ["=" + "+".join(f"{c}{lin_com[d][k]}/({pr[d]}*{c}{ix})" for d in DRV) for c in YP], M1)
    s.r += 1

    # Bloco 4 — capacidade e ociosidade
    s.header("4 · Capacidade e ociosidade", extra="")
    s.linha("cap", "Capacidade teórica consolidada [kt]", f"={N['cap']}", [f"={N['cap']}" for c in YP], M1)
    s.linha("vext", "Volume do exterior [kt] (mantido)", f"={N['ext']}", [f"={N['ext']}" for c in YP], M1)
    for t in ("sem", "com"):
        s.linha(f"uc_{t}", f"Utilização consolidada {t} a decisão", f"=(C{N['v' + t]}+C{N['vext']})/C{N['cap']}",
                [f"=({c}{N['v' + t]}+{c}{N['vext']})/{c}{N['cap']}" for c in YP], P1, b=t == "com")
        s.linha(f"oc_{t}", f"Ociosidade consolidada {t} a decisão", f"=1-C{N['uc_' + t]}", [f"=1-{c}{N['uc_' + t]}" for c in YP], P1, b=t == "com")
    s.linha("ub_com", "Utilização da capacidade atribuída ao Brasil, com a decisão [est]", f"=C{N['vcom']}/{N['cap_br']}", [f"={c}{N['vcom']}/{N['cap_br']}" for c in YP], P1)
    s.linha("gatilho", "Gatilho de capex: utilização acima do pico do 3T24 (1 = dispara)", None, [f"=IF({c}{N['uc_com']}>{N['umax']},1,0)" for c in YP], I0)
    s.linha("folga", "Folga até o pico do 3T24 [kt]", f"={N['umax']}*C{N['cap']}-C{N['vcom']}-C{N['vext']}",
            [f"={N['umax']}*{c}{N['cap']}-{c}{N['vcom']}-{c}{N['vext']}" for c in YP], M1)
    s.r += 1

    # Bloco 5 — COGS e frete por região
    s.header("5 · Receita, COGS e frete por região, com a decisão", extra="")
    s.prem("fixo25", "CPV fixo de fábrica do Brasil 2025 [R$ mi]", f"={N['oc_t']}*{N['vbr25']}", M1, "demais custos do CPV por tonelada × volume Brasil 2025; corrigido pelo IPCA, não cresce com o volume", inp=False)
    for k, f in FRETE.items():
        s.prem(f"fr_{k}", f"Frete até a demanda, {k} [R$/t]", f, I0, "Excel_Trainee_Tigre, Mercado_geografia!D18:D22 (OSRM + ANTT)")
    s.r += 1
    for k in REG:
        s.put(f"B{s.r}", k, hdr=True)
        s.r += 1
        cp = s.linha(f"cpv_{k}", "CPV (matéria-prima por tonelada + fixo pelo peso no volume)",
                     f"=C{N['vr_' + k]}*{N['mp_t']}*C{ix}+{N['fixo25']}*C{ix}*(C{N['vcom']}/{N['vbr25']})^{N['el_fixo']}*C{N['vr_' + k]}/C{N['vcom']}",
                     [f"={c}{N['vr_' + k]}*{N['mp_t']}*{c}{ix}+{N['fixo25']}*{c}{ix}*({c}{N['vcom']}/{N['vbr25']})^{N['el_fixo']}*{c}{N['vr_' + k]}/{c}{N['vcom']}" for c in YP], M1)
        fr = s.linha(f"fre_{k}", "Frete", f"=C{N['vr_' + k]}*{N['fr_' + k]}/1000*C{ix}", [f"={c}{N['vr_' + k]}*{N['fr_' + k]}/1000*{c}{ix}" for c in YP], M1)
        s.linha(f"mb_{k}", "Margem bruta", f"=1-C{cp}/C{N['rg_' + k]}", [f"=1-{c}{cp}/{c}{N['rg_' + k]}" for c in YP], P1)
        s.linha(f"mbf_{k}", "Margem depois do frete", f"=1-(C{cp}+C{fr})/C{N['rg_' + k]}", [f"=1-({c}{cp}+{c}{fr})/{c}{N['rg_' + k]}" for c in YP], P1)
    s.put(f"B{s.r}", "Brasil", hdr=True)
    s.r += 1
    cpb = s.linha("cpv_br", "CPV Brasil", "=" + "+".join(f"C{N['cpv_' + k]}" for k in REG), ["=" + "+".join(f"{c}{N['cpv_' + k]}" for k in REG) for c in YP], M1, b=True)
    s.linha("mb_br", "Margem bruta Brasil [est] (consolidado 2025: 41,8%)", f"=1-C{cpb}/C{tc}", [f"=1-{c}{cpb}/{c}{tc}" for c in YP], P1, b=True)
    for sh, nome in ((0.1, "mb_r_up"), (-0.1, "mb_r_dn")):
        s.linha(nome, f"Margem bruta Brasil com resina {'+' if sh > 0 else '−'}10%", None,
                [f"=1-({c}{N['vcom']}*{N['mp_t']}*{1 + sh}*{c}{ix}+{N['fixo25']}*{c}{ix}*({c}{N['vcom']}/{N['vbr25']})^{N['el_fixo']})/{c}{tc}" for c in YP], P1)
    s.linha("mb_sem", "Margem bruta Brasil sem a decisão (para ver a diluição do fixo)", f"=C{N['mb_br']}",
            [f"=1-({c}{N['vsem']}*{N['mp_t']}*{c}{ix}+{N['fixo25']}*{c}{ix}*({c}{N['vsem']}/{N['vbr25']})^{N['el_fixo']})/{c}{ts}" for c in YP], P1)
    for d in DRV:
        prd = {"Autoconstrução": N["p_pred"], "Incorporadoras": N["p_pred"], "Saneamento": N["p_san"], "Irrigação": N["p_irr"]}[d]
        s.linha(f"ctb_{d}", f"Contribuição por tonelada: {d} (preço − matéria-prima − desp. variáveis)", f"=1-{N['mp_t']}/{prd}-{N['dvv']}", [], P1)
    s.r += 1

    # Bloco 6 — repasse só pelo IPCA
    s.header("6 · O custo de repassar preço só pelo IPCA", extra="2026-33")
    ih = s.linha("idx_hist", "Índice de preço no ritmo de 2023-2025", 1, [f"=(1+{N['p_hist']})^{c}{N['ano']}" for c in YP], M2)
    rh = s.linha("rec_hist", "Receita Brasil com o preço no ritmo de 2023-2025 (mesmo volume)", None, [f"={c}{tc}*{c}{ih}/{c}{ix}" for c in YP], M1, "sum")
    s.linha("custo_ipca", "Receita que o repasse só pelo IPCA deixa de ganhar (+) ou ganha (−)", None, [f"={c}{rh}-{c}{tc}" for c in YP], M1, "sum", b=True)
    s.linha("custo_ipca_l", "Mesmo efeito no lucro, depois de IR", None, [f"=({c}{rh}-{c}{tc})*(1-{N['ir']})" for c in YP], M1, "sum")
    ih2 = s.linha("idx_hist2", "Índice de preço no ritmo de 2021-2025", 1, [f"=(1+{N['p_hist2']})^{c}{N['ano']}" for c in YP], M2)
    s.linha("custo_ipca2", "Receita contra o ritmo de 2021-2025 (+ deixa de ganhar; − ganha)", None, [f"={c}{tc}*{c}{ih2}/{c}{ix}-{c}{tc}" for c in YP], M1, "sum", b=True)
    s.linha("prot", "Receita que as decisões ganham ou protegem (comparar)", None, [f"={c}{N['tinc']}" for c in YP], M1, "sum")
    s.r += 1

    # Bloco 7 — capital de giro e prazo
    s.header("7 · Capital de giro e prazo (das abas das teses)", extra="2026-33")
    g1 = s.linha("g_au", "Autoconstrução: capital de giro e prazo do NE", None, [f"=Tese_Autoconstrucao!{SRC[c]}{N53['t_gi']}+Tese_Autoconstrucao!{SRC[c]}{N53['t_pz']}" for c in YP], M1, "sum")
    g2 = s.linha("g_ir", "Irrigação: capital de giro", None, [f"=Tese_Irrigacao!{SRC[c]}{N55['t_gi']}+Tese_Irrigacao!{SRC[c]}{N55['t_pz']}" for c in YP], M1, "sum")
    g3 = s.linha("g_san", "Saneamento: prazo e capital de giro", None, [f"=Build_Up_Receita!{SRC[c]}39" for c in YP], M1, "sum")
    g4 = s.linha("g_inc", "Incorporadoras: prazo e capital de giro", None, [f"=Build_Up_Receita!{SRC[c]}47" for c in YP], M1, "sum")
    gt = s.linha("g_tot", "Caixa preso pelas decisões", None, [f"={c}{g1}+{c}{g2}+{c}{g3}+{c}{g4}" for c in YP], M1, "sum", b=True)
    s.linha("g_ac", "Acumulado", None, [f"=D{gt}"] + [f"={chr(ord(c) - 1)}{s.r}+{c}{gt}" for c in YP[1:]], M1)
    s.linha("pmr", "PMR do Brasil com o prazo [dias] (2025: Modelo!G123)", "=Modelo!G123",
            [f"=Modelo!G123+{N['dias']}*((Build_Up_Receita!C19+Build_Up_Receita!C28)*{c}{ix}+{c}{lin_com['Autoconstrução']['Nordeste']}*Tese_Autoconstrucao!{N53['eleg']})/{c}{tc}" for c in YP], "0.0")
    s.linha("pme", "PME [dias de CPV] (2025, mantido)", "=Modelo!G126", ["=Modelo!G126" for c in YP], "0.0")
    s.linha("pmp", "PMP [dias de CPV] (2025, mantido)", "=Modelo!G129", ["=Modelo!G129" for c in YP], "0.0")
    s.r += 1

    # Bloco 8 — DRE, DFC e BP do Brasil
    s.header("8 · Premissas da DRE, DFC e BP do Brasil", extra="2026-33")
    s.linha("dre_rec", "Receita Brasil com a decisão", f"=C{tc}", [f"={c}{tc}" for c in YP], M1, "sum", b=True)
    s.linha("dre_cr", "Crescimento", None, [f"={c}{cc}" for c in YP], P1)
    s.linha("dre_cpv", "CPV (custo por tonelada × volume)", f"=-C{cpb}", [f"=-{c}{cpb}" for c in YP], M1, "sum")
    s.linha("dre_mb", "Margem bruta", f"=C{N['mb_br']}", [f"={c}{N['mb_br']}" for c in YP], P1)
    s.linha("dre_dvv", "Despesas variáveis de vendas", f"=-C{tc}*{N['dvv']}", [f"=-{c}{tc}*{N['dvv']}" for c in YP], M1, "sum")
    ebs = s.linha("dre_ebs", "EBITDA sem a decisão (base × margem da base)", f"=C{ts}*{N['mg']}", [f"={c}{ts}*{N['mg']}" for c in YP], M1, "sum")
    ebi = s.linha("dre_ebi", "EBITDA incremental das decisões",
                  None, [f"=Tese_Autoconstrucao!{SRC[c]}{N53['t_eb']}+Tese_Irrigacao!{SRC[c]}{N55['t_eb']}+Build_Up_Receita!{SRC[c]}50" for c in YP], M1, "sum")
    ebc = s.linha("dre_ebc", "EBITDA Brasil com a decisão", f"=C{ebs}", [f"={c}{ebs}+{c}{ebi}" for c in YP], M1, "sum", b=True)
    s.linha("dre_mg", "Margem EBITDA com a decisão", f"=C{ebc}/C{tc}", [f"={c}{ebc}/{c}{tc}" for c in YP], P1)
    s.linha("dre_lu", "Lucro incremental das decisões",
            None, [f"=Tese_Autoconstrucao!{SRC[c]}{N53['t_lu']}+Tese_Irrigacao!{SRC[c]}{N55['t_lu']}+Build_Up_Receita!{SRC[c]}51" for c in YP], M1, "sum")
    cxl = s.linha("dre_cx", "Caixa incremental das decisões",
                  None, [f"=Tese_Autoconstrucao!{SRC[c]}{N53['t_cx']}+Tese_Irrigacao!{SRC[c]}{N55['t_cx']}+Build_Up_Receita!{SRC[c]}53" for c in YP], M1, "sum", b=True)
    s.linha("dre_ac", "Caixa incremental acumulado", None, [f"=D{cxl}"] + [f"={chr(ord(c) - 1)}{s.r}+{c}{cxl}" for c in YP[1:]], M1)
    fd = s.linha("fd", "Fator de desconto", None, [f"=1/(1+{N['wacc']})^{c}{N['ano']}" for c in YP], "0.000")
    s.linha("capex_m", "Capex de manutenção (% da receita, Modelo!116)", "=Modelo!G116", ["=Modelo!G116" for c in YP], P1)
    s.linha("capex_c", "Capex de capacidade (só com o gatilho do bloco 4)", None, [f"=IF({c}{N['gatilho']}=1,\"rever\",0)" for c in YP], I0)
    s.r += 1

    # Bloco 9 — síntese
    s.header("9 · Síntese e checagens", anos=False)
    s.prem("vpl", "VPL do conjunto Brasil 2026-2033 (sem valor terminal)", f"=SUMPRODUCT(D{cxl}:K{cxl},D{fd}:K{fd})", M1, "soma das teses", inp=False)
    s.prem("vpl_au", "VPL autoconstrução (Tese_Autoconstrucao)", f"=Tese_Autoconstrucao!{N53['vpl']}", M1, "", inp=False)
    s.prem("vpl_ir", "VPL irrigação (Tese_Irrigacao)", f"=Tese_Irrigacao!{N55['vpl']}", M1, "", inp=False)
    s.prem("vpl_bu", "VPL saneamento + incorporadoras (Build_Up_Receita!E61)", "=Build_Up_Receita!E61", M1, "", inp=False)
    s.prem("chk_vpl", "Checagem: VPL − Σ VPL das teses (deve ser 0)", f"={N['vpl']}-{N['vpl_au']}-{N['vpl_ir']}-{N['vpl_bu']}", M2, "", inp=False)
    s.prem("tir", "TIR do conjunto", f"=IFERROR(IRR(D{cxl}:K{cxl}),\"n.a.\")", P1, "", inp=False)
    s.prem("cagr", "CAGR da receita Brasil 2025-2033, com a decisão", f"=L{tc}", P1, "", inp=False)
    s.prem("oc25", "Ociosidade consolidada 2025", f"=C{N['oc_com']}", P1, "", inp=False)
    s.prem("oc33", "Ociosidade consolidada 2033, com a decisão", f"=K{N['oc_com']}", P1, "", inp=False)
    s.prem("gat", "Anos com gatilho de capex disparado", f"=SUM(D{N['gatilho']}:K{N['gatilho']})", I0, "deve ser 0 sem capex escrito", inp=False)
    s.prem("trv", "Anos fora da trava ±20%", f"=8-SUM(D{N['trava']}:K{N['trava']})", I0, "deve ser 0", inp=False)
    s.prem("alr", "Anos no alerta (fora de −5% a +12%)", f"=SUM(D{N['alerta']}:K{N['alerta']})", I0, "explicar na nota", inp=False)
    s.prem("giro_tot", "Caixa preso pelo prazo e capital de giro, 2026-2033", f"=L{gt}", M1, "", inp=False)
    s.prem("ipca_tot", "Receita do repasse só pelo IPCA contra o ritmo de 2023-25, 2026-2033", f"=L{N['custo_ipca']}", M1, "+ = deixa de ganhar", inp=False)
    s.prem("ipca_tot2", "Receita do repasse só pelo IPCA contra o ritmo de 2021-25, 2026-2033", f"=L{N['custo_ipca2']}", M1, "− = ganha", inp=False)
    s.r += 1
    s.put(f"B{s.r}", "Notas: (1) saneamento e incorporadoras: incremental do Build_Up_Receita (o conjunto do grupo); base sem decisão calibrada na receita de 2025. "
                    "(2) O saneamento sem decisão cresce com o investimento das 7 UF (pico da Sabesp em 2026), por isso 2026 entra no alerta. "
                    "(3) Volume e capacidade do Brasil são estimados a partir de 2022, último ano com volume por segmento.")
    return s


def main():
    g = le_grupo()
    r = calcula(g)
    r["tir"] = tir(list(r["cx"]))
    s = monta()
    spec = {"aba": "Teses_Brasil", "ops": s.ops, "tabelas": [], "nomes": s.n, "larguras": {"A": 2, "B": 58, "C:L": 10}}
    (OUTD / "teses_brasil_grupo.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

    def L(a):
        return [float(x) for x in a]
    out = {
        "r25": r["r25"], "vbr25": r["vbr25"], "preco": r["preco"], "mp_t": r["cpv_t"], "ext": r["ext"], "cap_br": r["cap_br"],
        "tot": {k: L(v) for k, v in r["tot"].items()}, "vol": {k: L(v) for k, v in r["vol"].items()},
        "cresc": {k: L(v) for k, v in r["cresc"].items()}, "cresc_vol": {k: L(v) for k, v in r["cresc_vol"].items()},
        "por_drv": {d: {k: L(v) for k, v in x.items()} for d, x in r["por_drv"].items()},
        "por_reg": {d: {k: L(v) for k, v in x.items()} for d, x in r["por_reg"].items()},
        "vol_drv": {d: {k: L(v) for k, v in x.items()} for d, x in r["vol_drv"].items()},
        "vol_reg": {d: {k: L(v) for k, v in x.items()} for d, x in r["vol_reg"].items()},
        "reg25": r["reg25"], "util_cons": {k: L(v) for k, v in r["util_cons"].items()}, "util_br": {k: L(v) for k, v in r["util_br"].items()},
        "util_cons_25": r["util_cons_25"], "mb_br": L(r["mb_br"]), "mb_br25": r["mb_br25"], "mb_resina": {str(k): L(v) for k, v in r["mb_resina"].items()},
        "mb_reg": {k: {kk: L(vv) for kk, vv in v.items()} for k, v in r["mb_reg"].items()},
        "custo_ipca": L(r["custo_ipca"]), "custo_ipca2": L(r["custo_ipca2"]), "mb_br_sem": L(r["mb_br_sem"]), "fixo25": r["fixo25"], "contrib_drv": r["contrib_drv"], "rec_hist": L(r["rec_hist"]), "inc_rec": L(r["inc_rec"]), "eb_inc": L(r["eb_inc"]), "lu_inc": L(r["lu_inc"]),
        "giro": L(r["giro"]), "cx": L(r["cx"]), "acum": L(r["acum"]), "vpl": r["vpl"], "vpl_drv": r["vpl_drv"], "tir": r["tir"],
        "eb_sem": L(r["eb_sem"]), "eb_com": L(r["eb_com"]), "mg_com": L(r["mg_com"]), "pmr_com": L(r["pmr_com"]), "idx": L(r["idx"]),
        "grupo": {"rec25": g["rec25"], "mg_ebitda": g["mg_ebitda"], "wacc": g["wacc"], "bu_vpl": g["bu_vpl"], "au_vpl": g["au_vpl"], "ir_vpl": g["ir_vpl"],
                  "pmr": g["pmr"], "bu_rp_san": g["bu_rp_san"], "bu_rp_inc": g["bu_rp_inc"]},
    }
    RES.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    f = lambda a: [round(float(x), 1) for x in a]
    print("receita 2025 por driver", {k: round(v, 1) for k, v in r["r25"].items()}, "vol Brasil 2025", round(r["vbr25"], 1), "preços", {k: round(v, 2) for k, v in r["preco"].items()})
    print("receita sem", f(r["tot"]["sem"])); print("receita com", f(r["tot"]["com"]))
    print("cresc sem", [round(x * 100, 1) for x in r["cresc"]["sem"]]); print("cresc com", [round(x * 100, 1) for x in r["cresc"]["com"]])
    for d in DRV:
        print(d, "com", f(r["por_drv"][d]["com"]), "sem", f(r["por_drv"][d]["sem"]))
    for k in REG:
        print(k, f(r["por_reg"][k]["com"]))
    print("vol sem", f(r["vol"]["sem"])); print("vol com", f(r["vol"]["com"]))
    print("util cons com", [round(x * 100, 1) for x in r["util_cons"]["com"]], "2025", round(r["util_cons_25"] * 100, 1))
    print("mb br", [round(x * 100, 1) for x in r["mb_br"]], "2025", round(r["mb_br25"] * 100, 1))
    print("mb regiao 2033", {k: (round(v["mb"][-1] * 100, 1), round(v["mb_frete"][-1] * 100, 1)) for k, v in r["mb_reg"].items()})
    print("custo ipca 23-25", f(r["custo_ipca"]), round(sum(r["custo_ipca"]), 1), "21-25", f(r["custo_ipca2"]), round(sum(r["custo_ipca2"]), 1))
    print("mb sem", [round(x * 100, 1) for x in r["mb_br_sem"]], "contrib", {k: round(v * 100, 1) for k, v in r["contrib_drv"].items()}, "fixo25", round(r["fixo25"], 1))
    print("inc rec", f(r["inc_rec"]), "giro", f(r["giro"]), round(sum(r["giro"]), 1))
    print("cx", f(r["cx"]), "VPL", round(r["vpl"], 1), "TIR", r["tir"], r["vpl_drv"])
    print("eb sem", f(r["eb_sem"]), "eb com", f(r["eb_com"]), "mg com", [round(x * 100, 1) for x in r["mg_com"]])
    print("pmr", [round(x, 1) for x in r["pmr_com"]])


if __name__ == "__main__":
    main()
