# -*- coding: utf-8 -*-
"""
P17 (05/10/2026) — auditoria das abas DRE, Balanço e Fluxo_caixa do Excel_Trainee_Tigre.xlsx contra os filings.

A. Fonte declarada (a que a planilha diz usar):
   - 2023, 2024, 2025: DFP 2025, formulário CVM (ENET), conta a conta, valor exato;
   - 6M25, 6M26 (DRE e DFC) e 30/06/26 (balanço): ITR 2T26 (ENET); 31/03/26: ITR 1T26 (ENET);
   - 2021 e 2022: DFP 2022 (livreto auditado) — o número tem de aparecer, com o sinal, na página da demonstração.
   Subtotal que é fórmula no Excel e não aparece no livreto (ex.: IR total, "outros ativos circulantes") fica isento.
B. Outras versões (informativo): o número de cada ano é procurado também no filing original e nos comparativos do ano
   seguinte. Ausência = reapresentação, reclassificação ou agregação — a explicação de cada caso está em
   01_entregas/entrega_3/guidance/notas/09_auditoria_demonstracoes.md.
Uso: python codigo/validadores/p17_audita_demonstracoes.py   (meta: seção A com 0 falha)
P17 (07/10): a DFC começa no lucro líquido (linhas 6–8 são fórmula); 2022 = DFP 2023 reapresentada; 2023 operacional = DFP 2024.
"""
import os
import re
import sys
import unicodedata

import openpyxl
from pypdf import PdfReader

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))  # raiz do repo (P2, 08/10/2026)
PDF = os.path.join(RAIZ, "02_tigre/filings", "itr_e_dfp")
XL = os.path.join(RAIZ, "Excel_Trainee_Tigre.xlsx")


def paginas(arq, nums):
    r = PdfReader(os.path.join(PDF, arq))
    return {n: (r.pages[n - 1].extract_text() or "") for n in nums}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- formulário CVM (ENET): código, descrição, valores
NUM = re.compile(r"^-?\d{1,3}(?:\.\d{3})*$")
COD = re.compile(r"^\d(?:\.\d{2})*$")


def eh_cod(ls, i):
    if not COD.match(ls[i]) or i + 1 >= len(ls):
        return False
    nx = ls[i + 1]
    return not NUM.match(nx) and not COD.match(nx) and not nx.startswith("PÁGINA")


def enet(arq, nums):
    ls = [l.strip() for t in paginas(arq, nums).values() for l in t.splitlines() if l.strip()]
    out, i = [], 0
    while i < len(ls):
        if eh_cod(ls, i):
            cod, j, desc, vals = ls[i], i + 1, [], []
            while j < len(ls) and not NUM.match(ls[j]) and not COD.match(ls[j]):
                desc.append(ls[j])
                j += 1
            while j < len(ls) and NUM.match(ls[j]) and not eh_cod(ls, j):
                vals.append(int(ls[j].replace(".", "")))
                j += 1
            out.append((cod, " ".join(desc), vals))
            i = j
        else:
            i += 1
    return out


# ---------------------------------------------------------------- livretos: números com sinal (parênteses = negativo)
TOK = re.compile(r"(\(\s*)?(?<![\d.,/])(\d{1,3}(?:\.\d{3})+|\d{1,3})(?![\d,/]|\.\d)(\s*\))?")


def tokens(arq, nums):
    s = set()
    for t in paginas(arq, nums).values():
        for m in TOK.finditer(t):
            v = int(m.group(2).replace(".", ""))
            s.add(-v if (m.group(1) and m.group(3)) else v)
    return s


LIV = {"DFP21": ("tigre_dfp_2021.pdf", [16], [17], [20]), "DFP22": ("tigre_dfp_2022.pdf", [15], [16], [19]),
       "DFP23": ("tigre_dfp_2023.pdf", [15], [16], [20]), "DFP24": ("tigre_dfp_2024.pdf", [23], [24], [28]),
       "DFi1T26": ("tigre_df_intermediarias_1t26.pdf", [18], [19], [22, 23]),
       "DFi2T26": ("tigre_df_intermediarias_2t26.pdf", [21], [22], [25, 26])}
TK = {k: {"BP": tokens(a, bp), "DRE": tokens(a, dre), "DFC": tokens(a, dfc)} for k, (a, bp, dre, dfc) in LIV.items()}
E = {"DFP25": enet("tigre_dfp_2025.pdf", range(15, 24)), "ITR1T26": enet("tigre_itr_1t26.pdf", [11, 12, 13, 15]),
     "ITR2T26": enet("tigre_itr_2t26.pdf", [12, 13, 14, 15, 17])}


