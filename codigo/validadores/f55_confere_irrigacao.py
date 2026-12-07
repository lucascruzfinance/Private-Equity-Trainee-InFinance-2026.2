# -*- coding: utf-8 -*-
"""F55 (21/10/2026) — confere a aba Tese_Irrigacao (avulso F55 e, se passado, o Excel do grupo) contra o modelo em Python.

Uso: python f55_confere_irrigacao.py [caminho do xlsx ...]   (padrão: teses_finais/Brasil/4_excel_avulsos/drivers/Irrigacao_Brasil_F55.xlsx)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
RES = json.loads((RAIZ / "teses_finais" / "Brasil" / "dados" / "irrigacao" / "f55_resultado.json").read_text(encoding="utf-8"))
arqs = [Path(a) for a in sys.argv[1:]] or [RAIZ / "teses_finais" / "Brasil" / "4_excel_avulsos" / "Irrigacao_Brasil_F55.xlsx"]
ok = falha = 0
TOT = "Total do Sudeste e do Nordeste"


def chk(nome, a, b, tol=0.05):
    global ok, falha
    try:
        bom = abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        bom = False
    ok += bom
    falha += not bom
    if not bom:
        print(f"FALHA {nome}: excel={a} python={b}")


for arq in arqs:
    ws = openpyxl.load_workbook(arq, read_only=True, data_only=True)["Tese_Irrigacao"]
    linhas, secao = {}, None
    for row in ws.iter_rows(min_col=2, max_col=11, values_only=True):
        rot = row[0]
        if rot in ("Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte", TOT):
            secao = rot
        if isinstance(rot, str):
            linhas[(secao, rot)] = row[1:]
            linhas.setdefault((None, rot), row[1:])
    a = RES["anual"]
    for rot, campo in [("Receita incremental", "inc"), ("EBITDA incremental", "ebitda"), ("Lucro incremental", "lucro"), ("Capital de giro", "giro"),
                       ("Prazo de safra", "prazo"), ("Caixa incremental", "caixa"), ("Caixa incremental acumulado", "acum"), ("Caixa a valor presente", "vp")]:
        vals = linhas[(TOT, rot)]
        for i in range(8):
            chk(f"{arq.name} {rot} {2026 + i}", vals[i], a[campo][i])
    for rot, campo in [("Receita de irrigação com a decisão", "rec_com"), ("Receita de irrigação sem a decisão", "rec_sem"),
                       ("Volume de irrigação com a decisão [kt]", "vol_com"), ("Volume de irrigação sem a decisão [kt]", "vol_sem")]:
        for i in range(8):
            chk(f"{arq.name} {rot} {2026 + i}", linhas[(None, rot)][i], a[campo][i])
    for k in ("Sudeste", "Nordeste"):
        chk(f"{arq.name} VPL {k}", linhas[(None, f"VPL {k}")][0], RES["vpl"][k])
    chk(f"{arq.name} VPL total", linhas[(None, "VPL do Sudeste e do Nordeste")][0], RES["vpl"]["total"])
    chk(f"{arq.name} checagem VPL", linhas[(None, "Checagem: VPL − Σ caixa a valor presente (deve ser 0)")][0], 0, 1e-6)
    chk(f"{arq.name} checagem ponte", linhas[(None, "Checagem: benefício − custo − prazo − VPL (deve ser 0)")][0], 0, 1e-6)
    chk(f"{arq.name} breakeven", linhas[(None, "Ganho de share que zera o VPL [pontos]")][0], RES["ganho_breakeven"], 1e-4)
    chk(f"{arq.name} TIR", linhas[(None, "TIR do caixa incremental")][0], RES["tir"], 1e-3)
    chk(f"{arq.name} payback", linhas[(None, "Ano em que o caixa acumulado fica positivo")][0], RES["payback"], 0)
    chk(f"{arq.name} trava", sum(linhas[(None, "Trava: crescimento entre −5% e +12% (1 = ok)")][:8]), 8, 0)
    rows = list(ws.iter_rows(min_col=2, max_col=7, values_only=True))
    for titulo, mat in [("Sensibilidade · VPL do SE e do NE: share-alvo", RES["sens_alvo_margem"]), ("Sensibilidade · VPL do SE e do NE: dias", RES["sens_dias_eleg"])]:
        i0 = next(i for i, r in enumerate(rows) if isinstance(r[0], str) and r[0].startswith(titulo))
        for j, linha in enumerate(mat):
            for k, v in enumerate(linha):
                chk(f"{arq.name} {titulo[-12:]} [{j},{k}]", rows[i0 + 2 + j][1 + k], v, 0.05)
print(f"confere={ok} falha={falha}")
sys.exit(1 if falha else 0)
