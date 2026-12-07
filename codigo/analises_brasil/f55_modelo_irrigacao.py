# -*- coding: utf-8 -*-
"""F55 (21/10/2026) — Tese da irrigação: surfar em todo o país e ganhar share no Sudeste e no Nordeste (PVC-O pelos integradores e polo
do Vale do São Francisco a partir de Escada). Modelo de retorno 2026-2033.

Mesma arquitetura da F53 (f53_modelo_autoconstrucao.py): uma especificação gera o cálculo em Python, a aba Tese_Irrigacao do Excel do
grupo (premissas ligadas a Modelo, WACC e Macro) e o avulso teses_finais/Brasil/4_excel_avulsos/drivers/Irrigacao_Brasil_F55.xlsx. Aplicação: f53_aplica_com.ps1.

Mecânica:
  receita de irrigação 2025 = 6,7% × receita Brasil; mercado 2025 = receita ÷ Σ(chave × share), share de 20,8% em todas as regiões
  mercado (r, t) = mercado (r, t−1) × (1 + crescimento real r, t) × (1 + IPCA t); real de 0% em 2026 (ciclo) e por região depois
  sem decisão: share de 20,8% (surfar); com decisão no SE e no NE: 20,8% → 27,5% (a média da Tigre no setor) em cinco anos (com quatro, 2027 cresceria 12,5%, acima da trava de 12%)
  EBITDA = receita incremental × 22,8% − custo da equipe agro; caixa = lucro − capital de giro (21,6%) − prazo de safra (opção, 0 na base)
  volume = receita ÷ (R$ 14,17/kg × índice do IPCA), o preço que fecha o mercado M1 com os 67 kt do IBPVC
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
OUTD = RAIZ / "codigo" / "analises_brasil" / "f55_ops"
OUTD.mkdir(exist_ok=True)
RES = RAIZ / "teses_finais" / "Brasil" / "dados" / "irrigacao" / "f55_resultado.json"

ANOS = list(range(2026, 2034))
YC = list("CDEFGHIJ")
REG = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]
TESE = ["Sudeste", "Nordeste"]

P = {
    "rec25": 2983.189, "mix": 0.067, "s0": 0.208, "alvo": 0.275, "rampa": 5, "margem": 0.228, "ir": 0.2426362942656078,
    "wacc": 0.15553317184349538, "giro": (60.937052035823136 + (88.92319961750007 - 58.06065112110186) * (2869.543 / 4928.547)) / 365,
    "dias_safra": 0, "eleg": 0.5, "preco_kg": 949.333 / 67, "g2026": 0.0,
}
CHAVE = {"Sudeste": 0.4904, "Sul": 0.1251, "Nordeste": 0.2306, "Centro-Oeste": 0.1256, "Norte": 0.0282}  # F54, Irrigacao_Regional!G60:G64
G = {"Sudeste": 0.02, "Sul": 0.005, "Nordeste": 0.03, "Centro-Oeste": 0.01, "Norte": 0.005}             # F54 §6, a partir de 2027
IPCA = [0.051, 0.046, 0.04, 0.038, 0.038, 0.038, 0.038, 0.038]                                       # Excel do grupo, Macro!H6:O6
CUSTO = {"Sudeste": [3.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0], "Nordeste": [2.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5]}  # [est] equipe agro + lançamento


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


def calcula(p=None, g=None):
    p = {**P, **(p or {})}
    g = {**G, **(g or {})}
    r = {}
    ri25 = p["rec25"] * p["mix"]
    m25 = ri25 / (sum(CHAVE.values()) * p["s0"])
    r["rec_irrig_25"], r["mercado_br_25"] = ri25, m25
    idx = np.cumprod([1 + x for x in IPCA])
    rampa = np.array([min((a - 2025) / p["rampa"], 1) for a in ANOS])
    fator = np.array([1 / (1 + p["wacc"]) ** (a - 2025) for a in ANOS])
    r["idx"], r["fator"] = idx, fator
    for k in REG:
        gk = [p["g2026"]] + [g[k]] * 7
        merc = m25 * CHAVE[k] * np.cumprod([(1 + a) * (1 + b) for a, b in zip(gk, IPCA)])
        sem = merc * p["s0"]
        com = merc * (p["s0"] + (p["alvo"] - p["s0"]) * rampa) if k in TESE else sem
        r[k] = {"mercado_25": m25 * CHAVE[k], "mercado": merc, "rec_sem": sem, "rec_com": com, "inc": com - sem,
                "vol_com": com * 1e6 / (p["preco_kg"] * 1000 * idx) / 1000, "vol_sem": sem * 1e6 / (p["preco_kg"] * 1000 * idx) / 1000}
    for k in TESE:
        d = r[k]
        d["custo"] = np.array(CUSTO[k])
        d["ebitda"] = d["inc"] * p["margem"] - d["custo"]
        d["ir"] = -d["ebitda"] * p["ir"]
        d["lucro"] = d["ebitda"] + d["ir"]
        d["giro"] = -np.diff(np.concatenate([[0], d["inc"]])) * p["giro"]
        saldo = d["rec_com"] * p["eleg"] * p["dias_safra"] / 365
        d["prazo"] = -np.diff(np.concatenate([[0], saldo]))
        d["caixa"] = d["lucro"] + d["giro"] + d["prazo"]
        d["vpl"] = float((d["caixa"] * fator).sum())
    t = {}
    for c in ["inc", "custo", "ebitda", "ir", "lucro", "giro", "prazo", "caixa"]:
        t[c] = sum(r[k][c] for k in TESE)
    for c in ["rec_com", "rec_sem", "vol_com", "vol_sem", "mercado"]:
        t[c] = sum(r[k][c] for k in REG)
    t["acum"] = np.cumsum(t["caixa"])
    t["vp"] = t["caixa"] * fator
    t["vpl"] = float(t["vp"].sum())
    t["vp_beneficio"] = float((t["inc"] * p["margem"] * (1 - p["ir"]) * fator).sum() + (t["giro"] * fator).sum())
    t["vp_custo"] = float((t["custo"] * (1 - p["ir"]) * fator).sum())
    t["vp_prazo"] = float((-t["prazo"] * fator).sum())
    t["ganho_breakeven"] = (p["alvo"] - p["s0"]) * (t["vp_custo"] + t["vp_prazo"]) / t["vp_beneficio"]
    t["cresc_com"] = t["rec_com"] / np.concatenate([[ri25], t["rec_com"][:-1]]) - 1
    t["cresc_sem"] = t["rec_sem"] / np.concatenate([[ri25], t["rec_sem"][:-1]]) - 1
    pos = [a for a, v in zip(ANOS, t["acum"]) if v >= 0]
    t["payback"] = pos[0] if pos else None
    t["tir"] = tir(list(t["caixa"]))
    r["tot"] = t
    return r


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

    def linha(self, nome, rot, vals, fmt, total=None, b=False, inp=False):
        self.put(f"B{self.r}", rot, b=True)
        for c, v in zip(YC, vals):
            if v is not None:
                self.put(f"{c}{self.r}", v, fmt=fmt, b=b, inp=inp and not (isinstance(v, str) and v.startswith("=")))
        if total == "sum":
            self.put(f"K{self.r}", f"=SUM(C{self.r}:J{self.r})", fmt=fmt, b=b)
        self.n[nome] = str(self.r)
        self.r += 1
        return self.r - 1


def monta(grupo: bool) -> dict:
    s = Aba("Tese_Irrigacao")
    N = s.n
    s.put("B1", "Tese da irrigação — surfar no país e ganhar share no Sudeste e no Nordeste (F55) · R$ mi nominais, salvo indicação · [est]", b=True)
    s.header("Premissas gerais", ["Valor", "Fonte"], ["C", "D"])
    s.premissa("rec25", "Receita Brasil da Tigre 2025", "=Modelo!G18/1000" if grupo else P["rec25"], M1, "DFP 2025, segmento Brasil (Modelo!G18 do grupo)")
    s.premissa("mix", "Irrigação na receita Brasil", P["mix"], P1, "premissa do projeto (conversa com a CFO)")
    s.premissa("ri25", "Receita de irrigação 2025", f"={N['rec25']}*{N['mix']}", M1, "conta")
    s.premissa("s0", "Share da Tigre na irrigação (todas as regiões)", P["s0"], P1, "mestre §2.2; implícito de 15% a 32% (F54) [est]")
    s.premissa("alvo", "Share-alvo no Sudeste e no Nordeste", P["alvo"], P1, "média da Tigre no setor (27,5%), a régua de saneamento e incorporadoras")
    s.premissa("rampa", "Rampa do ganho [anos]", P["rampa"], I0, "venda por projeto e ciclo de baixa; com 4 anos, 2027 passaria a trava de +12%")
    s.premissa("g26", "Crescimento real em 2026 (todas)", P["g2026"], P1, "ciclo: Lindsay, Valmont e ITR 2T26 (F54 §5)")
    s.premissa("margem", "Margem EBITDA do incremental", P["margem"], P1, "17,1% + 5,7 pontos de diluição (F31)")
    s.premissa("ir", "IR e CSLL", "=Modelo!G14" if grupo else P["ir"], P1, "alíquota corrente 2025 (Modelo!G14)")
    s.premissa("wacc", "WACC", "=WACC!E37" if grupo else P["wacc"], P2, "aba WACC do grupo")
    s.premissa("giro", "Capital de giro da receita nova (sem prazo extra)",
               "=(Modelo!G123+(Modelo!G126-Modelo!G129)*(-Modelo!G23/Modelo!G22))/365" if grupo else P["giro"], P1, "fórmula do grupo sem os +9 dias")
    s.premissa("dias", "Prazo de safra a mais [dias] (opção I3; 0 na base)", P["dias_safra"], I0, "pagamento na colheita; testado na sensibilidade")
    s.premissa("eleg", "Receita do SE e do NE que receberia o prazo de safra", P["eleg"], P1, "revendas agrícolas [est]")
    s.premissa("preco", "Preço do tubo de irrigação 2025 [R$/kg]", P["preco_kg"], M2, "R$ 949 mi ÷ 67 kt (fecha o M1 da F54 com o IBPVC)")
    s.r += 1

    s.header("Regiões", ["Chave", "Crescimento real 2027+", "Decisão", "Mercado 2025", "Fonte"], ["C", "D", "E", "F", "G"])
    r0 = s.r
    for k in REG:
        s.put(f"B{s.r}", k, b=True)
        s.put(f"C{s.r}", CHAVE[k], fmt=P1, inp=True)
        s.put(f"D{s.r}", G[k], fmt=P1, inp=True)
        s.put(f"E{s.r}", "ganhar share" if k in TESE else "surfar")
        N[f"r_{k}"] = s.r
        s.r += 1
    r1 = s.r - 1
    s.put(f"B{s.r}", "Brasil", b=True)
    s.put(f"C{s.r}", f"=SUM(C{r0}:C{r1})", fmt=P1, b=True)
    N["mbr"] = f"$F${s.r}"
    s.put(f"F{s.r}", f"={N['ri25']}/(C{s.r}*{N['s0']})", fmt=M1, b=True)
    for k in REG:
        rr = N[f"r_{k}"]
        s.put(f"F{rr}", f"={N['mbr']}*C{rr}", fmt=M1)
    s.put(f"G{r0}", "chave: F54, média de área de tubo (Censo 2017) e crédito de irrigação (SICOR 2024-25)")
    s.put(f"G{r0 + 1}", "crescimento: F54 §6; mercado 2025 = receita de irrigação ÷ share (calibra na receita realizada)")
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
                    [f"=$F${rr}*(1+{N['g26']})*(1+C{ip})"] + [f"={YC[i - 1]}{s.r}*(1+$D${rr})*(1+{c}{ip})" for i, c in enumerate(YC) if i], M1)
        rs = s.linha(f"rs_{k}", "Receita sem a decisão (surfar)", [f"={c}{m}*{N['s0']}" for c in YC], M1, "sum")
        if k in TESE:
            sc = s.linha(f"sc_{k}", "Share com a decisão", [f"={N['s0']}+({N['alvo']}-{N['s0']})*MIN({c}{an}/{N['rampa']},1)" for c in YC], P1)
            rc = s.linha(f"rc_{k}", "Receita com a decisão", [f"={c}{m}*{c}{sc}" for c in YC], M1, "sum")
            s.linha(f"inc_{k}", "Receita incremental", [f"={c}{rc}-{c}{rs}" for c in YC], M1, "sum", b=True)
        else:
            N[f"rc_{k}"] = str(rs)
        s.r += 1

    s.header("Irrigação Brasil e volume", [f"{a}E" for a in ANOS] + ["2026-33"])
    som = lambda pref: "+".join(f"{{c}}{N[pref + k]}" for k in REG)
    tc = s.linha("tot_com", "Receita de irrigação com a decisão", [("=" + som("rc_")).format(c=c) for c in YC], M1, "sum", b=True)
    ts = s.linha("tot_sem", "Receita de irrigação sem a decisão", [("=" + som("rs_")).format(c=c) for c in YC], M1, "sum")
    s.linha("cr_com", "Crescimento anual com a decisão", [f"=C{tc}/{N['ri25']}-1"] + [f"={c}{tc}/{YC[i - 1]}{tc}-1" for i, c in enumerate(YC) if i], P1)
    s.linha("cr_sem", "Crescimento anual sem a decisão", [f"=C{ts}/{N['ri25']}-1"] + [f"={c}{ts}/{YC[i - 1]}{ts}-1" for i, c in enumerate(YC) if i], P1)
    vc = s.linha("vol_com", "Volume de irrigação com a decisão [kt]", [f"={c}{tc}/({N['preco']}*{c}{ix})" for c in YC], M1)
    s.linha("vol_sem", "Volume de irrigação sem a decisão [kt]", [f"={c}{ts}/({N['preco']}*{c}{ix})" for c in YC], M1)
    s.linha("vol_inc", "Volume incremental [kt]", [f"={c}{vc}-{c}{s.r - 1}" for c in YC], M1, "sum", b=True)
    s.linha("trava", "Trava: crescimento entre −5% e +12% (1 = ok)",
            [f"=IF(AND({c}{N['cr_com']}>=-0.05,{c}{N['cr_com']}<=0.12,{c}{N['cr_sem']}>=-0.05,{c}{N['cr_sem']}<=0.12),1,0)" for c in YC], I0)
    s.r += 1

    s.header("Resultado incremental", [f"{a}E" for a in ANOS] + ["2026-33"])
    for k in TESE:
        s.put(f"B{s.r}", k, hdr=True)
        s.r += 1
        inc = N[f"inc_{k}"]
        cu = s.linha(f"cu_{k}", "Custo da equipe agro e do lançamento", CUSTO[k], M1, "sum", inp=True)
        eb = s.linha(f"eb_{k}", "EBITDA incremental", [f"={c}{inc}*{N['margem']}-{c}{cu}" for c in YC], M1, "sum", b=True)
        irl = s.linha(f"ir_{k}", "IR e CSLL", [f"=-{c}{eb}*{N['ir']}" for c in YC], M1, "sum")
        lu = s.linha(f"lu_{k}", "Lucro incremental", [f"={c}{eb}+{c}{irl}" for c in YC], M1, "sum", b=True)
        gi = s.linha(f"gi_{k}", "Capital de giro da receita incremental",
                     [f"=-C{inc}*{N['giro']}"] + [f"=-({c}{inc}-{YC[i - 1]}{inc})*{N['giro']}" for i, c in enumerate(YC) if i], M1, "sum")
        rc = N[f"rc_{k}"]
        pz = s.linha(f"pz_{k}", "Prazo de safra (saldo a saldo)",
                     [f"=-C{rc}*{N['eleg']}*{N['dias']}/365"] + [f"=-({c}{rc}-{YC[i - 1]}{rc})*{N['eleg']}*{N['dias']}/365" for i, c in enumerate(YC) if i], M1, "sum")
        s.linha(f"cx_{k}", "Caixa incremental", [f"={c}{lu}+{c}{gi}+{c}{pz}" for c in YC], M1, "sum", b=True)
        s.r += 1
    s.put(f"B{s.r}", "Total do Sudeste e do Nordeste", hdr=True)
    s.r += 1
    tot = lambda pref: "+".join(f"{{c}}{N[pref + k]}" for k in TESE)
    s.linha("t_inc", "Receita incremental", [("=" + tot("inc_")).format(c=c) for c in YC], M1, "sum", b=True)
    s.linha("t_cu", "Custo da equipe agro", [("=" + tot("cu_")).format(c=c) for c in YC], M1, "sum")
    s.linha("t_eb", "EBITDA incremental", [("=" + tot("eb_")).format(c=c) for c in YC], M1, "sum", b=True)
    s.linha("t_lu", "Lucro incremental", [("=" + tot("lu_")).format(c=c) for c in YC], M1, "sum", b=True)
    s.linha("t_gi", "Capital de giro", [("=" + tot("gi_")).format(c=c) for c in YC], M1, "sum")
    s.linha("t_pz", "Prazo de safra", [("=" + tot("pz_")).format(c=c) for c in YC], M1, "sum")
    tcx = s.linha("t_cx", "Caixa incremental", [("=" + tot("cx_")).format(c=c) for c in YC], M1, "sum", b=True)
    ac = s.linha("t_ac", "Caixa incremental acumulado", [f"=C{tcx}"] + [f"={YC[i - 1]}{s.r}+{c}{tcx}" for i, c in enumerate(YC) if i], M1)
    fd = s.linha("fd", "Fator de desconto", [f"=1/(1+{N['wacc']})^{c}{an}" for c in YC], "0.000")
    vp = s.linha("vp", "Caixa a valor presente", [f"={c}{tcx}*{c}{fd}" for c in YC], M1, "sum", b=True)
    s.r += 1

    s.header("Síntese", ["Valor", "Leitura"], ["C", "D"])
    for k in TESE:
        s.premissa(f"vpl_{k}", f"VPL {k}", f"=SUMPRODUCT(C{N['cx_' + k]}:J{N['cx_' + k]},C{fd}:J{fd})", M1, "data-base 31/12/2025, sem perpetuidade", inp=False)
    s.premissa("vpl", "VPL do Sudeste e do Nordeste", f"=SUM(C{s.r - 2}:C{s.r - 1})", M1, "soma das regiões", inp=False)
    s.premissa("chk", "Checagem: VPL − Σ caixa a valor presente (deve ser 0)", f"={N['vpl']}-K{vp}", M2, "", inp=False)
    s.premissa("tir", "TIR do caixa incremental", f"=IFERROR(IRR(C{tcx}:J{tcx}),\"n.a.\")", P1, "", inp=False)
    s.premissa("payback", "Ano em que o caixa acumulado fica positivo",
               f"=IFERROR(INDEX(C{an}:J{an},MATCH(TRUE,INDEX(C{ac}:J{ac}>=0,0),0))+2025,\"após 2033\")", I0, "", inp=False)
    s.premissa("vpb", "VP do benefício (margem depois de IR e capital de giro)",
               f"=SUMPRODUCT(C{N['t_inc']}:J{N['t_inc']},C{fd}:J{fd})*{N['margem']}*(1-{N['ir']})+SUMPRODUCT(C{N['t_gi']}:J{N['t_gi']},C{fd}:J{fd})", M1, "", inp=False)
    s.premissa("vpc", "VP do custo da equipe depois de IR", f"=SUMPRODUCT(C{N['t_cu']}:J{N['t_cu']},C{fd}:J{fd})*(1-{N['ir']})", M1, "", inp=False)
    s.premissa("vpp", "VP do prazo de safra", f"=-SUMPRODUCT(C{N['t_pz']}:J{N['t_pz']},C{fd}:J{fd})", M1, "", inp=False)
    s.premissa("chk2", "Checagem: benefício − custo − prazo − VPL (deve ser 0)", f"={N['vpb']}-{N['vpc']}-{N['vpp']}-{N['vpl']}", M2, "", inp=False)
    s.premissa("be", "Ganho de share que zera o VPL [pontos]", f"=({N['alvo']}-{N['s0']})*({N['vpc']}+{N['vpp']})/{N['vpb']}", P2,
               "linear no ganho com o prazo em zero", inp=False)
    s.premissa("acum", "Caixa incremental acumulado 2026-2033", f"=J{ac}", M1, "", inp=False)
    s.premissa("vinc", "Volume incremental 2033 [kt]", f"=J{N['vol_inc']}", M1, "", inp=False)
    s.r += 1

    s.put(f"B{s.r}", "Sensibilidade · VPL do SE e do NE: share-alvo (linhas) × margem do incremental (colunas)", hdr=True)
    s.r += 1
    t0 = s.r
    s.put(f"B{t0}", f"={N['vpl']}", fmt=M1, b=True)
    margens = [0.168, 0.198, 0.228, 0.258, 0.288]
    alvos = [0.22, 0.235, 0.25, 0.275, 0.30]
    for i, mg in enumerate(margens):
        s.put(f"{YC[i]}{t0}", mg, fmt=P1, b=True)
    for j, a in enumerate(alvos):
        s.put(f"B{t0 + 1 + j}", a, fmt=P1, b=True)
    s.tabelas.append({"rng": f"B{t0}:G{t0 + len(alvos)}", "row": N["margem"], "col": N["alvo"]})
    s.r = t0 + len(alvos) + 2
    s.put(f"B{s.r}", "Sensibilidade · VPL do SE e do NE: dias de prazo de safra (linhas) × receita que recebe o prazo (colunas)", hdr=True)
    s.r += 1
    t1 = s.r
    s.put(f"B{t1}", f"={N['vpl']}", fmt=M1, b=True)
    elegs = [0.25, 0.5, 0.75]
    dias = [0, 30, 60, 90]
    for i, e in enumerate(elegs):
        s.put(f"{YC[i]}{t1}", e, fmt=P1, b=True)
    for j, d in enumerate(dias):
        s.put(f"B{t1 + 1 + j}", d, fmt=I0, b=True)
    s.tabelas.append({"rng": f"B{t1}:E{t1 + len(dias)}", "row": N["eleg"], "col": N["dias"]})
    s.r = t1 + len(dias) + 2
    s.put(f"B{s.r}", "Leitura: Sul, Centro-Oeste e Norte surfam no share atual; a decisão vale só onde o PVC e a fábrica estão (SE e NE). "
                    "O prazo de safra fica fora da base porque só consome caixa se não trouxer share além dos 27,5%.")
    return {"aba": s.nome, "ops": s.ops, "tabelas": s.tabelas, "nomes": N, "larguras": {"A": 2, "B": 52, "C:K": 10},
            "sens": {"margens": margens, "alvos": alvos, "elegs": elegs, "dias": dias}}


def main():
    r = calcula()
    t = r["tot"]
    sens1 = [[calcula(p={"alvo": a, "margem": m})["tot"]["vpl"] for m in [0.168, 0.198, 0.228, 0.258, 0.288]] for a in [0.22, 0.235, 0.25, 0.275, 0.30]]
    sens2 = [[calcula(p={"dias_safra": d, "eleg": e})["tot"]["vpl"] for e in [0.25, 0.5, 0.75]] for d in [0, 30, 60, 90]]
    out = {
        "premissas": {**P, "chave": CHAVE, "g": G, "ipca": IPCA, "custo": CUSTO},
        "rec_irrig_25": r["rec_irrig_25"], "mercado_br_25": r["mercado_br_25"], "mercado_25": {k: r[k]["mercado_25"] for k in REG},
        "vpl": {k: r[k]["vpl"] for k in TESE} | {"total": t["vpl"]},
        "anual": {c: [float(x) for x in t[c]] for c in ["inc", "custo", "ebitda", "lucro", "giro", "prazo", "caixa", "acum", "rec_com", "rec_sem",
                                                       "cresc_com", "cresc_sem", "vol_com", "vol_sem", "vp"]},
        "regiao_anual": {k: {c: [float(x) for x in r[k][c]] for c in r[k] if isinstance(r[k][c], np.ndarray)} for k in REG},
        "tir": t["tir"], "payback": t["payback"], "vp_beneficio": t["vp_beneficio"], "vp_custo": t["vp_custo"], "vp_prazo": t["vp_prazo"],
        "ganho_breakeven": t["ganho_breakeven"], "sens_alvo_margem": sens1, "sens_dias_eleg": sens2,
        "fator": [float(x) for x in r["fator"]], "idx": [float(x) for x in r["idx"]],
    }
    RES.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    for grupo, nome in [(True, "tese_irrigacao_grupo.json"), (False, "tese_irrigacao_avulso.json")]:
        (OUTD / nome).write_text(json.dumps(monta(grupo), ensure_ascii=False), encoding="utf-8")
    print(f"mercado 2025 {r['mercado_br_25']:.1f}; receita irrigação 2025 {r['rec_irrig_25']:.1f}")
    print({k: round(r[k]['mercado_25'], 1) for k in REG})
    print("VPL", {k: round(v, 1) for k, v in out["vpl"].items()})
    for c in ["inc", "custo", "ebitda", "lucro", "giro", "caixa", "acum", "cresc_com", "cresc_sem", "vol_com", "vol_sem", "rec_com", "rec_sem"]:
        print(c, [round(float(x), 3 if c.startswith("cresc") else 1) for x in t[c]])
    print("TIR", t["tir"], "payback", t["payback"], "breakeven ganho", round(t["ganho_breakeven"], 4))
    print("sens1", [[round(x, 1) for x in l] for l in sens1])
    print("sens2", [[round(x, 1) for x in l] for l in sens2])


if __name__ == "__main__":
    main()
