# -*- coding: utf-8 -*-
"""F57 (21/10/2026) — confere a Teses_Brasil v2 (Excel do grupo) contra o modelo em Python (f57_resultado.json), as abas das teses e o Modelo."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
R = json.loads((RAIZ / "teses_finais/Brasil/dados/build_up/f57_resultado.json").read_text(encoding="utf-8"))
N = json.loads((RAIZ / "codigo/analises_brasil/f57_ops/teses_brasil_v2.json").read_text(encoding="utf-8"))["nomes"]
arq = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("modelo_do_grupo_versao_de_trabalho.xlsx")  # versão de trabalho do modelo (não publicada)
wb = openpyxl.load_workbook(arq, read_only=True, data_only=True)
rows = {i: r for i, r in enumerate(wb["Teses_Brasil"].iter_rows(min_col=1, max_col=12, values_only=True), 1)}
ok = falha = 0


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


serie = lambda n: rows[int(N[n])][3:11]
cel = lambda n: rows[int(N[n].replace("$C$", ""))][2]
for n, arr, tol in [("tc", R["tot"]["com"], 0.05), ("ts", R["tot"]["sem"], 0.05), ("x_eb_com", R["ebx"]["com"]["ebitda"], 0.05),
                    ("x_eb_sem", R["ebx"]["sem"]["ebitda"], 0.05), ("x_mg_com", R["ebx"]["com"]["mg"], 1e-4), ("pl_deb", R["preco"]["longo prazo"]["d_eb"], 0.05),
                    ("dg_Brasil", R["dec"]["Brasil"]["g_com"], 1e-4), ("dr_Brasil", R["dec"]["Brasil"]["real"], 1e-4), ("ds_Brasil", R["dec"]["Brasil"]["share"], 1e-4)]:
    for i, (a, b) in enumerate(zip(serie(n), arr)):
        chk(f"{n} {2026 + i}", a, b, tol)
for d in ["Autoconstrução", "Incorporadoras", "Saneamento", "Irrigação"]:
    for i, (a, b) in enumerate(zip(serie(f"ds_{d}"), R["dec"][d]["share"])):
        chk(f"share {d} {2026 + i}", a, b, 1e-4)
    for i, v in enumerate(serie(f"dx_{d}")):
        chk(f"checagem decomposição {d} {2026 + i}", v, 0, 1e-9)
chk("contribuição saneamento", cel("ctb"), R["cadeias"]["contrib_san"], 1e-6)
chk("elasticidade longo prazo", cel("elp"), R["cadeias"]["elast_lp"], 1e-6)
chk("capex", cel("cx_val"), R["capex"], 0.01)
chk("VPL teses", cel("v_teses"), R["vpl_teses"], 0.05)
chk("VPL preço", cel("v_preco"), R["vpl_preco"], 0.05)
chk("VPL capex", cel("v_capex"), R["vpl_capex"], 0.05)
chk("VPL total", cel("v_total"), R["vpl_total"], 0.05)
chk("VPL teses = réplica Python", R["vpl_teses"], R["vpl_replica"], 0.01)
chk("checagem 2025 margem", rows[int(N["x_chk25"])][2], 0, 1e-9)
for k in ("bear", "base", "bull"):
    chk(f"cenário {k}", cel(f"c_{k}"), R["cenarios"][k], 0.01)
chk("breakeven", cel("be"), R["breakeven_k"], 1e-6)
chk("valor criado 2030", cel("v_cria"), R["ponte"]["valor"], 0.05)
chk("múltiplo usado", cel("m_use"), R["ponte"]["mult"], 1e-6)
bu = wb["Build_Up_Receita"]
chk("VPL saneamento (aba) = réplica", bu["C61"].value, R["partes"]["san"], 0.01)
chk("VPL incorporadoras (aba) = réplica", bu["D61"].value, R["partes"]["inc"], 0.01)
mod = wb["Modelo"]
# desde a F60 (22/10/2026) o Modelo puxa a receita final (Tese_Brasil_Final, 1S26 realizado e decisões a partir de 1/7/2026)
R60 = json.loads((RAIZ / "teses_finais/Brasil/dados/build_up/f60_resultado.json").read_text(encoding="utf-8"))
for i, c in enumerate("HIJKLMNO"):
    chk(f"Modelo!{c}18 (receita final da F60)", mod[f"{c}18"].value / 1000, R60["rec"][i + 1], 1e-6)
print(f"confere={ok} falha={falha}")
sys.exit(1 if falha else 0)
