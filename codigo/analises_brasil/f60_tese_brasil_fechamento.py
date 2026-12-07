# -*- coding: utf-8 -*-
"""F60 (22/10/2026) — fechamento da Tese Brasil: receita, crescimento, COGS, crescimento do COGS e margem bruta por ano e por região,
ancorados no realizado do 1S26 (ITR 2T26) e no ciclo da resina, com o VPL, os cenários, o tornado e o breakeven refeitos.

O que muda contra a F57 (que segue intacta na Teses_Brasil):
  1. 2026 parte do realizado: 1S26 = R$ 1.453,9 mi (ITR 2T26, nota 24); 2S26 = 2S25 × (1S26 ÷ 1S25) × repasse da resina do 2S.
  2. As decisões entram em vigor em 1/7/2026: cada fluxo das teses anda meio ano (x'_t = ½ x_t + ½ x_t−1). O 1S26 cresceu +6,1% sem elas.
  3. Preço: segue o IPCA (a decisão) mais o repasse de 63% da variação da resina (medido no 2T26: preço Brasil +11,0% com PVC Ásia +40,6%
     e matéria-prima de 42,7% do preço). Ciclo do PVC Ásia (Braskem): pico de 2026 (886,5 na média do ano), volta à média de 2024-1S26 (756,3)
     em 2028 e um ciclo menor em 2031 (metade da amplitude: o pico de 2026 tem o Brent de US$ 104 do 2T26).
  4. COGS = matéria-prima + custo fixo de fábrica. Matéria-prima ÷ receita calibrada no 1S26 (nota 19 do ITR 2T26: 41,4% consolidado,
     40,6% no Brasil pela razão Brasil ÷ consolidado de 2025), movida pela resina com um trimestre de estoque e pelo repasse, e pelo mix
     de toneladas por real da Teses_Brasil. Custo fixo = o semifixo da F57 (IPCA × volume^0,5).
Tudo [est]. Saídas: f60_resultado.json e as operações da aba Tese_Brasil_Final do Excel do grupo.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
sys.path.insert(0, str(Path(__file__).resolve().parent))
import f53_modelo_autoconstrucao as m53  # noqa: E402
import f55_modelo_irrigacao as m55  # noqa: E402
import f57_tese_brasil_final as m57  # noqa: E402

RES = RAIZ / "teses_finais" / "Brasil" / "dados" / "build_up" / "f60_resultado.json"
ANOS = list(range(2026, 2034))
DRV = m57.DRV
REG = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]

# --------------------------- realizado e âncoras (fonte em cada linha) ---------------------------
F = {
    "br_1s25": 1370.177, "br_1s26": 1453.854,            # ITR 2T26, nota 24 (Brasil, 6M25 e 6M26) [R$ mi]
    "br_2t25": 714.132, "br_2t26": 815.434,              # idem, 2T25 e 2T26
    "vol_2t25": 62.366, "vol_2t26": 64.168,              # RA do ITR 2T26 p.26 (consolidado, kt)
    "rec_c25": 4928.547, "mp_c25": 2144.602,             # DFP 2025 (receita e custo de matéria-prima, consolidado)
    "rec_c1s26": 2309.212, "mp_c1s26": 955.176,          # ITR 2T26, nota 19 e RA p.26 (consolidado, 6M26)
    "cpv_c1s26": 1303.086,
    "pvc_24": 774.0, "pvc_25": 685.0, "pvc_1t26": 657.0, "pvc_2t26": 963.0,   # PVC Ásia, US$/t (Braskem, releases 4T24 a 2T26)
    "brent_25": 69.0, "brent_2t26": 104.0,               # Braskem 2T26 (Setor_pvc!B53:E53)
    "estoque_tri": 0.25,                                 # um trimestre de estoque no custo (PME de 89 dias em 2025, DADOS_TIGRE)
    "lag": 0.5,                                          # decisões em vigor a partir de 1/7/2026
    "amp2": 0.5,                                         # amplitude do ciclo de 2031 ÷ a de 2026
    "mp_hist": [3068.451, 3054.941, 2321.016, 2272.240, 2144.602],    # matéria-prima consolidada 2021-25 (DFP; Custo_natureza!B6:F6)
    "rec_hist": [5653.688, 5880.765, 4899.653, 4823.208, 4928.547],   # receita consolidada 2021-25 (DFP; DRE!B6:F6)
    "conv": [0.0, 0.5, 1, 1, 1, 1, 1, 1],                # caminho até a média do ciclo: 2026 realizado, 2027 metade, 2028+ inteiro (autor, 22/10)
}


def lag(x, w=None):
    w = F["lag"] if w is None else w
    x = np.asarray(x, dtype=float)
    return np.concatenate([[(1 - w) * x[0]], (1 - w) * x[1:] + w * x[:-1]])


# --------------------------- VPL das teses com o meio ano de defasagem ---------------------------
def vpl_conjunto_lag(b, k=1.0, dm=0.0, rampa=3, inv=None, g_vgv=None, vgv_mult=1.0, dias=None, wacc=None, g_auto_delta=0.0, w=None):
    wacc_ = b["wacc"] if wacc is None else wacc
    fat = np.array([1 / (1 + wacc_) ** (i + 1) for i in range(8)])
    r = m57.bu_calc(b, k, dm, rampa, inv, g_vgv, vgv_mult, dias, wacc)
    p53 = {"erosao": m53.P["erosao"] * k, "margem": m53.P["margem"] + dm, "wacc": wacc_}
    g53 = {kk: v + g_auto_delta for kk, v in m53.G.items()}
    au = np.array(m53.calcula(p=p53, g=g53)["tot"]["caixa"], dtype=float)
    p55 = {"alvo": m55.P["s0"] + (m55.P["alvo"] - m55.P["s0"]) * k, "margem": m55.P["margem"] + dm, "wacc": wacc_}
    ir = np.array(m55.calcula(p=p55)["tot"]["caixa"], dtype=float)
    partes = {"san": r["san"]["cx"], "inc": r["inc"]["cx"], "auto": au, "irr": ir}
    v = {n: float((lag(cx, w) * fat).sum()) for n, cx in partes.items()}
    return sum(v.values()), v


def calcula():
    o = m57.calcula()
    r, g = o["r56"], o["g"]
    b = m57.le_bu()
    idx = r["idx"]
    fator = r["fator"]
    out = {"F": F}
    # ---- repasse medido e ciclo da resina
    s_mp = m57.m56.PREM["mp_t"][0] * r["vbr25"] / g["rec25"]                     # matéria-prima ÷ receita, Brasil 2025 (modelo)
    p_up = (F["br_2t26"] / F["br_2t25"]) / (F["vol_2t26"] / F["vol_2t25"]) - 1   # preço Brasil 2T26 contra 2T25 (volume consolidado como proxy)
    res_up = F["pvc_2t26"] / F["pvc_25"] - 1
    theta = min(p_up / (s_mp * res_up), 1.0)
    pvc_1s26 = (F["pvc_1t26"] + F["pvc_2t26"]) / 2
    anc = (F["pvc_24"] + F["pvc_25"] + pvc_1s26) / 3
    pico = (F["pvc_1t26"] + 3 * F["pvc_2t26"]) / 4                               # média de 2026 com o 2S no nível do 2T26
    p2 = anc + F["amp2"] * (pico - anc)
    pvc = np.array([pico, (pico + anc) / 2, anc, anc, (anc + p2) / 2, p2, (anc + p2) / 2, anc])
    pvc_prev = np.concatenate([[F["pvc_25"]], pvc[:-1]])
    custo = (1 - F["estoque_tri"]) * pvc + F["estoque_tri"] * pvc_prev           # resina no custo, com um trimestre de estoque
    pf = 1 + theta * s_mp * (pvc / F["pvc_25"] - 1)                              # preço relativo ao IPCA pelo repasse
    out.update(s_mp=s_mp, p_up=p_up, res_up=res_up, theta=theta, anc=anc, pico=pico, pico2=p2, pvc=pvc, custo_pvc=custo, pf=pf)
    # ---- receita
    ts, tc = r["tot"]["sem"], r["tot"]["com"]
    h2_25 = g["rec25"] - F["br_1s25"]
    pf_1s = 1 + theta * s_mp * (pvc_1s26 / F["pvc_25"] - 1)
    pf_2s = 1 + theta * s_mp * (F["pvc_2t26"] / F["pvc_25"] - 1)
    h2_26 = h2_25 * (F["br_1s26"] / F["br_1s25"]) * pf_2s / pf_1s
    sem26 = F["br_1s26"] + h2_26
    sem = ts * (sem26 / ts[0]) * pf / pf[0]
    sem[0] = sem26
    inc = tc - ts
    inc_l = lag(inc) * pf
    com = sem + inc_l
    rec = np.concatenate([[g["rec25"]], com])
    cres = rec[1:] / rec[:-1] - 1
    out.update(h2_26=h2_26, sem=sem, inc_l=inc_l, com=com, rec=rec, cres=cres)
    # ---- volume (toneladas) e mix
    q = (com / pf) / tc                                                          # quantidade contra a F57 (o repasse não é volume)
    vol = r["vol"]["com"] * q
    mix = (r["vol"]["com"] / (tc / idx)) / (r["vbr25"] / g["rec25"])            # toneladas por real a preço de 2025, contra 2025
    # ---- COGS: matéria-prima calibrada no 1S26 + fixo semifixo
    mpr_c1s = F["mp_c1s26"] / F["rec_c1s26"]
    br_c = s_mp / (F["mp_c25"] / F["rec_c25"])
    mpr_ref = mpr_c1s * br_c
    custo_1s = ((1 - F["estoque_tri"]) * F["pvc_1t26"] + F["estoque_tri"] * F["pvc_25"]
                + (1 - F["estoque_tri"]) * F["pvc_2t26"] + F["estoque_tri"] * F["pvc_1t26"]) / 2
    mpr = mpr_ref * (custo / custo_1s) / (pf / pf_1s) * (mix / mix[0])
    mp = mpr * com
    # 2026: 1S realizado e 2S com a resina do 2T26 no custo (3T e 4T a US$ 963)
    mpr_2s = mpr_ref * (F["pvc_2t26"] / custo_1s) / (pf_2s / pf_1s)
    h2 = com[0] - F["br_1s26"]
    mp[0] = mpr_ref * F["br_1s26"] + mpr_2s * h2
    # reversão à média do ciclo (autor, 22/10/2026): a matéria-prima ÷ receita volta à média de 2021-25 da própria Tigre (47,9% no Brasil),
    # oscilando com a resina; a Braskem diz que os spreads de 2025 estão abaixo da média histórica
    alvo = float(np.mean(np.array(F["mp_hist"]) / np.array(F["rec_hist"]))) * br_c
    pf_anc = 1 + theta * s_mp * (anc / F["pvc_25"] - 1)
    conv = np.array(F["conv"], dtype=float)
    ciclo = (custo / anc) / (pf / pf_anc) * (mix / mix[2])
    mp = (1 - conv) * mp + conv * alvo * ciclo * com
    mpr = mp / com
    fixo = o["ebx"]["com"]["fixo"] * q ** 0.5
    cogs = mp + fixo
    cogs25 = o["mp25"] + o["fixo25"]
    cogs_all = np.concatenate([[cogs25], cogs])
    gm = 1 - cogs / com
    gm25 = 1 - cogs25 / g["rec25"]
    # COGS por mercado (de onde vem a receita): toneladas × matéria-prima por kg do mercado (F57), ajustadas para fechar na matéria-prima total
    mpkg = o["mp_t"]
    raw = {d: r["vol_drv"][d]["com"] * q * mpkg[d] * idx * custo / F["pvc_25"] for d in DRV}
    k_aj = mp / sum(raw.values())
    drv = {}
    for d in DRV:
        rec_d = com * r["por_drv"][d]["com"] / tc
        vol_d = r["vol_drv"][d]["com"] * q
        mp_d = raw[d] * k_aj
        fx_d = fixo * vol_d / vol
        drv[d] = {"receita": rec_d, "volume": vol_d, "mp_kg": mpkg[d] * idx * custo / F["pvc_25"] * k_aj, "mp": mp_d, "fixo": fx_d,
                  "cogs": mp_d + fx_d, "mb": 1 - (mp_d + fx_d) / rec_d}
    out.update(drv=drv, k_aj=k_aj, alvo=alvo, pf_anc=pf_anc, ciclo=ciclo, q=q, vol=vol, mix=mix, mpr_ref=mpr_ref, br_c=br_c, mpr=mpr, mp=mp, fixo=fixo, cogs=cogs, cogs_all=cogs_all,
               cres_cogs=cogs_all[1:] / cogs_all[:-1] - 1, gm=gm, gm25=gm25, mpr_c1s=mpr_c1s, custo_1s=custo_1s,
               gm_1s26_br=1 - mpr_ref - fixo[0] / com[0], gm_2s26_br=1 - mpr_2s - fixo[0] / com[0], mpr_2s=mpr_2s)
    # ---- regiões: peso da Teses_Brasil e margem com o diferencial de frete e mix por região (F56 bloco 5)
    reg = {}
    for k in REG:
        w = r["por_reg"][k]["com"] / tc
        mb_diff = r["mb_reg"][k]["mb"] - r["mb_br"]
        reg[k] = {"peso": w, "receita": com * w, "mb": gm + mb_diff}
    out["reg"] = reg
    # ---- EBITDA explícito, sem e com a decisão
    dv_r = o["ebx"]["com"]["dvv"] / tc
    sga = o["ebx"]["com"]["sga"] * q ** 0.5
    ebitda = com - cogs - dv_r * com - sga
    q_s = (sem / pf) / ts
    mp_s = mpr_ref * (custo / custo_1s) / (pf / pf_1s) * ((r["vol"]["sem"] / (ts / idx)) / (r["vbr25"] / g["rec25"]) / mix[0]) * sem
    mp_s[0] = mpr_ref * F["br_1s26"] + mpr_2s * (sem[0] - F["br_1s26"])
    mix_s = (r["vol"]["sem"] / (ts / idx)) / (r["vbr25"] / g["rec25"])
    mp_s = (1 - conv) * mp_s + conv * alvo * (custo / anc) / (pf / pf_anc) * (mix_s / mix[2]) * sem
    eb_sem = sem - mp_s - o["ebx"]["sem"]["fixo"] * q_s ** 0.5 - (o["ebx"]["sem"]["dvv"] / ts) * sem - o["ebx"]["sem"]["sga"] * q_s ** 0.5
    out.update(ebitda=ebitda, mg_ebitda=ebitda / com, eb_sem=eb_sem, eb25=o["eb25"])
    # ---- VPL, cenários, tornado, breakeven
    base, partes = vpl_conjunto_lag(b)
    base0, _ = vpl_conjunto_lag(b, w=0.0)
    v_preco, v_capex = o["vpl_preco"], o["vpl_capex"]
    extra = v_preco + v_capex
    cen = {"bear": vpl_conjunto_lag(b, k=0.5, dm=-0.03, inv=m57.SAN_BEAR, g_vgv=0.03, g_auto_delta=-0.01)[0] + v_capex,
           "base": base + extra,
           "bull": vpl_conjunto_lag(b, k=1.0, dm=0.03, rampa=2, inv=m57.SAN_BULL, g_vgv=0.136)[0] + extra}
    tests = {
        "Ganho de share (±30%)": (dict(k=0.7), dict(k=1.3)),
        "Margem incremental (±3 pontos)": (dict(dm=-0.03), dict(dm=0.03)),
        "Rampa (4 e 2 anos)": (dict(rampa=4), dict(rampa=2)),
        "Investimento em saneamento (bear e bull da F40)": (dict(inv=m57.SAN_BEAR), dict(inv=m57.SAN_BULL)),
        "Lançamentos (3% e 13,6% a.a.)": (dict(g_vgv=0.03), dict(g_vgv=0.136)),
        "Dias de prazo (15 e 6)": (dict(dias=15), dict(dias=6)),
        "WACC (17,5% e 13,5%)": (dict(wacc=0.175), dict(wacc=0.135)),
        "Início da decisão (1/1/2027 e 1/1/2026)": (dict(w=1.0), dict(w=0.0)),
    }
    tor = {n: (vpl_conjunto_lag(b, **lo)[0] + extra, vpl_conjunto_lag(b, **hi)[0] + extra) for n, (lo, hi) in tests.items()}
    tor["Elasticidade de preço (curto prazo de 2025 e média)"] = (base + v_capex + o["preco"]["curto prazo 2025"]["vpl"],
                                                                 base + v_capex + o["preco"]["base (média)"]["vpl"])
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if vpl_conjunto_lag(b, k=mid)[0] + v_capex < 0:
            lo = mid
        else:
            hi = mid
    juros = vpl_conjunto_lag(b, g_auto_delta=-0.005, g_vgv=b["g_vgv"] - 0.01, vgv_mult=0.95)[0] + extra
    out.update(vpl_teses=base, vpl_teses_sem_lag=base0, partes=partes, vpl_preco=v_preco, vpl_capex=v_capex, vpl_total=base + extra,
               cenarios=cen, tornado=tor, breakeven_k=hi, juros=juros, vpl_f57=o["vpl_total"])
    # ---- caixa e ponte
    cx_teses = lag(r["cx"])
    giro = lag(r["giro"])
    cx_tot = cx_teses - o["capex_arr"] + o["preco"]["longo prazo"]["d_cx"]
    i30 = ANOS.index(2030)
    d_eb30 = float(ebitda[i30] - eb_sem[i30])
    capital = float(-giro[: i30 + 1].sum() + o["capex_arr"][: i30 + 1].sum())
    mult = o["cadeias"]["mult"]
    out.update(cx_teses=cx_teses, giro=giro, cx_tot=cx_tot, acum=np.cumsum(cx_tot), capex_arr=o["capex_arr"],
               d_cx_preco=o["preco"]["longo prazo"]["d_cx"],
               ponte={"d_ebitda_2030": d_eb30, "mult": mult, "valor": d_eb30 * mult, "capital": capital, "multiplo_capital": d_eb30 * mult / capital})
    # utilização (consolidada: exterior parado no volume de 2025)
    out["util_cons"] = (vol + r["ext"]) / m57.m56.PREM["cap"][0]
    out["util_br"] = vol / r["cap_br"]
    out["mp25"], out["fixo25"] = o["mp25"], o["fixo25"]
    out["r56"], out["o57"], out["g"] = r, o, g
    return out


def L(a):
    return [float(x) for x in np.asarray(a).ravel()]


def main():
    o = calcula()
    keep = {k: (L(v) if isinstance(v, np.ndarray) else v) for k, v in o.items() if k not in ("r56", "o57", "g", "reg", "drv", "partes", "cenarios", "tornado", "ponte")}
    keep["reg"] = {k: {kk: (L(vv) if isinstance(vv, np.ndarray) else vv) for kk, vv in v.items()} for k, v in o["reg"].items()}
    keep["drv"] = {k: {kk: L(vv) for kk, vv in v.items()} for k, v in o["drv"].items()}
    keep.update(partes=o["partes"], cenarios=o["cenarios"], tornado={k: list(v) for k, v in o["tornado"].items()}, ponte=o["ponte"])
    RES.write_text(json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")
    pr = lambda n, a, m=1, d=1: print(f"{n:30s}", [round(float(x) * m, d) for x in a])
    print(f"repasse θ {o['theta']:.3f} | MP/receita Brasil 2025 {o['s_mp']:.3f} | 1S26 Brasil {o['mpr_ref']:.3f} | âncora {o['anc']:.1f} pico {o['pico']:.1f} pico2 {o['pico2']:.1f}")
    pr("PVC Ásia [US$/t]", o["pvc"], 1, 0)
    pr("receita [R$ mi]", o["rec"])
    pr("crescimento %", o["cres"], 100)
    pr("COGS [R$ mi]", o["cogs_all"])
    pr("crescimento do COGS %", o["cres_cogs"], 100)
    print(f"{'margem bruta %':30s}", round(o["gm25"] * 100, 1), [round(x * 100, 1) for x in o["gm"]])
    pr("EBITDA [R$ mi]", o["ebitda"])
    pr("margem EBITDA %", o["mg_ebitda"], 100)
    for k in REG:
        pr(f"MB {k} %", o["reg"][k]["mb"], 100)
    print("VPL teses", round(o["vpl_teses"], 1), "(sem defasagem", round(o["vpl_teses_sem_lag"], 1), ") preço", round(o["vpl_preco"], 1),
          "capex", round(o["vpl_capex"], 1), "TOTAL", round(o["vpl_total"], 1), "| F57", round(o["vpl_f57"], 1))
    print("partes", {k: round(v, 1) for k, v in o["partes"].items()}, "cenários", {k: round(v, 1) for k, v in o["cenarios"].items()},
          "breakeven", round(o["breakeven_k"], 3), "juros", round(o["juros"], 1))
    pr("caixa acumulado", o["acum"])
    print("ponte", {k: round(v, 2) for k, v in o["ponte"].items()})
    pr("utilização consolidada %", o["util_cons"], 100)
    gera_ops(o)


# --------------------------- aba Tese_Brasil_Final (Excel do grupo) ---------------------------
YC = list("CDEFGHIJK")      # 2025A..2033E
TBN = json.loads((RAIZ / "codigo/analises_brasil/f57_ops/teses_brasil_v2.json").read_text(encoding="utf-8"))["nomes"]
M1, M0, P1, N3 = r"#,##0.0;\-#,##0.0;\-", r"#,##0;\-#,##0;\-", "0.0%", "0.000"
M2 = r"#,##0.00;\-#,##0.00;\-"


class Aba:
    def __init__(self):
        self.ops, self.r, self.n = [], 1, {}

    def put(self, a, v=None, f=None, fmt=None, b=False, hdr=False, inp=False):
        o = {"a": a}
        if f is not None:
            o["f"] = f
        elif v is not None:
            o["v"] = v
        if fmt:
            o["fmt"] = fmt
        for k, x in (("b", b), ("hdr", hdr), ("inp", inp)):
            if x:
                o[k] = True
        self.ops.append(o)

    def header(self, t, anos=True):
        self.r += 1
        self.put(f"B{self.r}", t, b=True, hdr=True)
        if anos:
            for c, a in zip(YC, range(2025, 2034)):
                self.put(f"{c}{self.r}", f"{a}{'A' if a == 2025 else 'E'}", b=True, hdr=True)
        else:
            self.put(f"C{self.r}", "Valor", b=True, hdr=True)
        self.put(f"L{self.r}", "Fonte / conta", b=True, hdr=True)
        self.r += 1

    def prem(self, k, rot, v, fmt, fonte, inp=True):
        self.put(f"B{self.r}", rot)
        if isinstance(v, str) and v.startswith("="):
            self.put(f"C{self.r}", f=v, fmt=fmt)
        else:
            self.put(f"C{self.r}", v, fmt=fmt, inp=inp)
        self.put(f"L{self.r}", fonte)
        self.n[k] = f"$C${self.r}"
        self.r += 1

    def linha(self, k, rot, forms, fmt, nota="", b=False):
        self.put(f"B{self.r}", rot, b=b)
        for c, f in zip(YC, forms):
            if f is None:
                continue
            if isinstance(f, str) and f.startswith("="):
                self.put(f"{c}{self.r}", f=f, fmt=fmt)
            else:
                self.put(f"{c}{self.r}", f, fmt=fmt, inp=True)
        if nota:
            self.put(f"L{self.r}", nota)
        self.n[k] = self.r
        self.r += 1
        return self.r - 1


def monta(o):
    S = Aba()
    T = lambda k: f"Teses_Brasil!{TBN[k]}"
    TR = lambda k, c: f"Teses_Brasil!{c}{TBN[k]}"
    S.put("B1", "Tese_Brasil_Final — fechamento da Tese Brasil (F60): receita, crescimento, COGS e margem bruta por ano e região, ancorados no 1S26 "
          "realizado e no ciclo da resina · R$ mi nominais · [est] a partir do 2S26", b=True)
    S.r = 2
    S.header("1 · Realizado e âncoras", anos=False)
    rot = {"br_1s25": ("Receita Brasil 1S25", M1, "ITR 2T26, nota 24 (6M25)"), "br_1s26": ("Receita Brasil 1S26", M1, "ITR 2T26, nota 24 (6M26)"),
           "br_2t25": ("Receita Brasil 2T25", M1, "ITR 2T26, nota 24"), "br_2t26": ("Receita Brasil 2T26", M1, "ITR 2T26, nota 24"),
           "vol_2t25": ("Volume consolidado 2T25 [kt]", M1, "RA do ITR 2T26 p.26"), "vol_2t26": ("Volume consolidado 2T26 [kt]", M1, "RA do ITR 2T26 p.26"),
           "rec_c25": ("Receita consolidada 2025", M1, "DFP 2025"), "mp_c25": ("Matéria-prima consolidada 2025", M1, "DFP 2025, custos por natureza"),
           "rec_c1s26": ("Receita consolidada 1S26", M1, "ITR 2T26, RA p.26"), "mp_c1s26": ("Matéria-prima consolidada 1S26", M1, "ITR 2T26, nota 19 (p.62)"),
           "pvc_24": ("PVC Ásia 2024 [US$/t]", M0, "Braskem, release 4T24"), "pvc_25": ("PVC Ásia 2025 [US$/t]", M0, "Braskem, release 4T25"),
           "pvc_1t26": ("PVC Ásia 1T26 [US$/t]", M0, "Braskem, release 1T26"), "pvc_2t26": ("PVC Ásia 2T26 [US$/t]", M0, "Braskem, release 2T26 (Brent US$ 104)"),
           "estoque_tri": ("Peso do trimestre anterior no custo da resina", P1, "um trimestre de estoque: PME de 89 dias em 2025 (DADOS_TIGRE)"),
           "lag": ("Defasagem das decisões [ano]", "0.00", "decisões em vigor a partir de 1/7/2026 (o 1S26 cresceu sem elas)")}
    for k, (rt, fmt, fonte) in rot.items():
        S.prem(k, rt, F[k], fmt, fonte)
    N = S.n
    S.prem("s_mp", "Matéria-prima ÷ preço, Brasil 2025", f"={T('mp_t')}*{T('vbr25')}/{T('rec25')}", N3, "Teses_Brasil C20 × C33 ÷ C4", inp=False)
    S.prem("p_up", "Preço Brasil 2T26 contra 2T25", f"=({N['br_2t26']}/{N['br_2t25']})/({N['vol_2t26']}/{N['vol_2t25']})-1", P1, "receita ÷ volume", inp=False)
    S.prem("res_up", "PVC Ásia 2T26 contra 2025", f"={N['pvc_2t26']}/{N['pvc_25']}-1", P1, "", inp=False)
    S.prem("theta", "Repasse medido da resina ao preço", f"=MIN({N['p_up']}/({N['s_mp']}*{N['res_up']}),1)", N3, "o RA do 2T26: custos absorvidos por política de preços", inp=False)
    S.prem("pvc_1s", "PVC Ásia 1S26", f"=({N['pvc_1t26']}+{N['pvc_2t26']})/2", M0, "", inp=False)
    S.prem("anc", "Âncora do ciclo: média de 2024, 2025 e 1S26", f"=({N['pvc_24']}+{N['pvc_25']}+{N['pvc_1s']})/3", M1, "", inp=False)
    S.prem("pf_1s", "Fator de preço do 1S26", f"=1+{N['theta']}*{N['s_mp']}*({N['pvc_1s']}/{N['pvc_25']}-1)", "0.0000", "", inp=False)
    S.prem("pf_2s", "Fator de preço do 2S26", f"=1+{N['theta']}*{N['s_mp']}*({N['pvc_2t26']}/{N['pvc_25']}-1)", "0.0000", "", inp=False)
    S.prem("br_c", "Matéria-prima ÷ receita: Brasil ÷ consolidado (2025)", f"={N['s_mp']}/({N['mp_c25']}/{N['rec_c25']})", N3, "", inp=False)
    S.prem("mpr_ref", "Matéria-prima ÷ receita, Brasil 1S26", f"={N['mp_c1s26']}/{N['rec_c1s26']}*{N['br_c']}", P1, "41,4% consolidado × razão Brasil", inp=False)
    S.prem("custo_1s", "Resina no custo do 1S26 (com um trimestre de estoque)",
           f"=((1-{N['estoque_tri']})*{N['pvc_1t26']}+{N['estoque_tri']}*{N['pvc_25']}+(1-{N['estoque_tri']})*{N['pvc_2t26']}+{N['estoque_tri']}*{N['pvc_1t26']})/2", M1, "", inp=False)
    S.prem("mpr_2s", "Matéria-prima ÷ receita, Brasil 2S26", f"={N['mpr_ref']}*({N['pvc_2t26']}/{N['custo_1s']})/({N['pf_2s']}/{N['pf_1s']})", P1, "a resina do 2T26 chega ao custo", inp=False)
    for i, a in enumerate(range(2021, 2026)):
        S.prem(f"mph_{a}", f"Matéria-prima consolidada {a}", F["mp_hist"][i], M1, "DFP; Custo_natureza do repo")
        S.prem(f"rch_{a}", f"Receita consolidada {a}", F["rec_hist"][i], M1, "DFP; DRE do repo")
    S.prem("alvo", "Matéria-prima ÷ receita, média do ciclo 2021-25, no Brasil",
           "=AVERAGE(" + ",".join(f"{N[f'mph_{a}']}/{N[f'rch_{a}']}" for a in range(2021, 2026)) + f")*{N['br_c']}", P1,
           "a margem volta à média do ciclo da própria Tigre (autor, 22/10/2026); Braskem: spreads de 2025 abaixo da média histórica", inp=False)
    S.prem("pf_anc", "Fator de preço com a resina na âncora", f"=1+{N['theta']}*{N['s_mp']}*({N['anc']}/{N['pvc_25']}-1)", "0.0000", "", inp=False)
    S.prem("h2_26", "Receita Brasil 2S26 sem as decisões = 2S25 × 1S26/1S25 × repasse do 2S",
           f"=({T('rec25')}-{N['br_1s25']})*({N['br_1s26']}/{N['br_1s25']})*{N['pf_2s']}/{N['pf_1s']}", M1, "", inp=False)
    S.prem("sem26", "Receita Brasil 2026 sem as decisões", f"={N['br_1s26']}+{N['h2_26']}", M1, "", inp=False)
    # 2 · ciclo da resina e preço
    S.header("2 · Ciclo da resina e repasse ao preço")
    pv = [f"={N['pvc_25']}"] + [float(x) for x in o["pvc"]]
    rp = S.linha("pvc", "PVC Ásia [US$/t] — PREMISSA EDITÁVEL (azul): troque os valores e tudo abaixo recalcula", pv, M0,
                 "valores de hoje: 2026 = 1T a 657 e 2T-4T a 963 (pico); 2027 meio caminho; 2028-29 âncora; 2030-32 ciclo menor (pico em 2031); 2033 âncora", b=True)
    rc = S.linha("custo", "Resina no custo [US$/t] (um trimestre de estoque)", [None] + [f"=(1-{N['estoque_tri']})*{c}{rp}+{N['estoque_tri']}*{p}{rp}" for p, c in zip(YC, YC[1:])], M0)
    rf = S.linha("pf", "Fator de preço (IPCA × repasse da resina)", [None] + [f"=1+{N['theta']}*{N['s_mp']}*({c}{rp}/{N['pvc_25']}-1)" for c in YC[1:]], "0.0000")
    # 3 · receita
    S.header("3 · Receita líquida Brasil [R$ mi]")
    rts = S.linha("ts", "Receita sem as decisões, F57 (Teses_Brasil linha 115)", [f"={TR('ts', c)}" for c in YC], M1)
    rtc = S.linha("tc", "Receita com as decisões, F57 (Teses_Brasil linha 116)", [f"={TR('tc', c)}" for c in YC], M1)
    rin = S.linha("inc", "Receita das decisões, F57", [None] + [f"={c}{rtc}-{c}{rts}" for c in YC[1:]], M1)
    ril = S.linha("inc_l", "Receita das decisões em vigor a partir de 1/7/2026, com o repasse",
                  [None, f"=(1-{N['lag']})*D{rin}*D{rf}"] + [f"=((1-{N['lag']})*{c}{rin}+{N['lag']}*{p}{rin})*{c}{rf}" for p, c in zip(YC[1:], YC[2:])], M1)
    rse = S.linha("sem", "Receita sem as decisões (2026 ancorado no 1S26)", [f"={TR('ts', 'C')}", f"={N['sem26']}"], M1)
    for c in YC[2:]:
        S.put(f"{c}{rse}", f=f"={c}{rts}*($D${rse}/$D${rts})*{c}{rf}/$D${rf}", fmt=M1)
    rco = S.linha("com", "Receita líquida Brasil com as decisões", [f"={TR('tc', 'C')}"] + [f"={c}{rse}+{c}{ril}" for c in YC[1:]], M1, "vai para Modelo!H18:O18", b=True)
    S.linha("cres", "Crescimento da receita", [None] + [f"={c}{rco}/{p}{rco}-1" for p, c in zip(YC, YC[1:])], P1, b=True)
    S.linha("cres_sem", "Crescimento sem as decisões", [None] + [f"={c}{rse}/{p}{rse}-1" for p, c in zip(YC, YC[1:])], P1)
    for k in REG:
        S.linha(f"rr_{k}", f"Receita, {k}", [f"={c}{rco}*Teses_Brasil!{c}{TBN['rg_' + k]}/Teses_Brasil!{c}{TBN['tc']}" for c in YC], M1, "peso da Teses_Brasil (F56)")
    # 4 · COGS e margem bruta
    S.header("4 · COGS e margem bruta Brasil [R$ mi]")
    rq = S.linha("q", "Quantidade contra a F57 (receita ÷ fator de preço ÷ receita F57)", [None] + [f"=({c}{rco}/{c}{rf})/{c}{rtc}" for c in YC[1:]], "0.0000")
    rmx = S.linha("mix", "Toneladas por real a preço de 2025, contra 2025 (mix)",
                  [None] + [f"=(Teses_Brasil!{c}{TBN['vcom']}/({c}{rtc}/Teses_Brasil!{c}{TBN['idx']}))/({T('vbr25')}/{T('rec25')})" for c in YC[1:]], "0.0000")
    rcv = S.linha("conv", "Caminho até a média do ciclo (0 = custo do 1S26; 1 = média 2021-25)", [None] + F["conv"], "0.00",
                  "2026 realizado, 2027 metade do caminho, 2028+ na média (autor, 22/10/2026)")
    rci = S.linha("ciclo", "Fator do ciclo: resina ÷ âncora, ÷ repasse, × mix contra 2028",
                  [None] + [f"=({c}{rc}/{N['anc']})/({c}{rf}/{N['pf_anc']})*({c}{rmx}/$F${rmx})" for c in YC[1:]], "0.0000")
    rmp = S.linha("mp", "Matéria-prima", [f"=-Teses_Brasil!C{TBN['x_mp_com']}",
                                          f"={N['mpr_ref']}*{N['br_1s26']}+{N['mpr_2s']}*(D{rco}-{N['br_1s26']})"] +
                  [f"=(1-{c}{rcv})*{N['mpr_ref']}*({c}{rc}/{N['custo_1s']})/({c}{rf}/{N['pf_1s']})*({c}{rmx}/$D${rmx})*{c}{rco}+{c}{rcv}*{N['alvo']}*{c}{rci}*{c}{rco}"
                   for c in YC[2:]], M1, "1S26 realizado; depois caminho até a média do ciclo, com a resina, o repasse e o mix")
    rfx = S.linha("fixo", "Custo fixo de fábrica (semifixo)", [f"=-Teses_Brasil!C{TBN['x_fx_com']}"] +
                  [f"=-Teses_Brasil!{c}{TBN['x_fx_com']}*{c}{rq}^0.5" for c in YC[1:]], M1, "F57: IPCA × volume^0,5")
    rcg = S.linha("cogs", "COGS", [f"={c}{rmp}+{c}{rfx}" for c in YC], M1, b=True)
    S.linha("cres_cogs", "Crescimento do COGS", [None] + [f"={c}{rcg}/{p}{rcg}-1" for p, c in zip(YC, YC[1:])], P1, b=True)
    rgm = S.linha("gm", "Margem bruta", [f"=1-{c}{rcg}/{c}{rco}" for c in YC], P1, b=True)
    S.linha("mpr", "Matéria-prima ÷ receita", [f"={c}{rmp}/{c}{rco}" for c in YC], P1)
    S.linha("fxr", "Custo fixo ÷ receita", [f"={c}{rfx}/{c}{rco}" for c in YC], P1)
    for k in REG:
        S.linha(f"gm_{k}", f"Margem bruta, {k}", [f"={c}{rgm}+Teses_Brasil!{c}{TBN['mb_' + k]}-Teses_Brasil!{c}{TBN['mb_br']}" for c in YC], P1,
                "Brasil + diferencial de frete e mix da região (F56 bloco 5)")
    # 4b · COGS por mercado e por região
    S.header("4b · COGS por mercado (de onde vem a receita) e por região [R$ mi]")
    mk = {d: (T("mpk") if d == "Saneamento" else T("mp_out")) for d in DRV}
    rv, rk = {}, {}
    for d in DRV:
        S.linha(f"d_rec_{d}", f"{d}: receita", [f"={c}{rco}*Teses_Brasil!{c}{TBN['tc_' + d]}/Teses_Brasil!{c}{TBN['tc']}" for c in YC], M1, "peso do mercado na Teses_Brasil")
        rv[d] = S.linha(f"d_vol_{d}", f"{d}: volume [kt]", [f"=Teses_Brasil!C{TBN['vcom_' + d]}"] +
                        [f"=Teses_Brasil!{c}{TBN['vcom_' + d]}*{c}{rq}" for c in YC[1:]], M1, "toneladas da Teses_Brasil × quantidade")
        rk[d] = S.linha(f"d_mpb_{d}", f"{d}: matéria-prima por kg antes do ajuste [R$/kg]", [f"={mk[d]}"] +
                        [f"={mk[d]}*Teses_Brasil!{c}{TBN['idx']}*{c}{rc}/{N['pvc_25']}" for c in YC[1:]], M2,
                        "F57 (saneamento pela cadeia de proxies; demais = resto da matéria-prima) × IPCA × resina")
    raj = S.linha("k_aj", "Ajuste do ciclo: matéria-prima do Brasil ÷ Σ toneladas × R$/kg", [f"={c}{rmp}/(" + "+".join(f"{c}{rv[d]}*{c}{rk[d]}" for d in DRV) + ")" for c in YC],
                  "0.0000", "fecha a soma dos mercados na matéria-prima do Brasil (média do ciclo)")
    rcd = {}
    for d in DRV:
        S.linha(f"d_mpk_{d}", f"{d}: matéria-prima por kg [R$/kg]", [f"={c}{rk[d]}*{c}{raj}" for c in YC], M2)
        S.linha(f"d_mp_{d}", f"{d}: matéria-prima", [f"={c}{rv[d]}*{c}{rk[d]}*{c}{raj}" for c in YC], M1)
        S.linha(f"d_fx_{d}", f"{d}: custo fixo (pelo peso em toneladas)", [f"={c}{rfx}*{c}{rv[d]}/(" + "+".join(f"{c}{rv[x]}" for x in DRV) + ")" for c in YC], M1)
        rcd[d] = S.linha(f"d_cogs_{d}", f"{d}: COGS", [f"={c}{S.n['d_mp_' + d]}+{c}{S.n['d_fx_' + d]}" for c in YC], M1, b=True)
        S.linha(f"d_mb_{d}", f"{d}: margem bruta", [f"=1-{c}{rcd[d]}/{c}{S.n['d_rec_' + d]}" for c in YC], P1, b=True)
    S.linha("chk_drv", "Checagem: Σ COGS dos mercados − COGS do Brasil (deve ser 0)",
            [f"=ROUND(" + "+".join(f"{c}{rcd[d]}" for d in DRV) + f"-{c}{rcg},6)" for c in YC], M1)
    for k in REG:
        S.linha(f"rc_{k}", f"COGS, {k}", [f"={c}{S.n['rr_' + k]}*(1-{c}{S.n['gm_' + k]})" for c in YC], M1)
    S.linha("chk_reg", "Checagem: Σ COGS das regiões − COGS do Brasil (deve ser 0)",
            [f"=ROUND(" + "+".join(f"{c}{S.n['rc_' + k]}" for k in REG) + f"-{c}{rcg},4)" for c in YC], M1)
    # 5 · EBITDA
    S.header("5 · EBITDA Brasil [R$ mi]")
    rdv = S.linha("dvv", "Despesas variáveis de vendas", [f"=-Teses_Brasil!{c}{TBN['x_dv_com']}/Teses_Brasil!{c}{TBN['x_rec_com']}*{c}{rco}" for c in YC], M1)
    rsg = S.linha("sga", "SG&A fixo caixa (semifixo)", [f"=-Teses_Brasil!C{TBN['x_sg_com']}"] + [f"=-Teses_Brasil!{c}{TBN['x_sg_com']}*{c}{rq}^0.5" for c in YC[1:]], M1)
    reb = S.linha("ebitda", "EBITDA com as decisões", [f"={c}{rco}-{c}{rcg}-{c}{rdv}-{c}{rsg}" for c in YC], M1, b=True)
    S.linha("mg_eb", "Margem EBITDA", [f"={c}{reb}/{c}{rco}" for c in YC], P1, b=True)
    rqs = S.linha("q_s", "Quantidade sem as decisões contra a F57", [None] + [f"=({c}{rse}/{c}{rf})/{c}{rts}" for c in YC[1:]], "0.0000")
    rms = S.linha("mp_s", "Matéria-prima sem as decisões", [None, f"={N['mpr_ref']}*{N['br_1s26']}+{N['mpr_2s']}*(D{rse}-{N['br_1s26']})"] +
                  [f"=(1-{c}{rcv})*{N['mpr_ref']}*({c}{rc}/{N['custo_1s']})/({c}{rf}/{N['pf_1s']})*((Teses_Brasil!{c}{TBN['vsem']}/({c}{rts}/Teses_Brasil!{c}{TBN['idx']}))/({T('vbr25')}/{T('rec25')})/$D${rmx})*{c}{rse}"
                   f"+{c}{rcv}*{N['alvo']}*({c}{rc}/{N['anc']})/({c}{rf}/{N['pf_anc']})*((Teses_Brasil!{c}{TBN['vsem']}/({c}{rts}/Teses_Brasil!{c}{TBN['idx']}))/({T('vbr25')}/{T('rec25')})/$F${rmx})*{c}{rse}"
                   for c in YC[2:]], M1)
    res_ = S.linha("eb_sem", "EBITDA sem as decisões", [None] + [
        f"={c}{rse}-{c}{rms}+Teses_Brasil!{c}{TBN['x_fx_sem']}*{c}{rqs}^0.5+Teses_Brasil!{c}{TBN['x_dv_sem']}/Teses_Brasil!{c}{TBN['x_rec_sem']}*{c}{rse}+Teses_Brasil!{c}{TBN['x_sg_sem']}*{c}{rqs}^0.5"
        for c in YC[1:]], M1)
    # 6 · caixa e valor
    S.header("6 · Caixa e valor [R$ mi]")
    rcx = S.linha("cx_l", "Caixa das teses em vigor a partir de 1/7/2026", [None, f"=(1-{N['lag']})*Teses_Brasil!D{TBN['dre_cx']}"] +
                  [f"=(1-{N['lag']})*Teses_Brasil!{c}{TBN['dre_cx']}+{N['lag']}*Teses_Brasil!{p}{TBN['dre_cx']}" for p, c in zip(YC[1:], YC[2:])], M1)
    rgl = S.linha("giro_l", "Caixa preso pelo prazo e giro, defasado", [None, f"=(1-{N['lag']})*Teses_Brasil!D{TBN['g_tot']}"] +
                  [f"=(1-{N['lag']})*Teses_Brasil!{c}{TBN['g_tot']}+{N['lag']}*Teses_Brasil!{p}{TBN['g_tot']}" for p, c in zip(YC[1:], YC[2:])], M1)
    rcp = S.linha("capex", "Capex de capacidade (15 kt em 2031)", [None] + [f"={T('cx_val')}" if c == "I" else 0 for c in YC[1:]], M1)
    rpr = S.linha("preco", "Caixa da alavanca de preço (F57)", [None] + [f"=Teses_Brasil!{c}{TBN['pl_dcx']}" for c in YC[1:]], M1)
    rct = S.linha("cx_tot", "Caixa total das decisões", [None] + [f"={c}{rcx}-{c}{rcp}+{c}{rpr}" for c in YC[1:]], M1, b=True)
    ra = S.linha("acum", "Caixa acumulado", [None, f"=D{rct}"], M1, b=True)
    for p, c in zip(YC[1:], YC[2:]):
        S.put(f"{c}{ra}", f=f"={p}{ra}+{c}{rct}", fmt=M1)
    S.prem("v_teses", "VPL das teses (decisões a partir de 1/7/2026)", f"=SUMPRODUCT(D{rcx}:K{rcx},Teses_Brasil!D{TBN['fd']}:K{TBN['fd']})", M1, "WACC 15,55%", inp=False)
    S.prem("v_preco", "VPL da alavanca de preço", f"={T('v_preco')}", M1, "F57", inp=False)
    S.prem("v_capex", "VPL do capex de capacidade", f"={T('v_capex')}", M1, "F57", inp=False)
    S.prem("v_total", "VPL da Tese Brasil", f"={N['v_teses']}+{N['v_preco']}+{N['v_capex']}", M1, "número-síntese", inp=False)
    S.prem("v_f57", "VPL da F57 (decisões a partir de 1/1/2026)", f"={T('v_total')}", M1, "a diferença é o custo de começar em julho", inp=False)
    nomes = dict(san="saneamento", inc="incorporadoras", auto="autoconstrução", irr="irrigação")
    for nome, v in o["partes"].items():
        S.prem(f"pt_{nome}", f"VPL por mercado (réplica em Python): {nomes[nome]}", float(v), M1, "réplica das abas das teses, com a defasagem")
    for nome, v in o["cenarios"].items():
        S.prem(f"cen_{nome}", f"Cenário {nome}", float(v), M1, "réplica (F57) com a defasagem")
    S.put(f"B{S.r}", "Tornado do VPL (ruim · bom)", b=True, hdr=True)
    S.r += 1
    for i, (nome, (lo, hi)) in enumerate(o["tornado"].items()):
        S.put(f"B{S.r}", nome)
        S.put(f"C{S.r}", float(lo), fmt=M1, inp=True)
        S.put(f"D{S.r}", float(hi), fmt=M1, inp=True)
        S.n[f"tor_{i}"] = S.r
        S.r += 1
    S.prem("be", "Fração do ganho de share que zera o VPL (com o capex)", float(o["breakeven_k"]), P1, "")
    S.prem("juros", "VPL com juros 2 pontos acima", float(o["juros"]), M1, "")
    S.prem("d_eb30", "EBITDA a mais em 2030 (com − sem)", f"=H{reb}-H{res_}", M1, "", inp=False)
    S.prem("mult", "Múltiplo (o menor entre a entrada da Advent e o alvo de saída)", float(o["ponte"]["mult"]), "0.00", "F57")
    S.prem("valor", "Valor criado em 2030", f"={N['d_eb30']}*{N['mult']}", M1, "", inp=False)
    S.prem("capital", "Capital investido até 2030 (caixa preso + capex)", f"=-SUM(D{rgl}:H{rgl})+SUM(D{rcp}:H{rcp})", M1, "", inp=False)
    S.prem("mcap", "Valor criado ÷ capital", f"={N['valor']}/{N['capital']}", "0.0", "", inp=False)
    return {"aba": "Tese_Brasil_Final", "ops": S.ops, "tabelas": [], "nomes": {k: str(v) for k, v in S.n.items()},
            "larguras": {"A": 2, "B": 62, "C:K": 10, "L": 60}}


def gera_ops(o=None):
    o = calcula() if o is None else o
    ops = monta(o)
    out = RAIZ / "codigo/analises_brasil/f60_ops"
    out.mkdir(exist_ok=True)
    (out / "tese_brasil_final_grupo.json").write_text(json.dumps(ops, ensure_ascii=False), encoding="utf-8")
    print("células", len(ops["ops"]))


if __name__ == "__main__":
    main()
