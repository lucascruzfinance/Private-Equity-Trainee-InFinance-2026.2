# -*- coding: utf-8 -*-
"""F50b (20/10/2026): conferencia independente do modelo de turnaround da Tigre USA (tres decisoes).

Le os inputs gravados na aba EUA_Operacao (valores calculados pelo Excel), refaz receita, EBITDA por decisao, lucro sem e
com decisao, FCFF e VPL sem usar o motor f50_modelo_retorno_eua.py e compara com:
  [1] as formulas do Excel (secoes 3, 5, 7 e 8);
  [2] os CSVs do motor (projecao_modelo_eua.csv e retorno_decisoes_eua.csv);
  [3] o bloco F50 da E5_Deck (linhas 552-629) e as checagens;
  [4] a regra do autor: prejuizo cai ate o breakeven, lucro positivo e crescente depois, sem plug.
Uso: python f50_confere_modelo_eua.py   (depois do patch COM)
"""
import csv
import sys
from pathlib import Path

import openpyxl

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
DADOS = RAIZ / "teses_finais" / "EUA" / "dados"
wb = openpyxl.load_workbook(RAIZ / "Excel_Trainee_Tigre.xlsx", data_only=True, read_only=True)
ws, e5 = wb["EUA_Operacao"], wb["E5_Deck"]
COLS = "CDEFGHIJ"
falhas, ok = [], 0


def v(sh, a):
    x = sh[a].value
    return float(x) if isinstance(x, (int, float)) else x


def confere(nome, a, b, tol=0.01):
    global ok
    if a is None or b is None or abs(float(a) - float(b)) > tol:
        falhas.append(f"{nome}: {a} x {b}")
    else:
        ok += 1


# Proxy da venda cruzada refeita a partir dos inputs da RWC.
proxy = (v(ws, "C41") / v(ws, "C43") - v(ws, "C42") - v(ws, "C44")) / (v(ws, "C46") - v(ws, "C47") + v(ws, "C48"))
confere("proxy RWC C50", proxy, v(ws, "C50"), 1e-6)
cross_pp = proxy * v(ws, "C51")
rec0, g, wacc, t = v(ws, "C38"), v(ws, "C24"), v(ws, "C25"), v(ws, "C26")
mc, giro, pme, cogs, pool, carry = (v(ws, a) for a in ("C27", "C28", "C29", "C30", "C31", "C32"))
m_base, da = v(ws, "C35"), v(ws, "C36")
cx, esp, serv, est, log = (v(ws, a) for a in ("E58", "E59", "E60", "E61", "E62"))
estoque = rec0 * cogs * pme / 365
lib_cum = [0.20, 0.70, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
ni_sem, ni_com, fcff, prev_rev = [], [], [], 0.0
for i, c in enumerate(COLS):
    rec = rec0 * (1 + g) ** i
    r1, r2 = v(ws, f"{c}77"), v(ws, f"{c}78")
    juros = v(ws, f"{c}72")
    e1 = rec * cx * r1
    rs = rec * serv * r1
    e2 = rs * mc + estoque * est * carry * (1 + g) ** i * r1 + rec * pool * log * r1
    rc = rec * cross_pp / mc * r2
    e3 = rec * cross_pp * r2
    inc = e1 + e2 + e3
    lair0 = rec * m_base + rec * da + juros
    lair1 = lair0 + inc
    ni_sem.append(lair0 - max(lair0, 0) * t)
    ni_com.append(lair1 - max(lair1, 0) * t)
    lib = estoque * est * (lib_cum[i] - (lib_cum[i - 1] if i else 0.0))
    f = inc * (1 - t) + v(ws, f"{c}92") - ((rs + rc) - prev_rev) * giro + lib
    prev_rev = rs + rc
    fcff.append(f)
    for nome, a, b in (("receita com decisoes", rec + rs + rc, f"{c}81"), ("decisao 1", e1, f"{c}88"), ("decisao 2", e2, f"{c}89"),
                       ("decisao 3", e3, f"{c}90"), ("lucro sem", ni_sem[-1], f"{c}75"), ("lucro com", ni_com[-1], f"{c}99"), ("FCFF", f, f"{c}105")):
        confere(f"{nome} {b}", a, v(ws, b))
vpl = sum(x / (1 + wacc) ** (i + 1) for i, x in enumerate(fcff))
confere("VPL C137", vpl, v(ws, "C137"))
confere("VPL pacote K124", vpl, v(ws, "K124"))
confere("soma do ano cheio C132 = EBITDA incremental 2030", v(ws, "C132"), v(ws, "G91"))

# [2] CSVs.
proj = list(csv.DictReader(open(DADOS / "projecao_modelo_eua.csv", encoding="utf-8-sig")))
for i, r in enumerate(proj):
    confere(f"CSV lucro {r['year']}", float(r["recurring_net_income_usdm"]), ni_com[i])
    confere(f"CSV FCFF {r['year']}", float(r["incremental_fcff_usdm"]), fcff[i])
dec = list(csv.DictReader(open(DADOS / "retorno_decisoes_eua.csv", encoding="utf-8-sig")))
confere("CSV soma dos VPL por decisao", sum(float(d["npv_usdm"]) for d in dec), vpl)
for d, row in zip(dec, (129, 130, 131)):
    confere(f"VPL {d['decision']} G{row}", float(d["npv_usdm"]), v(ws, f"G{row}"))

# [3] E5_Deck e checagens.
for i, c in enumerate("BCDEFGHI"):
    confere(f"E5 lucro {c}608", v(e5, f"{c}608"), ni_com[i])
    confere(f"E5 FCFF {c}611", v(e5, f"{c}611"), fcff[i])
confere("E5 VPL B613", v(e5, "B613"), vpl)
confere("E5 cascata em R$ B598 = 0", v(e5, "B598"), 0.0)
confere("E5 indice Tigre 2022 = 100", v(e5, "B582"), 100.0)
for a in ("C190", "C191", "C192"):
    confere(f"checagem {a} = 0", v(ws, a), 0.0)
for a in ("C193", "C194", "C195", "C196", "C197", "C144"):
    if v(ws, a) == "CONFERE":
        ok += 1
    else:
        falhas.append(f"checagem {a} = {v(ws, a)}")

# [4] regra do autor.
be = next((i for i, x in enumerate(ni_com) if x > 0), None)
if be is None or not all(ni_com[i] > ni_com[i - 1] for i in range(1, len(ni_com))):
    falhas.append("lucro nao fica positivo ou nao cresce todo ano")
else:
    ok += 1
    print(f"Breakeven do lucro recorrente: {2026 + be}")
print(f"Lucro sem decisao: {[round(x, 2) for x in ni_sem]}")
print(f"Lucro com decisao: {[round(x, 2) for x in ni_com]}")
print(f"Proxy venda cruzada {proxy:.4%}; VPL US$ {vpl:.2f} mi; FCFF acumulado US$ {sum(fcff):.2f} mi")
print(f"RESULTADO: {ok} conferencias ok, {len(falhas)} falha(s)")
for f in falhas:
    print("  FALHA", f)
sys.exit(1 if falhas else 0)
