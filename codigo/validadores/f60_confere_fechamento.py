# -*- coding: utf-8 -*-
"""F60 (22/10/2026) — confere a aba Tese_Brasil_Final do Excel do grupo contra o Python (f60_resultado.json), as regras do fechamento
(crescimento e margem bruta dentro da faixa, a margem sobe e desce) e a regressão: só a aba nova e Modelo!H8:O8 e H18:O18 mudaram."""
import json
import sys
from pathlib import Path

import openpyxl

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
GRUPO = Path("modelo_do_grupo_versao_de_trabalho.xlsx")  # versão de trabalho do modelo (não publicada)
BACKUP = RAIZ / "_arquivo/backups_excel/2026-10-22_f60/Tigre_Trainee_Private Equity_2026.2_antes_F60.xlsx"
R = json.loads((RAIZ / "teses_finais/Brasil/dados/build_up/f60_resultado.json").read_text(encoding="utf-8"))
N = json.loads((RAIZ / "codigo/analises_brasil/f60_ops/tese_brasil_final_grupo.json").read_text(encoding="utf-8"))["nomes"]
YC = list("CDEFGHIJK")
ok = falha = 0


def cmp(rot, xl, py, tol=1e-6):
    global ok, falha
    if xl is None or py is None or abs(float(xl) - float(py)) > tol * max(1.0, abs(float(py))):
        falha += 1
        print("FALHA", rot, xl, py)
    else:
        ok += 1


wb = openpyxl.load_workbook(GRUPO, data_only=True)
ws = wb["Tese_Brasil_Final"]
lin = lambda k, c: ws[f"{c}{N[k]}"].value
cel = lambda k: ws[N[k].replace("$", "")].value
for k, py in [("theta", R["theta"]), ("anc", R["anc"]), ("mpr_ref", R["mpr_ref"]), ("custo_1s", R["custo_1s"]),
              ("mpr_2s", R["mpr_2s"]), ("h2_26", R["h2_26"]), ("v_teses", R["vpl_teses"]), ("v_total", R["vpl_total"]), ("be", R["breakeven_k"]),
              ("juros", R["juros"]), ("d_eb30", R["ponte"]["d_ebitda_2030"]), ("valor", R["ponte"]["valor"]), ("capital", R["ponte"]["capital"])]:
    cmp(k, cel(k), py)
for j, c in enumerate(YC):
    cmp(f"receita {c}", lin("com", c), R["rec"][j])
    cmp(f"COGS {c}", lin("cogs", c), R["cogs_all"][j])
    if j:
        cmp(f"crescimento {c}", lin("cres", c), R["cres"][j - 1])
        cmp(f"crescimento do COGS {c}", lin("cres_cogs", c), R["cres_cogs"][j - 1])
        cmp(f"margem bruta {c}", lin("gm", c), R["gm"][j - 1])
        cmp(f"EBITDA {c}", lin("ebitda", c), R["ebitda"][j - 1])
        cmp(f"EBITDA sem {c}", lin("eb_sem", c), R["eb_sem"][j - 1])
        cmp(f"caixa acumulado {c}", lin("acum", c), R["acum"][j - 1])
        for k in ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]:
            cmp(f"margem bruta {k} {c}", lin(f"gm_{k}", c), R["reg"][k]["mb"][j - 1])
# COGS por mercado e por região
for d, x in R["drv"].items():
    for j, c in enumerate(YC[1:]):
        cmp(f"COGS {d} {c}", lin(f"d_cogs_{d}", c), x["cogs"][j])
        cmp(f"margem bruta {d} {c}", lin(f"d_mb_{d}", c), x["mb"][j])
for c in YC[1:]:
    cmp(f"Σ COGS dos mercados − Brasil {c}", lin("chk_drv", c), 0.0)
    cmp(f"Σ COGS das regiões − Brasil {c}", lin("chk_reg", c), 0.0)
# a linha do PVC é premissa editável (valor, não fórmula)
wf_f = openpyxl.load_workbook(GRUPO, data_only=False)["Tese_Brasil_Final"]
cmp("PVC 2026-2033 são valores editáveis", 1.0 if all(not str(wf_f[f"{c}{N['pvc']}"].value).startswith("=") for c in YC[1:]) else 0.0, 1.0)
cmp("receita 2027 depende do PVC (fórmula com a linha do PVC)", 1.0 if f"E{N['pf']}" in str(wf_f[f"E{N['com']}"].value) or str(wf_f[f"E{N['pf']}"].value).find(f"E{N['pvc']}") >= 0 else 0.0, 1.0)
# Modelo ligado na receita final
mo = wb["Modelo"]
for j, c in enumerate("HIJKLMNO"):
    cmp(f"Modelo {c}18", mo[f"{c}18"].value / 1000, R["rec"][j + 1])
# regras do fechamento
cres = R["cres"]
gm = R["gm"]
cmp("crescimento entre 4% e 14% em todos os anos", 1.0 if all(0.04 <= x <= 0.14 for x in cres) else 0.0, 1.0)
cmp("margem bruta do Brasil entre 32,5% e 42% em todos os anos (autor, 22/10)", 1.0 if all(0.325 <= x < 0.42 for x in gm) else 0.0, 1.0)
dif = [b - a for a, b in zip([R["gm25"]] + gm[:-1], gm)]
cmp("a margem bruta sobe e desce", 1.0 if any(d > 0 for d in dif) and any(d < 0 for d in dif) else 0.0, 1.0)
cmp("a variação anual da margem não é constante", 1.0 if len({round(d, 3) for d in dif}) > 3 else 0.0, 1.0)
# regressão
def norm(v):
    if v is None or isinstance(v, (str, int, float, bool)) or hasattr(v, "year"):
        return v
    return (type(v).__name__, sorted((k, str(x)) for k, x in vars(v).items()))


esperado = {f"{c}{r}" for c in "HIJKLMNO" for r in (8, 18)}
mud = 0
bk = openpyxl.load_workbook(BACKUP, data_only=False)
wf = openpyxl.load_workbook(GRUPO, data_only=False)
for nome in bk.sheetnames:
    if nome == "Build_Up_UF":      # F60c (22/10/2026): reescalada para a receita final, conferida em f59_confere_build_up_uf.py
        continue
    for row in bk[nome].iter_rows():
        for x in row:
            if nome == "Modelo" and x.coordinate in esperado:
                continue
            if norm(x.value) != norm(wf[nome][x.coordinate].value):
                mud += 1
                if mud <= 10:
                    print("MUDOU", nome, x.coordinate, x.value, wf[nome][x.coordinate].value)
cmp("regressão: fórmulas fora da aba nova e de Modelo!H8:O8 e H18:O18", mud, 0)
print("abas:", " | ".join(wf.sheetnames))
print(f"RESULTADO: {ok} ok, {falha} falha")
sys.exit(1 if falha else 0)