def ev(fil, specs, idx):
    tot, achou, usadas = 0, False, []
    for pre, rx in specs:
        cands = [(c, d, v) for c, d, v in E[fil] if c.startswith(pre) and re.search(rx, norm(d))]
        if cands:
            c, d, v = max(cands, key=lambda x: len(x[0]))
            if idx < len(v):
                tot, achou = tot + v[idx], True
                usadas.append(c)
    return (tot if achou else None), usadas


MAP = {
    "DRE": {6: [("3.0", r"^receita de venda")], 7: [("3.0", r"^custo dos")], 8: [("3.0", r"^resultado bruto")],
            9: [("3.04", r"despesas com vendas")], 10: [("3.04", r"gerais e administrativas")],
            11: [("3.04", r"^outras receitas operacionais"), ("3.04", r"^outras despesas operacionais")],
            12: [("3.04", r"equivalencia")], 13: [("3.05", r"antes do resultado financeiro")],
            14: [("3.06.01", r"^outras receitas financeiras")], 15: [("3.06.02", r"^outras despesas financeiras")],
            16: [("3.06", r"variacoes cambiais")], 17: [("3.06", r"derivativos")], 18: [("3.06", r"^resultado financeiro")],
            19: [("3.07", r"antes dos tributos")], 20: [("3.08", r"^corrente")], 21: [("3.08", r"^diferido")],
            22: [("3.08", r"^imposto de renda")], 23: [("3.11", r"consolidado do periodo")],
            24: [("3.11", r"empresa controladora")], 25: [("3.11", r"nao controladores")]},
    "Balanço": {6: [("1.01", r"^caixa e equivalentes")], 7: [("1.01", r"^aplicacoes financeiras")], 8: [("1.01.03", r"^contas a receber")],
                9: [("1.01", r"^estoques")], 10: [("1.01.08", r"impostos a recuperar")], 11: [("1.01.08", r"adiantamento a fornecedores")],
                12: [("1.01.08", r"^derivativos")], 13: [("1.01.08", r"partes relacionadas")], 14: [("1.01.08", r"dividendos a receber")],
                15: [("1.01.08", r"a venda")], 16: [("1.01.08", r"outras contas a receber")], 17: [("1.01.08", r"^outros ativos circulantes")],
                18: [("1.01", r"^ativo circulante")], 19: [("1.02.01.04", r"^contas a receber")], 20: [("1.02.01.07", r"^tributos diferidos")],
                21: [("1.02.01.10", r"impostos a recuperar")], 22: [("1.02.01.10", r"depositos judiciais")],
                23: [("1.02.01.10", r"outras contas a receber")], 24: [("1.02.01.10", r"^outros ativos nao circulantes")],
                25: [("1.02.01", r"realizavel a longo prazo")], 26: [("1.02.02", r"participacoes societarias")],
                27: [("1.02.02", r"propriedades para investimento")], 28: [("1.02.03", r"imobilizado em operacao")],
                29: [("1.02.03", r"direito de uso")], 30: [("1.02.04", r"^intangivel")], 31: [("1.02", r"^ativo nao circulante")],
                32: [("1", r"^ativo total")], 36: [("2.01", r"^fornecedores")], 37: [("2.01.03", r"^obrigacoes fiscais$")],
                38: [("2.01.04", r"^emprestimos e financiamentos")], 39: [("2.01.05", r"risco sacado")], 40: [("2.01.05", r"arrendamento")],
                41: [("2.01.05", r"^derivativos")], 42: [("2.01.05", r"salarios")], 43: [("2.01.05", r"obrigacoes tributarias")],
                44: [("2.01.05", r"gratificacoes")], 45: [("2.01.05", r"dividendos")], 46: [("2.01.05", r"partes relacionadas")],
                47: [("2.01.05", r"parcelamento")], 48: [("2.01.05", r"outras contas a pagar")], 49: [("2.01.05", r"^outras obrigacoes")],
                50: [("2.01.06", r"^provisoes")], 51: [("2.01", r"^passivo circulante")], 52: [("2.02.01", r"^emprestimos e financiamentos")],
                53: [("2.02.02", r"arrendamento")], 54: [("2.02.02", r"gratificacoes")], 55: [("2.02.02", r"imposto de renda")],
                56: [("2.02.02", r"dividendos")], 57: [("2.02.02", r"outras contas a pagar")], 58: [("2.02.02", r"^outras obrigacoes")],
                59: [("2.02.03", r"^tributos diferidos")], 60: [("2.02.04", r"^provisoes")], 61: [("2.02", r"^passivo nao circulante")],
                62: [("2.03.01", r"capital social")], 63: [("2.03.02.0", r"^reservas de capital")], 64: [("2.03.02", r"opcoes outorgadas")],
                65: [("2.03.02", r"tesouraria")], 66: [("2.03.04", r"^reservas de lucros")], 67: [("2.03.06.01", r"ajustes de avaliacao")],
                68: [("2.03.06", r"custo atribuido")], 70: [("2.03.09", r"nao controladores")],
                71: [("2.03", r"^patrimonio liquido consolidado")], 72: [("2", r"^passivo total")]},
    "Fluxo_caixa": {8: [("6.01.01", r"^lucro antes")], 9: [("6.01.01", r"depreciacao")], 10: [("6.01.01", r"devedores duvidosos")],
                    11: [("6.01.01", r"estoque$|estoques$")], 12: [("6.01.01", r"contingencias")], 13: [("6.01.01", r"resultado na venda")],
                    14: [("6.01.01", r"juros, encargos")], 15: [("6.01.01", r"credito tributario|despesas fiscais")],
                    16: [("6.01.01", r"equivalencia")], 17: [("6.01.01", r"gratificacoes")], 18: [("6.01.01", r"valor recuperavel")],
                    19: [("6.01.01", r"outorga")], 20: [("6.01.01", r"sinistro")], 21: [("6.01.01", r"^caixa gerado")],
                    22: [("6.01.02", r"contas a receber")], 23: [("6.01.02", r"partes relacionadas ativo")], 24: [("6.01.02", r"estoques")],
                    25: [("6.01.02", r"impostos")], 26: [("6.01.02", r"outras contas a receber")], 27: [("6.01.02", r"fornecedores")],
                    28: [("6.01.02", r"partes relacionadas passivo")], 29: [("6.01.02", r"obrigacoes sociais")],
                    30: [("6.01.02", r"outros passivos")], 31: [("6.01.02", r"risco sacado")], 32: [("6.01.02", r"^variacoes nos ativos")],
                    33: [("6.01.03", r"imposto de renda")], 34: [("6.01.03", r"juros")], 35: [("6.01", r"^caixa liquido atividades operacionais")],
                    39: [("6.02", r"aquisicao de participacao")], 40: [("6.02", r"aumento de capital")],
                    41: [("6.02", r"imobilizado$|imobilizados$")],
                    42: [("6.02", r"^aquisicao de ativos intangiveis|^aquisicao de intangive|^adicao de intangive")],
                    43: [("6.02", r"^baixas|^alienacao")], 44: [("6.02", r"aplicac")], 45: [("6.02", r"coligadas")],
                    46: [("6.02", r"^caixa liquido")], 50: [("6.03", r"aumento de capital")], 51: [("6.03", r"recompra|tesouraria")],
                    52: [("6.03", r"dividendos")], 53: [("6.03", r"emprestimos tomados")], 54: [("6.03", r"pagamentos de emprestimos")],
                    55: [("6.03", r"arrendament")], 56: [("6.03", r"derivativos")], 57: [("6.03", r"indenizac")],
                    58: [("6.03", r"aquisicao de participacao")], 59: [("6.03", r"^caixa liquido")], 63: [("6.04", r"variacao cambial")],
                    64: [("6.05", r"^aumento")], 65: [("6.05", r"saldo inicial")], 66: [("6.05", r"saldo final")]},
}
EST = {"DRE": "DRE", "Balanço": "BP", "Fluxo_caixa": "DFC"}
# coluna -> (período, fonte declarada, outras versões)
COLS = {
    "DRE": {2: ("2021", "DFP22", ["DFP21"]), 3: ("2022", "DFP22", ["DFP23"]), 4: ("2023", ("DFP25", 2), ["DFP23", "DFP24"]),
            5: ("2024", ("DFP25", 1), ["DFP24"]), 6: ("2025", ("DFP25", 0), []), 8: ("6M25", ("ITR2T26", 3), ["DFi2T26"]),
            9: ("6M26", ("ITR2T26", 1), ["DFi2T26"])},
    "Fluxo_caixa": {2: ("2021", "DFP22", ["DFP21"]), 3: ("2022", "DFP23", ["DFP22"]), 4: ("2023", ("DFP25", 2), ["DFP23", "DFP24"]),
                    5: ("2024", ("DFP25", 1), ["DFP24"]), 6: ("2025", ("DFP25", 0), []), 8: ("6M25", ("ITR2T26", 1), ["DFi2T26"]),
                    9: ("6M26", ("ITR2T26", 0), ["DFi2T26"])},
    "Balanço": {2: ("2021", "DFP22", ["DFP21"]), 3: ("2022", "DFP22", ["DFP23"]), 4: ("2023", ("DFP25", 2), ["DFP23", "DFP24"]),
                5: ("2024", ("DFP25", 1), ["DFP24"]), 6: ("2025", ("DFP25", 0), ["ITR1T26"]), 8: ("31/03/26", ("ITR1T26", 0), ["DFi1T26"]),
                9: ("30/06/26", ("ITR2T26", 0), ["DFi2T26"])},
}

