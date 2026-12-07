# -*- coding: utf-8 -*-
"""F59 (22/10/2026) — confere a aba Build_Up_UF do Excel do grupo contra o cálculo em Python (f59_resultado.json) e faz a regressão:
nenhuma célula das outras abas mudou contra o backup de antes da F59."""
import json
import sys
from pathlib import Path

import openpyxl

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
GRUPO = Path("modelo_do_grupo_versao_de_trabalho.xlsx")  # versão de trabalho do modelo (não publicada)
BACKUP = RAIZ / "_arquivo/backups_excel/2026-10-22_f59/Tigre_Trainee_Private Equity_2026.2_antes_F59.xlsx"
RES = json.loads((RAIZ / "teses_finais/Brasil/dados/build_up/f59/f59_resultado.json").read_text(encoding="utf-8"))
NOM = json.loads((RAIZ / "codigo/analises_brasil/f59_ops/build_up_uf_grupo.json").read_text(encoding="utf-8"))["nomes"]
YC = list("CDEFGHIJK")
REG = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]
CUR = {"Autoconstrução": "au", "Incorporadoras": "in", "Saneamento": "sa", "Irrigação": "ir"}

wb = openpyxl.load_workbook(GRUPO, data_only=True)
ws = wb["Build_Up_UF"]
ok = falha = 0


def cmp(rot, xl, py, tol=1e-6):
    global ok, falha
    if xl is None or py is None or abs(float(xl) - float(py)) > tol * max(1.0, abs(float(py))):
        falha += 1
        print("FALHA", rot, xl, py)
    else:
        ok += 1


cel = lambda nome: ws[NOM[nome].replace("$", "")].value
sh = RES["share"]
for xl, py in [("A3", "A3"), ("I2", "I2"), ("I2_25", "I2_25"), ("I3", "I3"), ("k_au", "k_au"), ("k_ir", "k_ir"),
               ("tval", "tot_val"), ("tvol", "tot_vol"), ("T25", "T25"), ("T25a", "T25_alt"), ("mi", "m_inc25"), ("ms", "m_san25"), ("mr", "m_irr25"),
               ("mrv", "m_irr25_vol"), ("ma", "m_au25"), ("au25", "au25"), ("au25a", "au25_alt"), ("au_lo", "au_lo"), ("au_hi", "au_hi"),
               ("tot25", "tot25"), ("prem_au", "prem_impl_au")]:
    cmp(f"share {xl}", cel(xl), sh[py])
cmp("fechamento: média ponderada dos quatro shares − share total", cel("chk_f"), 0.0)
cmp("balcão acima do share total", 1.0 if cel("au25") > cel("tot25") else 0.0, 1.0)
for d, c3 in CUR.items():
    for k in REG:
        r = RES["reg"][f"{d}|{k}"]
        for j, c in enumerate(YC):
            cmp(f"{d} {k} mercado {c}", ws[f"{c}{NOM[f'm_{c3}_{k}']}"].value, r["mercado"][j])
            cmp(f"{d} {k} share com {c}", ws[f"{c}{NOM[f'sc_{c3}_{k}']}"].value, r["share_com"][j])
    for key, x in RES["uf"].items():
        dd, uf = key.split("|")
        if dd != d:
            continue
        for j, c in enumerate(YC):
            cmp(f"{d} {uf} receita com {c}", ws[f"{c}{NOM[f'rc_{c3}_{uf}']}"].value, x["com"][j])
            cmp(f"{d} {uf} mercado {c}", ws[f"{c}{NOM[f'm_{c3}_{uf}']}"].value, x["mercado"][j])
    for c in YC:
        cmp(f"{d} checagem Σ UF {c}", ws[f"{c}{NOM[f'chk_{c3}']}"].value, 0.0)
for c in YC:
    cmp(f"checagem Brasil {c}", ws[f"{c}{NOM['chk_br']}"].value, 0.0)
# regressão: as outras abas não mudaram
def norm(v):
    if v is None or isinstance(v, (str, int, float, bool)) or hasattr(v, "year"):
        return v
    return (type(v).__name__, sorted((k, str(x)) for k, x in vars(v).items()))


mud = 0
for modo in (False, True):          # fórmulas e valores calculados
    bk = openpyxl.load_workbook(BACKUP, data_only=modo)
    wf = openpyxl.load_workbook(GRUPO, data_only=modo)
    for nome in bk.sheetnames:
        a, b = bk[nome], wf[nome]
        for row in a.iter_rows():
            for x in row:
                va, vb = norm(x.value), norm(b[x.coordinate].value)
                if isinstance(va, float) and isinstance(vb, float) and abs(va - vb) <= 1e-9 * max(1, abs(va)):
                    continue
                if va == vb:
                    continue
                if nome == "Modelo" and x.row in (8, 18) and x.column >= 8:      # F60: receita BR religada na Tese_Brasil_Final
                    continue
                mud += 1
                if mud <= 10:
                    print("MUDOU", "valor" if modo else "fórmula", nome, x.coordinate, va, vb)
cmp("regressão: células mudadas fora da Build_Up_UF", mud, 0)
novas = [n for n in wf.sheetnames if n not in bk.sheetnames]
print("abas novas:", novas, "| ordem:", " | ".join(wf.sheetnames))
print(f"RESULTADO: {ok} ok, {falha} falha")
sys.exit(1 if falha else 0)
