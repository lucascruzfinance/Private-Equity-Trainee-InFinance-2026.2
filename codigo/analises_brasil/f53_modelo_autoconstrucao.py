# -*- coding: utf-8 -*-
"""F53 (21/10/2026) — Tese da autoconstrução no Sudeste, no Sul e no Nordeste: modelo de retorno 2026-2033.

Uma só especificação gera (1) o cálculo em Python (fonte dos números do texto e da conferência), (2) as operações da aba
Tese_Autoconstrucao para o Excel do grupo (premissas ligadas às abas Modelo, WACC e Macro) e (3) as do avulso
teses_finais/Brasil/4_excel_avulsos/drivers/Autoconstrucao_Brasil_F53.xlsx (as mesmas fórmulas, com as premissas do grupo como valor).
Aplicação por COM: f53_aplica_com.ps1. Formato copiado da Tese_Brasil1 (Calibri 9, cabeçalho 1F3864, rótulo em B, anos C a J, total K).

Mecânica (a mesma da F45, agora com três regiões e calibrada na receita de 2025):
  mercado 2025 Brasil = receita do balcão 2025 (64,1% × receita Brasil) ÷ Σ (chave regional × share da região)
  mercado (r, t) = mercado (r, t−1) × (1 + crescimento real r) × (1 + IPCA t)
  share sem decisão = 35% − erosão × min((t − 2025) ÷ rampa, 1) no SE, S e NE; Norte e Centro-Oeste ficam no share atual (20%)
  receita incremental = mercado × (35% − share sem decisão); EBITDA = receita incremental × 22,8% − custo do programa
  caixa = lucro − capital de giro da receita incremental (21,6%, fórmula do grupo sem os +9 dias) − prazo do NE
  prazo do NE = +9 dias sobre 50% da receita do NE com decisão (o lojista de bairro elegível), saldo a saldo
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
OUTD = RAIZ / "codigo" / "analises_brasil" / "f53_ops"
OUTD.mkdir(exist_ok=True)
RES = RAIZ / "teses_finais" / "Brasil" / "dados" / "autoconstrucao" / "f53_resultado.json"

ANOS = list(range(2026, 2034))
YC = list("CDEFGHIJ")
REG = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]
TESE = ["Sudeste", "Sul", "Nordeste"]

# ---------------- premissas (valor, fonte) ----------------
P = {
    # valores exatos das células do Excel do grupo (Modelo!G18, G14, G123, G126, G129, G23, G22; WACC!E37), para o avulso bater com o grupo
    "rec25": 2983.189, "mix": 0.641, "erosao": 0.025, "rampa": 2, "margem": 0.228, "ir": 0.2426362942656078, "wacc": 0.15553317184349538,
    "giro": (60.937052035823136 + (88.92319961750007 - 58.06065112110186) * (2869.543 / 4928.547)) / 365,
    "dias_ne": 9, "eleg_ne": 0.5, "preco_t": 20037.0,
}
CHAVE = {"Sudeste": 0.5169, "Sul": 0.1691, "Nordeste": 0.1719, "Centro-Oeste": 0.0906, "Norte": 0.0513}  # F52, Autoconstrucao_Regional!E63:E67
G = {"Sudeste": 0.01, "Sul": 0.01, "Nordeste": 0.02, "Centro-Oeste": 0.005, "Norte": 0.01}
S0 = {"Sudeste": 0.35, "Sul": 0.35, "Nordeste": 0.35, "Centro-Oeste": 0.20, "Norte": 0.20}
IPCA = [0.051, 0.046, 0.04, 0.038, 0.038, 0.038, 0.038, 0.038]  # Excel do grupo, Macro!H6:O6
CUSTO_SSE = [6, 6, 5, 5, 5, 5, 5, 5]  # F45, Modelo_Retorno!C32:J32


def calcula(p=None, g=None, s0=None, chave=None, custo=None):
    p = {**P, **(p or {})}
    g = {**G, **(g or {})}
    s0 = {**S0, **(s0 or {})}
    chave = {**CHAVE, **(chave or {})}
    custo = custo or CUSTO_SSE
    r = {"anos": ANOS}
    rb25 = p["rec25"] * p["mix"]
    m25 = rb25 / sum(chave[k] * s0[k] for k in REG)
    r["rec_balcao_25"], r["mercado_br_25"] = rb25, m25
    idx = np.cumprod([1 + x for x in IPCA])
    r["idx"] = idx
    rampa = np.array([min((a - 2025) / p["rampa"], 1) for a in ANOS])
    w_se = chave["Sudeste"] / (chave["Sudeste"] + chave["Sul"])
    custos = {"Sudeste": np.array(custo) * w_se, "Sul": np.array(custo) * (1 - w_se),
              "Nordeste": np.array(custo) * chave["Nordeste"] / (chave["Sudeste"] + chave["Sul"])}
    fator = np.array([1 / (1 + p["wacc"]) ** (a - 2025) for a in ANOS])
    r["fator"] = fator
    for k in REG:
        merc = m25 * chave[k] * np.cumprod([(1 + g[k]) * (1 + x) for x in IPCA])
        com = merc * s0[k]
        sem = merc * (s0[k] - (p["erosao"] * rampa if k in TESE else 0))
        r[k] = {"mercado_25": m25 * chave[k], "mercado": merc, "rec_com": com, "rec_sem": sem, "inc": com - sem,
                "vol_com": com * 1e6 / (p["preco_t"] * idx) / 1000, "vol_sem": sem * 1e6 / (p["preco_t"] * idx) / 1000}
    for k in TESE:
        d = r[k]
        d["custo"] = custos[k]
        d["ebitda"] = d["inc"] * p["margem"] - d["custo"]
        d["ir"] = -d["ebitda"] * p["ir"]
        d["lucro"] = d["ebitda"] + d["ir"]
        d["giro"] = -np.diff(np.concatenate([[0], d["inc"]])) * p["giro"]
        if k == "Nordeste":
            saldo = d["rec_com"] * p["eleg_ne"] * p["dias_ne"] / 365
            d["prazo"] = -np.diff(np.concatenate([[0], saldo]))
        else:
            d["prazo"] = np.zeros(len(ANOS))
        d["caixa"] = d["lucro"] + d["giro"] + d["prazo"]
        d["vpl"] = float((d["caixa"] * fator).sum())
    tot = {}
    for campo in ["inc", "custo", "ebitda", "ir", "lucro", "giro", "prazo", "caixa"]:
        tot[campo] = sum(r[k][campo] for k in TESE)
    for campo in ["rec_com", "rec_sem", "vol_com", "vol_sem", "mercado"]:
        tot[campo] = sum(r[k][campo] for k in REG)
    tot["acum"] = np.cumsum(tot["caixa"])
    tot["vp"] = tot["caixa"] * fator
    tot["vpl"] = float(tot["vp"].sum())
    tot["vp_beneficio"] = float(((tot["inc"] * p["margem"]) * (1 - p["ir"]) * fator).sum() + (tot["giro"] * fator).sum())
    tot["vp_custo"] = float((tot["custo"] * (1 - p["ir"]) * fator).sum())
    tot["vp_prazo"] = float((-tot["prazo"] * fator).sum())
    tot["erosao_breakeven"] = p["erosao"] * (tot["vp_custo"] + tot["vp_prazo"]) / tot["vp_beneficio"]
    tot["cresc_com"] = tot["rec_com"] / np.concatenate([[rb25], tot["rec_com"][:-1]]) - 1
    tot["cresc_sem"] = tot["rec_sem"] / np.concatenate([[rb25], tot["rec_sem"][:-1]]) - 1
    pos = [a for a, v in zip(ANOS, tot["acum"]) if v >= 0]
    tot["payback"] = pos[0] if pos else None
    tot["tir"] = tir(list(tot["caixa"]))
    r["tot"] = tot
    return r


def tir(fluxo):
    lo, hi = -0.99, 10.0
    f = lambda x: sum(v / (1 + x) ** (i + 1) for i, v in enumerate(fluxo))
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return mid


# ---------------- operações da aba ----------------
M1 = r"#,##0.0;\-#,##0.0;\-"
M2 = r"#,##0.00;\-#,##0.00;\-"
I0 = r"#,##0;\-#,##0;\-"
P1, P2 = "0.0%", "0.00%"


class Aba:
    def __init__(self, nome):
        self.nome, self.ops, self.r, self.n, self.tabelas = nome, [], 2, {}, []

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

    def header(self, titulo, heads, cols=None):
        cols = cols or YC + ["K"]
        self.put(f"B{self.r}", titulo, hdr=True)
        for c, h in zip(cols, heads):
            self.put(f"{c}{self.r}", h, hdr=True)
        self.r += 2

    def premissa(self, nome, rot, v, fmt, fonte, inp=True):
        self.put(f"B{self.r}", rot, b=True)
        self.put(f"C{self.r}", v, fmt=fmt, inp=inp and not (isinstance(v, str) and v.startswith("=")))
        self.put(f"D{self.r}", fonte)
        self.n[nome] = f"$C${self.r}"
        self.r += 1

    def linha(self, nome, rot, vals, fmt, total=None, b=False):
        self.put(f"B{self.r}", rot, b=True)
        for c, v in zip(YC, vals):
            if v is not None:
                self.put(f"{c}{self.r}", v, fmt=fmt, b=b)
        if total == "sum":
            self.put(f"K{self.r}", f"=SUM(C{self.r}:J{self.r})", fmt=fmt, b=b)
        self.n[nome] = str(self.r)
        self.r += 1
        return self.r - 1

    def nota(self, txt):
        self.put(f"B{self.r}", txt)
        self.r += 2


def monta(grupo: bool) -> dict:
    s = Aba("Tese_Autoconstrucao")
    N = s.n
    s.put("B1", "Tese de autoconstrução e reforma — Sudeste, Sul e Nordeste (F53) · R$ mi nominais, salvo indicação · [est]", b=True)
    s.header("Premissas gerais", ["Valor", "Fonte"], ["C", "D"])
    s.premissa("rec25", "Receita Brasil da Tigre 2025", "=Modelo!G18/1000" if grupo else P["rec25"], M1, "DFP 2025, segmento Brasil (Modelo!G18 do grupo)")
    s.premissa("mix", "Balcão, reforma e autoconstrução na receita Brasil", P["mix"], P1, "premissa do projeto (conversa com a CFO)")
    s.premissa("rb25", "Receita do balcão 2025", f"={N['rec25']}*{N['mix']}", M1, "conta")
    s.premissa("erosao", "Erosão de share sem a decisão", P["erosao"], P1, "F45; a mesma no Nordeste, sem âncora regional [est]")
    s.premissa("rampa", "Rampa da erosão e da defesa [anos]", P["rampa"], I0, "F45")
    s.premissa("margem", "Margem EBITDA do incremental", P["margem"], P1, "17,1% + 5,7 pontos de diluição do custo fixo (F31)")
    s.premissa("ir", "IR e CSLL", "=Modelo!G14" if grupo else P["ir"], P1, "alíquota corrente 2025 (Modelo!G14 do grupo)")
    s.premissa("wacc", "WACC", "=WACC!E37" if grupo else P["wacc"], P2, "aba WACC do grupo")
    s.premissa("giro", "Capital de giro da receita nova (sem prazo extra)",
               "=(Modelo!G123+(Modelo!G126-Modelo!G129)*(-Modelo!G23/Modelo!G22))/365" if grupo else P["giro"], P1,
               "(PMR + (PME − PMP) × CPV/receita) ÷ 365, a fórmula do grupo sem os +9 dias")
    s.premissa("dias", "Prazo a mais ao lojista de bairro do Nordeste [dias]", P["dias_ne"], I0, "o mesmo +9 da Tese Brasil; hipótese do autor")
    s.premissa("eleg", "Receita do Nordeste que recebe o prazo", P["eleg_ne"], P1, "lojista de bairro com giro e adimplência [est], sem dado do canal")
    s.premissa("preco", "Preço médio por tonelada 2025 [R$/t]", P["preco_t"], I0, "receita ÷ volume consolidados 2025 (proxy do balcão)")
    s.r += 1

    s.header("Regiões", ["Chave", "Crescimento real", "Share com decisão", "Share final sem decisão", "Mercado 2025", "Fonte"],
             ["C", "D", "E", "F", "G", "H"])
    r0 = s.r
    for k in REG:
        s.put(f"B{s.r}", k, b=True)
        s.put(f"C{s.r}", CHAVE[k], fmt=P1, inp=True)
        s.put(f"D{s.r}", G[k], fmt=P1, inp=True)
        s.put(f"E{s.r}", S0[k], fmt=P1, inp=True)
        s.put(f"F{s.r}", f"=E{s.r}-{N['erosao']}" if k in TESE else f"=E{s.r}", fmt=P1)
        N[f"r_{k}"] = s.r
        s.r += 1
    r1 = s.r - 1
    s.put(f"B{s.r}", "Brasil", b=True)
    s.put(f"C{s.r}", f"=SUM(C{r0}:C{r1})", fmt=P1, b=True)
    s.put(f"E{s.r}", f"=SUMPRODUCT(C{r0}:C{r1},E{r0}:E{r1})", fmt=P1, b=True)
    N["mbr"] = f"$G${s.r}"
    s.put(f"G{s.r}", f"={N['rb25']}/E{s.r}", fmt=M1, b=True)
    for k in REG:
        rr = N[f"r_{k}"]
        s.put(f"G{rr}", f"={N['mbr']}*C{rr}", fmt=M1)
    s.put(f"H{r0}", "chave: F52, média POF × poder de compra; crescimento: F52 §7; share N e CO: baixo [est]")
    s.put(f"H{r0 + 1}", "mercado 2025 = receita do balcão ÷ share médio ponderado (calibra na receita realizada)")
    s.r += 2

    s.header("Projeção", [f"{a}E" for a in ANOS] + ["2026-33"])
    s.linha("ipca", "IPCA", [f"=Macro!{c}6" for c in "HIJKLMNO"] if grupo else IPCA, P1)
    s.linha("idx", "Índice de preço do tubo (2025 = 1)", [f"=1+C{s.r - 1}"] + [f"={YC[i - 1]}{s.r}*(1+{c}{s.r - 1})" for i, c in enumerate(YC) if i], M2)
    s.linha("ano", "Anos desde 2025", [a - 2025 for a in ANOS], I0)
    ip, ix, an = N["ipca"], N["idx"], N["ano"]
    s.r += 1
    for k in REG:
        rr = N[f"r_{k}"]
        s.put(f"B{s.r}", k, hdr=True)
        s.r += 1
        m = s.linha(f"m_{k}", f"Mercado, {k}",
                    [f"=$G${rr}*(1+$D${rr})*(1+C{ip})"] + [f"={YC[i - 1]}{s.r}*(1+$D${rr})*(1+{c}{ip})" for i, c in enumerate(YC) if i], M1)
        if k in TESE:
            ss = s.linha(f"ss_{k}", "Share sem a decisão", [f"=$E${rr}-{N['erosao']}*MIN({c}{an}/{N['rampa']},1)" for c in YC], P1)
            rs = s.linha(f"rs_{k}", "Receita sem a decisão", [f"={c}{m}*{c}{ss}" for c in YC], M1, "sum")
            rc = s.linha(f"rc_{k}", "Receita com a decisão (35%)", [f"={c}{m}*$E${rr}" for c in YC], M1, "sum")
            s.linha(f"inc_{k}", "Receita incremental", [f"={c}{rc}-{c}{rs}" for c in YC], M1, "sum", b=True)
        else:
            rc = s.linha(f"rc_{k}", "Receita no share atual (sem decisão)", [f"={c}{m}*$E${rr}" for c in YC], M1, "sum")
            N[f"rs_{k}"] = str(rc)
        s.r += 1

    s.header("Balcão Brasil e volume", [f"{a}E" for a in ANOS] + ["2026-33"])
    som = lambda pref: "+".join(f"{{c}}{N[pref + k]}" for k in REG)
    tc = s.linha("tot_com", "Receita do balcão com a decisão", [("=" + som("rc_")).format(c=c) for c in YC], M1, "sum", b=True)
    ts = s.linha("tot_sem", "Receita do balcão sem a decisão", [("=" + som("rs_")).format(c=c) for c in YC], M1, "sum")
    s.linha("cr_com", "Crescimento anual com a decisão", [f"=C{tc}/{N['rb25']}-1"] + [f"={c}{tc}/{YC[i - 1]}{tc}-1" for i, c in enumerate(YC) if i], P1)
    s.linha("cr_sem", "Crescimento anual sem a decisão", [f"=C{ts}/{N['rb25']}-1"] + [f"={c}{ts}/{YC[i - 1]}{ts}-1" for i, c in enumerate(YC) if i], P1)
    vc = s.linha("vol_com", "Volume do balcão com a decisão [kt]", [f"={c}{tc}*1000/({N['preco']}*{c}{ix})" for c in YC], M1)
    s.linha("vol_sem", "Volume do balcão sem a decisão [kt]", [f"={c}{ts}*1000/({N['preco']}*{c}{ix})" for c in YC], M1)
    s.linha("vol_inc", "Volume incremental [kt]", [f"={c}{vc}-{c}{s.r - 1}" for c in YC], M1, "sum", b=True)
    for k in TESE:
        s.linha(f"vr_{k}", f"Volume com a decisão, {k} [kt]", [f"={c}{N['rc_' + k]}*1000/({N['preco']}*{c}{ix})" for c in YC], M1)
    s.linha("trava", "Trava: crescimento entre −5% e +12% (1 = ok)",
            [f"=IF(AND({c}{N['cr_com']}>=-0.05,{c}{N['cr_com']}<=0.12,{c}{N['cr_sem']}>=-0.05,{c}{N['cr_sem']}<=0.12),1,0)" for c in YC], I0)
    s.r += 1

    s.header("Resultado incremental", [f"{a}E" for a in ANOS] + ["2026-33"])
    custo_ssev = s.linha("custo_sse", "Custo do programa, Sudeste e Sul", CUSTO_SSE, M1, "sum")
    for o in s.ops[-9:]:
        if "v" in o and not isinstance(o["v"], str):
            o["inp"] = True
    cse, cs, cne = (f"$C${N['r_Sudeste']}", f"$C${N['r_Sul']}", f"$C${N['r_Nordeste']}")
    for k in TESE:
        s.put(f"B{s.r}", k, hdr=True)
        s.r += 1
        inc = N[f"inc_{k}"]
        peso = {"Sudeste": f"{cse}/({cse}+{cs})", "Sul": f"{cs}/({cse}+{cs})", "Nordeste": f"{cne}/({cse}+{cs})"}[k]
        cu = s.linha(f"cu_{k}", "Custo do programa", [f"={c}{custo_ssev}*{peso}" for c in YC], M1, "sum")
        eb = s.linha(f"eb_{k}", "EBITDA incremental", [f"={c}{inc}*{N['margem']}-{c}{cu}" for c in YC], M1, "sum", b=True)
        irl = s.linha(f"ir_{k}", "IR e CSLL", [f"=-{c}{eb}*{N['ir']}" for c in YC], M1, "sum")
        lu = s.linha(f"lu_{k}", "Lucro incremental", [f"={c}{eb}+{c}{irl}" for c in YC], M1, "sum", b=True)
        gi = s.linha(f"gi_{k}", "Capital de giro da receita incremental", [f"=-C{inc}*{N['giro']}"] + [f"=-({c}{inc}-{YC[i - 1]}{inc})*{N['giro']}" for i, c in enumerate(YC) if i], M1, "sum")
        if k == "Nordeste":
            rcn = N["rc_Nordeste"]
            pz = s.linha("pz_Nordeste", "Prazo ao lojista de bairro (saldo a saldo)",
                         [f"=-C{rcn}*{N['eleg']}*{N['dias']}/365"] + [f"=-({c}{rcn}-{YC[i - 1]}{rcn})*{N['eleg']}*{N['dias']}/365" for i, c in enumerate(YC) if i], M1, "sum")
        else:
            pz = s.linha(f"pz_{k}", "Prazo (não há)", [0] * 8, M1, "sum")
        cx = s.linha(f"cx_{k}", "Caixa incremental", [f"={c}{lu}+{c}{gi}+{c}{pz}" for c in YC], M1, "sum", b=True)
        s.r += 1
    s.put(f"B{s.r}", "Total das três regiões", hdr=True)
    s.r += 1
    tot = lambda pref: "+".join(f"{{c}}{N[pref + k]}" for k in TESE)
    s.linha("t_inc", "Receita incremental", [("=" + tot("inc_")).format(c=c) for c in YC], M1, "sum", b=True)
    s.linha("t_eb", "EBITDA incremental", [("=" + tot("eb_")).format(c=c) for c in YC], M1, "sum", b=True)
    s.linha("t_lu", "Lucro incremental", [("=" + tot("lu_")).format(c=c) for c in YC], M1, "sum", b=True)
    s.linha("t_gi", "Capital de giro", [("=" + tot("gi_")).format(c=c) for c in YC], M1, "sum")
    s.linha("t_pz", "Prazo do Nordeste", [f"={c}{N['pz_Nordeste']}" for c in YC], M1, "sum")
    tcx = s.linha("t_cx", "Caixa incremental", [("=" + tot("cx_")).format(c=c) for c in YC], M1, "sum", b=True)
    ac = s.linha("t_ac", "Caixa incremental acumulado", [f"=C{tcx}"] + [f"={YC[i - 1]}{s.r}+{c}{tcx}" for i, c in enumerate(YC) if i], M1)
    fd = s.linha("fd", "Fator de desconto", [f"=1/(1+{N['wacc']})^{c}{an}" for c in YC], "0.000")
    vp = s.linha("vp", "Caixa a valor presente", [f"={c}{tcx}*{c}{fd}" for c in YC], M1, "sum", b=True)
    s.r += 1

    s.header("Síntese", ["Valor", "Leitura"], ["C", "D"])
    for k in TESE:
        s.premissa(f"vpl_{k}", f"VPL {k}", f"=SUMPRODUCT(C{N['cx_' + k]}:J{N['cx_' + k]},C{fd}:J{fd})", M1, "data-base 31/12/2025, sem perpetuidade", inp=False)
    s.premissa("vpl", "VPL das três regiões", f"=SUM(C{s.r - 3}:C{s.r - 1})", M1, "soma das regiões", inp=False)
    s.premissa("chk", "Checagem: VPL − Σ caixa a valor presente (deve ser 0)", f"={N['vpl']}-K{vp}", M2, "", inp=False)
    s.premissa("tir", "TIR do caixa incremental", f"=IFERROR(IRR(C{tcx}:J{tcx}),\"n.a.\")", P1, "", inp=False)
    s.premissa("payback", "Ano em que o caixa acumulado fica positivo",
               f"=IFERROR(INDEX(C{s.n['ano']}:J{s.n['ano']},MATCH(TRUE,INDEX(C{ac}:J{ac}>=0,0),0))+2025,\"após 2033\")", I0, "", inp=False)
    s.premissa("vpb", "VP do benefício (margem depois de IR e capital de giro)",
               f"=SUMPRODUCT(C{N['t_inc']}:J{N['t_inc']},C{fd}:J{fd})*{N['margem']}*(1-{N['ir']})+SUMPRODUCT(C{N['t_gi']}:J{N['t_gi']},C{fd}:J{fd})", M1, "", inp=False)
    s.premissa("vpc", "VP do custo do programa depois de IR", f"=SUMPRODUCT(C{custo_ssev}:J{custo_ssev},C{fd}:J{fd})*({cse}+{cs}+{cne})/({cse}+{cs})*(1-{N['ir']})", M1, "", inp=False)
    s.premissa("vpp", "VP do prazo do Nordeste", f"=-SUMPRODUCT(C{N['t_pz']}:J{N['t_pz']},C{fd}:J{fd})", M1, "", inp=False)
    s.premissa("chk2", "Checagem: benefício − custo − prazo − VPL (deve ser 0)", f"={N['vpb']}-{N['vpc']}-{N['vpp']}-{N['vpl']}", M2, "", inp=False)
    s.premissa("be", "Erosão evitada que zera o VPL", f"={N['erosao']}*({N['vpc']}+{N['vpp']})/{N['vpb']}", P2, "o VPL é linear na erosão", inp=False)
    s.premissa("acum", "Caixa incremental acumulado 2026-2033", f"=J{ac}", M1, "", inp=False)
    s.premissa("vinc", "Volume incremental 2033 [kt]", f"=J{N['vol_inc']}", M1, "", inp=False)
    s.r += 1

    # sensibilidades (tabelas de dados do Excel: recalculam)
    s.put(f"B{s.r}", "Sensibilidade · VPL das três regiões: erosão evitada (linhas) × margem do incremental (colunas)", hdr=True)
    s.r += 1
    t0 = s.r
    s.put(f"B{t0}", f"={N['vpl']}", fmt=M1, b=True)
    margens = [0.168, 0.198, 0.228, 0.258, 0.288]
    erosoes = [0.01, 0.015, 0.02, 0.025, 0.03, 0.04]
    for i, mg in enumerate(margens):
        s.put(f"{YC[i]}{t0}", mg, fmt=P1, b=True)
    for j, e in enumerate(erosoes):
        s.put(f"B{t0 + 1 + j}", e, fmt=P1, b=True)
    s.tabelas.append({"rng": f"B{t0}:G{t0 + len(erosoes)}", "row": N["margem"], "col": N["erosao"]})
    s.r = t0 + len(erosoes) + 2
    s.put(f"B{s.r}", "Sensibilidade · VPL do Nordeste: crescimento real do NE (linhas) × dias de prazo ao lojista (colunas)", hdr=True)
    s.r += 1
    t1 = s.r
    s.put(f"B{t1}", f"={N['vpl_Nordeste']}", fmt=M1, b=True)
    dias = [0, 5, 9, 15, 20]
    gne = [0.0, 0.01, 0.02, 0.03]
    for i, d in enumerate(dias):
        s.put(f"{YC[i]}{t1}", d, fmt=I0, b=True)
    for j, gg in enumerate(gne):
        s.put(f"B{t1 + 1 + j}", gg, fmt=P1, b=True)
    s.tabelas.append({"rng": f"B{t1}:G{t1 + len(gne)}", "row": N["dias"], "col": f"$D${N['r_Nordeste']}"})
    s.r = t1 + len(gne) + 2
    s.put(f"B{s.r}", "Leitura: o caso-base mantém 35% onde a erosão aconteceria; se o share não cair sem o programa, o custo e o prazo destroem valor. "
                    "Reforma Casa Brasil, kit de ligação e linha de entrada ficam fora da base (upside).")
    return {"aba": s.nome, "ops": s.ops, "tabelas": s.tabelas, "nomes": N,
            "larguras": {"A": 2, "B": 52, "C:K": 10}, "sens": {"margens": margens, "erosoes": erosoes, "dias": dias, "gne": gne}}


def main():
    r = calcula()
    t = r["tot"]
    # sensibilidades em Python (para a conferência e o texto)
    sens1 = [[calcula(p={"erosao": e, "margem": m})["tot"]["vpl"] for m in [0.168, 0.198, 0.228, 0.258, 0.288]] for e in [0.01, 0.015, 0.02, 0.025, 0.03, 0.04]]
    sens2 = [[calcula(p={"dias_ne": d}, g={"Nordeste": gg})["Nordeste"]["vpl"] for d in [0, 5, 9, 15, 20]] for gg in [0.0, 0.01, 0.02, 0.03]]
    # ponte contra a F45 (só S + SE): F45 43,5 → mesma conta com o mercado e o IPCA novos
    sse_novo = r["Sudeste"]["vpl"] + r["Sul"]["vpl"]
    ne_sem_prazo = calcula(p={"dias_ne": 0})["Nordeste"]["vpl"]
    out = {
        "premissas": {**P, "chave": CHAVE, "g": G, "s0": S0, "ipca": IPCA, "custo_sse": CUSTO_SSE},
        "mercado_br_25": r["mercado_br_25"], "rec_balcao_25": r["rec_balcao_25"],
        "mercado_25": {k: r[k]["mercado_25"] for k in REG},
        "vpl": {k: r[k]["vpl"] for k in TESE} | {"total": t["vpl"]},
        "vpl_ne_sem_prazo": ne_sem_prazo,
        "anual": {campo: [float(x) for x in t[campo]] for campo in ["inc", "custo", "ebitda", "lucro", "giro", "prazo", "caixa", "acum", "rec_com", "rec_sem", "cresc_com", "cresc_sem", "vol_com", "vol_sem", "vp"]},
        "regiao_anual": {k: {c: [float(x) for x in r[k][c]] for c in r[k] if isinstance(r[k][c], np.ndarray)} for k in REG},
        "tir": t["tir"], "payback": t["payback"], "vp_beneficio": t["vp_beneficio"], "vp_custo": t["vp_custo"], "vp_prazo": t["vp_prazo"],
        "erosao_breakeven": t["erosao_breakeven"], "sens_erosao_margem": sens1, "sens_ne_g_dias": sens2,
        "ponte": {"f45_sse": 43.5, "f53_sse": sse_novo, "f53_ne": r["Nordeste"]["vpl"], "f53_total": t["vpl"]},
        "fator": [float(x) for x in r["fator"]], "idx": [float(x) for x in r["idx"]],
    }
    RES.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    for grupo, nome in [(True, "tese_autoconstrucao_grupo.json"), (False, "tese_autoconstrucao_avulso.json")]:
        spec = monta(grupo)
        (OUTD / nome).write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    print(f"mercado Brasil 2025 {r['mercado_br_25']:.1f}; balcão 2025 {r['rec_balcao_25']:.1f}")
    print({k: round(r[k]['mercado_25'], 1) for k in REG})
    print("VPL", {k: round(v, 1) for k, v in out["vpl"].items()}, "NE sem prazo", round(ne_sem_prazo, 1))
    for campo in ["inc", "ebitda", "lucro", "giro", "prazo", "caixa", "acum", "cresc_com", "cresc_sem", "vol_com", "vol_sem"]:
        print(campo, [round(float(x), 3 if campo.startswith("cresc") else 1) for x in t[campo]])
    print("TIR", t["tir"], "payback", t["payback"], "breakeven erosão", round(t["erosao_breakeven"], 4))
    print("vp ben/custo/prazo", round(t["vp_beneficio"], 1), round(t["vp_custo"], 1), round(t["vp_prazo"], 1))
    print("sens1", [[round(x, 1) for x in l] for l in sens1])
    print("sens2", [[round(x, 1) for x in l] for l in sens2])


if __name__ == "__main__":
    main()
