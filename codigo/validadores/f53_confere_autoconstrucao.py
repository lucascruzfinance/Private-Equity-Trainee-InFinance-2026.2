# -*- coding: utf-8 -*-
"""F53 (21/10/2026) — confere a aba Tese_Autoconstrucao (avulso F53 e, se passado, o Excel do grupo) contra o modelo em Python.

Uso: python f53_confere_autoconstrucao.py [caminho do xlsx ...]   (padrão: o avulso teses_finais/Brasil/4_excel_avulsos/drivers/Autoconstrucao_Brasil_F53.xlsx)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
RES = json.loads((RAIZ / "teses_finais" / "Brasil" / "dados" / "autoconstrucao" / "f53_resultado.json").read_text(encoding="utf-8"))
arqs = [Path(a) for a in sys.argv[1:]] or [RAIZ / "teses_finais" / "Brasil" / "4_excel_avulsos" / "Autoconstrucao_Brasil_F53.xlsx"]
ok = falha = 0


def chk(nome, a, b, tol=0.05):
    global ok, falha
    try:
        bom = abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        bom = False
    if bom:
        ok += 1
    else:
        falha += 1
        print(f"FALHA {nome}: excel={a} python={b}")


for arq in arqs:
    ws = openpyxl.load_workbook(arq, read_only=True, data_only=True)["Tese_Autoconstrucao"]
    linhas = {}
    secao = None
    for row in ws.iter_rows(min_col=2, max_col=11, values_only=True):
        rot = row[0]
        if rot in ("Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte", "Total das três regiões"):
            secao = rot
        if isinstance(rot, str):
            linhas[(secao, rot)] = row[1:]
            linhas.setdefault((None, rot), row[1:])
    a = RES["anual"]
    pares = [("Total das três regiões", "Receita incremental", "inc"), ("Total das três regiões", "EBITDA incremental", "ebitda"),
             ("Total das três regiões", "Lucro incremental", "lucro"), ("Total das três regiões", "Capital de giro", "giro"),
             ("Total das três regiões", "Prazo do Nordeste", "prazo"), ("Total das três regiões", "Caixa incremental", "caixa"),
             ("Total das três regiões", "Caixa incremental acumulado", "acum"), ("Total das três regiões", "Caixa a valor presente", "vp")]
    for sec, rot, campo in pares:
        vals = linhas[(sec, rot)]
        for i in range(8):
            chk(f"{arq.name} {rot} {2026 + i}", vals[i], a[campo][i])
    for rot, campo in [("Receita do balcão com a decisão", "rec_com"), ("Receita do balcão sem a decisão", "rec_sem"),
                       ("Volume do balcão com a decisão [kt]", "vol_com"), ("Volume do balcão sem a decisão [kt]", "vol_sem")]:
        vals = linhas[(None, rot)]
        for i in range(8):
            chk(f"{arq.name} {rot} {2026 + i}", vals[i], a[campo][i])
    for k in ("Sudeste", "Sul", "Nordeste"):
        chk(f"{arq.name} VPL {k}", linhas[(None, f"VPL {k}")][0], RES["vpl"][k])
    chk(f"{arq.name} VPL total", linhas[(None, "VPL das três regiões")][0], RES["vpl"]["total"])
    chk(f"{arq.name} checagem VPL", linhas[(None, "Checagem: VPL − Σ caixa a valor presente (deve ser 0)")][0], 0, 1e-6)
    chk(f"{arq.name} checagem ponte", linhas[(None, "Checagem: benefício − custo − prazo − VPL (deve ser 0)")][0], 0, 1e-6)
    chk(f"{arq.name} breakeven", linhas[(None, "Erosão evitada que zera o VPL")][0], RES["erosao_breakeven"], 1e-4)
    chk(f"{arq.name} TIR", linhas[(None, "TIR do caixa incremental")][0], RES["tir"], 1e-3)
    chk(f"{arq.name} payback", linhas[(None, "Ano em que o caixa acumulado fica positivo")][0], RES["payback"], 0)
    trava = linhas[(None, "Trava: crescimento entre −5% e +12% (1 = ok)")]
    chk(f"{arq.name} trava", sum(trava[:8]), 8, 0)
    # sensibilidades (tabelas de dados)
    rows = list(ws.iter_rows(min_col=2, max_col=7, values_only=True))
    for titulo, mat in [("Sensibilidade · VPL das três regiões", RES["sens_erosao_margem"]), ("Sensibilidade · VPL do Nordeste", RES["sens_ne_g_dias"])]:
        i0 = next(i for i, r in enumerate(rows) if isinstance(r[0], str) and r[0].startswith(titulo))
        for j, linha in enumerate(mat):
            for k, v in enumerate(linha):
                chk(f"{arq.name} {titulo[:30]} [{j},{k}]", rows[i0 + 2 + j][1 + k], v, 0.05)
print(f"confere={ok} falha={falha}")
sys.exit(1 if falha else 0)