# 2023 operacional da DFC na versão da DFP 2024 (impairment de 40.197 como ajuste sem caixa; P17, 07/10/2026):
# essas células são conferidas contra o livreto da DFP 2024, não contra o formulário da DFP 2025
OVERRIDE = {("Fluxo_caixa", 18, "2023"): "DFP24", ("Fluxo_caixa", 26, "2023"): "DFP24",
            ("Fluxo_caixa", 21, "2023"): "DFP24", ("Fluxo_caixa", 32, "2023"): "DFP24"}

# agregações documentadas na própria planilha: a célula é a soma de linhas do filing (cada parcela tem de aparecer)
AGREGA = {("Balanço", 23, "2021"): (23281, 12)}   # outras contas a receber LP + partes relacionadas LP (nota B81)

wv = openpyxl.load_workbook(XL, data_only=True)
wf = openpyxl.load_workbook(XL, data_only=False)
falhas, outras, n = [], [], 0
for aba, mp in MAP.items():
    ws, wsf, est = wv[aba], wf[aba], EST[aba]
    for r in sorted(mp):
        rot = str(ws.cell(r, 1).value).strip()
        for c, (per, fonte, versoes) in COLS[aba].items():
            x = ws.cell(r, c).value
            if x is None:
                continue
            x, n = round(x), n + 1
            formula = isinstance(wsf.cell(r, c).value, str) and wsf.cell(r, c).value.startswith("=")
            if (aba, r, per) in OVERRIDE:
                lv = OVERRIDE[(aba, r, per)]
                if x != 0 and x not in TK[lv][est] and not formula:
                    falhas.append(f"{aba} L{r} {rot} {per}: Excel {x:,} não aparece na {lv}")
                fonte = None
            if fonte is None:
                pass
            elif isinstance(fonte, tuple):                       # ENET: valor exato
                v, us = ev(fonte[0], mp[r], fonte[1])
                if (v is None and x != 0) or (v is not None and v != x):
                    falhas.append(f"{aba} L{r} {rot} {per}: Excel {x:,} × {fonte[0]} {v if v is None else f'{v:,}'} ({','.join(us)})")
            elif (aba, r, per) in AGREGA:
                partes = AGREGA[(aba, r, per)]
                if sum(partes) != x or any(p not in TK[fonte][est] for p in partes):
                    falhas.append(f"{aba} L{r} {rot} {per}: Excel {x:,} ≠ soma documentada {partes} na {fonte}")
            elif x != 0 and x not in TK[fonte][est] and not formula:   # livreto: presença com sinal
                falhas.append(f"{aba} L{r} {rot} {per}: Excel {x:,} não aparece na {fonte}")
            for vs in versoes:                                 # informativo
                if vs.startswith("ITR"):
                    v2, _ = ev(vs, mp[r], 1)
                    ok = (v2 == x) if v2 is not None else (x == 0)
                else:
                    ok = x == 0 or x in TK[vs][est]
                if not ok:
                    outras.append(f"{aba[:5]:5s} L{r:<3d} {rot[:50]:50s} {per:8s} {x:>12,}  ausente na {vs}{' (subtotal do Excel)' if formula else ''}")

print(f"A. Fonte declarada: {n} células · {len(falhas)} falha(s)")
for f in falhas:
    print("  FALHA", f)
print(f"\nB. Outras versões (original / comparativo do ano seguinte): {len(outras)} célula(s) — explicadas em "
      "01_entregas/entrega_3/guidance/notas/09_auditoria_demonstracoes.md")
for o in outras:
    print("  ", o)
print(f"\nRESULTADO: {len(falhas)} falha(s) contra a fonte declarada")
