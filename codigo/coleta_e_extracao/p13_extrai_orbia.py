# -*- coding: utf-8 -*-
"""
P13 · P1 (04/10/2026) — Orbia Advance Corporation (BMV: ORBIA): consolidado e segmento Building & Infrastructure
(Wavin, que inclui a Amanco), 2020–2025 + 1S25/1S26 e balanços de mar/jun 2026.

Fontes (pasta "04_concorrentes/orbia_amanco/", só leitura):
  - Orbia 2021.pdf / 2022.pdf / 2023.pdf — releases do 4T e do ano (US$ mm inteiros, arredondados);
  - Orbia 2024.xlsx / 2025.xlsx / 1q26.xlsx / 2q26.xlsx — planilhas de resultados (US$ em unidades → ÷ 10⁶);
  - conferência cruzada: 04_concorrentes/orbia_amanco/Orbia.xls (Euroland, fonte secundária), lido por leitor BIFF próprio.
Regra: vale a apresentação mais recente (o comparativo do ano seguinte); o release só entra onde não há planilha.
Cada número de PDF é procurado no texto da página citada; cada número de planilha é lido pela célula (endereço gravado)
e o cabeçalho da coluna é conferido (ano/período). Identidades: BP, DFC (EBITDA → OCF → FCF → Δcaixa → caixa do BP).
Saída: 01_entregas/entrega_3/guidance/dados/p13_orbia.json (insumo do _patch_p13b_orbia.py).
"""
import json
import os
import re
import struct
import sys

import openpyxl
import pymupdf

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))  # raiz do repo (P2, 08/10/2026)
P = os.path.join(RAIZ, "04_concorrentes", "orbia_amanco")
SAIDA = os.path.join(RAIZ, "01_entregas/entrega_3/guidance", "dados", "p13_orbia.json")
falhas = []

IS = ["ns", "cogs", "gp", "sga", "oi", "fin", "eq", "imp", "loss", "ebt", "tax", "ni", "min", "maj", "ebitda", "adj"]
BS = ["at", "ac", "cash", "rec", "inv", "oca", "anc", "ppe", "rou", "intg", "lta", "tl", "pc", "cpltd", "sup", "lc",
      "stl", "ocl", "pnc", "ltd", "emp", "dtl", "ltl", "oltl", "eqt", "eqm", "eqj", "tle"]
CF = ["ebitda", "taxp", "intp", "twc", "oth", "fx", "ocf", "capex", "lease", "fcf", "div", "bb", "debt", "minp", "ma",
      "fio", "dcash", "ini", "fim"]
BI = ["s", "oi", "e", "adj"]
ROT = {
    "ns": "Net sales", "cogs": "Cost of sales", "gp": "Gross profit", "sga": "Selling, general and administrative expenses",
    "oi": "Operating income", "fin": "Financial cost (income)", "eq": "Equity in income of associated entity",
    "imp": "Impairment expense", "loss": "Loss on sale of a business", "ebt": "Income from continuing operations before income tax",
    "tax": "Income tax", "ni": "Consolidated net (loss) income", "min": "Minority stockholders",
    "maj": "Majority net (loss) income", "ebitda": "EBITDA", "adj": "Adjusted EBITDA",
    "at": "Total assets", "ac": "Current assets", "cash": "Cash and temporary investments", "rec": "Receivables",
    "inv": "Inventories", "oca": "Others current assets", "anc": "Non current assets",
    "ppe": "Property, plant and equipment, net", "rou": "Right of use fixed assets, net",
    "intg": "Intangible assets and goodwill", "lta": "Long-term assets", "tl": "Total liabilities",
    "pc": "Current liabilities", "cpltd": "Current portion of long-term debt", "sup": "Suppliers",
    "lc": "Letters of credit", "stl": "Short-term leasings", "ocl": "Other current liabilities",
    "pnc": "Non current liabilities", "ltd": "Long-term debt", "emp": "Long-term employee benefits",
    "dtl": "Long-term deferred tax liabilities", "ltl": "Long-term leasings", "oltl": "Other long-term liabilities",
    "eqt": "Consolidated shareholders' equity", "eqm": "Minority shareholders' equity",
    "eqj": "Majority shareholders' equity", "tle": "Total liabilities & shareholders' equity",
    "taxp": "Taxes paid, net", "intp": "Net interest / bank commissions", "twc": "Change in trade working capital",
    "oth": "Others (other assets - provisions, net)", "fx": "CTA and FX", "ocf": "Operating cash flow",
    "capex": "Capital expenditures", "lease": "Leasing payments", "fcf": "Free cash flow",
    "div": "Dividends to shareholders", "bb": "Share buyback program", "debt": "Debt (new, paid)",
    "minp": "Minority interest payments", "ma": "Mergers, acquisitions & divestitures",
    "fio": "Financial instruments and others", "dcash": "Net change in cash", "ini": "Initial cash balance",
    "fim": "Cash balance",
    "s": "B&I — Total sales", "e": "B&I — EBITDA",
}

# ------------------------------------------------------------------ releases em PDF (US$ mm inteiros)
PDF = {}  # (período, quadro, chave) → (valor, arquivo, página)


def pdf_bloco(periodo, quadro, arq, pag, chaves, vals):
    assert len(chaves) == len(vals), (periodo, quadro)
    for k, v in zip(chaves, vals):
        if v is not None:
            PDF[(periodo, quadro, k)] = (float(v), arq, pag)


IS_PDF = ["ns", "cogs", "gp", "sga", "oi", "fin", "eq", "imp", "ebt", "tax", "ni", "min", "maj", "ebitda"]
BS_PDF = ["at", "ac", "cash", "rec", "inv", "oca", "anc", "ppe", "rou", "intg", "lta", "tl", "pc", "cpltd", "sup",
          "stl", "ocl", "pnc", "ltd", "emp", "dtl", "ltl", "oltl", "eqt", "eqm", "eqj", "tle"]
CF_PDF = CF
# 2020 — comparativo do release de 2021 (p.9 DRE, p.10 BP, p.11 DFC)
pdf_bloco("2020", "IS", "Orbia 2021.pdf", 9, IS_PDF, [6420, 4651, 1769, 1048, 720, 242, -1, 0, 479, 151, 319, 124, 195, 1318])
pdf_bloco("2020", "BS", "Orbia 2021.pdf", 10, BS_PDF, [10211, 3156, 875, 1093, 861, 326, 7055, 3186, 323, 3225, 320, 7032, 2588,
                                                     495, 1326, 82, 684, 4444, 3131, 274, 314, 263, 463, 3180, 687, 2493, 10211])
pdf_bloco("2020", "CF", "Orbia 2021.pdf", 11, CF_PDF, [1318, -264, -196, 32, 4, -24, 871, -228, -90, 552, -230, -42, 178, -141, 0, -27, 289, 586, 875])
# 2021 — comparativo do release de 2022 (p.10, p.11, p.12)
pdf_bloco("2021", "IS", "Orbia 2022.pdf", 10, IS_PDF, [8783, 6156, 2627, 1178, 1449, 297, 1, 0, 1154, 381, 772, 115, 657, 2047])
pdf_bloco("2021", "BS", "Orbia 2022.pdf", 11, BS_PDF, [10587, 3724, 782, 1370, 1292, 282, 6862, 3051, 346, 3130, 335, 7182, 2643,
                                                     240, 1505, 86, 812, 4539, 3280, 221, 318, 281, 440, 3404, 668, 2737, 10587])
pdf_bloco("2021", "CF", "Orbia 2022.pdf", 12, CF_PDF, [2047, -278, -252, -479, 10, -67, 982, -311, -98, 572, -199, -166, -122, -138, -48, 8, -94, 875, 782])
# 2022 — comparativo do release de 2023 (p.11, p.12, p.13)
pdf_bloco("2022", "IS", "Orbia 2023.pdf", 11, IS_PDF, [9648, 7079, 2569, 1241, 1328, 160, 3, 136, 1034, 369, 665, 99, 567, 1909])
pdf_bloco("2022", "BS", "Orbia 2023.pdf", 12, BS_PDF, [11624, 4584, 1546, 1229, 1320, 489, 7040, 3170, 358, 3105, 408, 8301, 3045,
                                                     760, 1279, 84, 923, 5256, 3936, 137, 373, 285, 525, 3324, 655, 2668, 11624])
pdf_bloco("2022", "CF", "Orbia 2023.pdf", 13, CF_PDF, [1909, -504, -205, -33, -38, -21, 1107, -549, -92, 466, -299, -142, 1135, -141, -225, -28, 765, 782, 1546])
# B&I — 2020 (release 2021, p.5), 2021 (release 2022, p.5), 2022 (release 2023, p.5); EBITDA ajustado 2022 no texto (p.6)
pdf_bloco("2020", "BI", "Orbia 2021.pdf", 5, ["s", "oi", "e"], [2071, 127, 261])
pdf_bloco("2021", "BI", "Orbia 2022.pdf", 5, ["s", "oi", "e"], [2922, 283, 424])
pdf_bloco("2022", "BI", "Orbia 2023.pdf", 5, ["s", "oi", "e"], [2926, 193, 321])
pdf_bloco("2022", "BI", "Orbia 2022.pdf", 6, ["adj"], [330])
# Receita por região (ano) — 2020 e 2021 do release de 2021 (p.4); 2022 do release de 2023 (p.4)
REG = ["na", "eu", "sa", "as", "af", "tot"]
pdf_bloco("2020", "RG", "Orbia 2021.pdf", 4, REG, [2081, 2169, 1254, 707, 208, 6420])
pdf_bloco("2021", "RG", "Orbia 2021.pdf", 4, REG, [2905, 3036, 1942, 651, 250, 8783])
pdf_bloco("2022", "RG", "Orbia 2023.pdf", 4, REG, [3606, 3050, 1922, 812, 258, 9648])
# Originais (para o registro de reapresentações): o que o próprio ano publicou
ORIG = {("2021", "IS", "eq"): (-1, "Orbia 2021.pdf", 9)}  # release 2021: "(1)"; release 2022 (comparativo): "1"

PAGTXT = {}


def pag(arq, n):
    if (arq, n) not in PAGTXT:
        PAGTXT[(arq, n)] = re.sub(r"\s+", " ", pymupdf.open(os.path.join(P, arq))[n - 1].get_text())
    return PAGTXT[(arq, n)]


def fmt_pdf(v):
    s = f"{abs(int(v)):,}"
    return [f"({s})", f"-{s}"] if v < 0 else [s]


n_pdf = 0
for (per, q, k), (v, arq, n) in PDF.items():
    if v == 0:
        continue
    if any(x in pag(arq, n) for x in fmt_pdf(v)):
        n_pdf += 1
    else:
        falhas.append(f"PDF {arq} p.{n}: {per} {q} {k} = {v} não encontrado")

# ------------------------------------------------------------------ planilhas (US$ → US$ mm)
WB = {}


def cel(arq, aba, ref, cab=None, cab_ref=None):
    if arq not in WB:
        WB[arq] = openpyxl.load_workbook(os.path.join(P, arq), data_only=True)
    ws = WB[arq][aba]
    if cab is not None:
        h = ws[cab_ref].value
        if str(h).strip() != str(cab):
            falhas.append(f"{arq}!{aba}!{cab_ref}: cabeçalho {h!r} ≠ {cab!r}")
    v = ws[ref].value
    return (None if v in (None, "", "-") else float(v) / 1e6), f"{arq} › {aba} › {ref}"


def linhas_por_rotulo(arq, aba, ini=1, fim=200, colrot="BC"):
    if arq not in WB:
        WB[arq] = openpyxl.load_workbook(os.path.join(P, arq), data_only=True)
    ws = WB[arq][aba]
    out = {}
    for r in range(ini, min(fim, ws.max_row) + 1):
        for c in colrot:
            v = ws[f"{c}{r}"].value
            if isinstance(v, str) and v.strip():
                out.setdefault(v.strip().lower(), r)
    return out


# mapa rótulo da planilha → chave
PADRAO = [
    ("ns", r"^net sales"), ("cogs", r"^cost of sales"), ("gp", r"^gross profit"), ("sga", r"^selling, general"),
    ("oi", r"^operating income"), ("fin", r"^financial cost"), ("eq", r"^equity in(come)? (in|from)"),
    ("imp", r"^impairment"), ("loss", r"^loss on sale"), ("ebt", r"^income( \(loss\))? from continuing operations before|^earnings"),
    ("tax", r"^income tax"), ("ni", r"^consolidated net"), ("min", r"^minority stockholders"), ("maj", r"^majority net"),
    ("ebitda", r"^ebitda$"),
    ("at", r"^total assets"), ("ac", r"^current assets"), ("cash", r"^cash and temporary"), ("rec", r"^receivables"),
    ("inv", r"^inventories"), ("oca", r"^others current assets"), ("anc", r"^non current assets"),
    ("ppe", r"^property, plant"), ("rou", r"^right of use"), ("intg", r"^intangible"), ("lta", r"^long-term assets"),
    ("tl", r"^total liabilities$"), ("pc", r"^current liabilities"), ("cpltd", r"^current portion"),
    ("sup", r"^suppliers"), ("lc", r"^letters of credit"), ("stl", r"^short-term leasings"),
    ("ocl", r"^other current liabilities"), ("pnc", r"^non current liabilities"), ("ltd", r"^long-term debt"),
    ("emp", r"^long-term employee"), ("dtl", r"^long-term deferred"), ("ltl", r"^long-term leasings"),
    ("oltl", r"^other long-term"), ("eqt", r"^consolidated shareholders"), ("eqm", r"^minority shareholders"),
    ("eqj", r"^majority shareholders"), ("tle", r"^total liabilities &"),
]
PADRAO_CF = [
    ("ebitda", r"^ebitda$"), ("taxp", r"^taxes paid"), ("intp", r"^net interest"), ("twc", r"^change in trade"),
    ("oth", r"^others \(other"), ("fx", r"^cta and fx"), ("ocf", r"^operating cash"), ("capex", r"^capital expenditures"),
    ("lease", r"^leasing payments"), ("fcf", r"^free cash"), ("div", r"^dividends"), ("bb", r"^(share )?buy-?back"),
    ("debt", r"^debt$"), ("minp", r"^minority interest payments"), ("ma", r"^mergers"), ("fio", r"^financial instruments"),
    ("dcash", r"^net change in cash"), ("ini", r"^initial cash"), ("fim", r"^cash balance"),
]


def le_bloco(arq, aba, col, cab, cab_ref, padroes, ini=1, fim=200):
    rot = linhas_por_rotulo(arq, aba, ini, fim)
    out = {}
    for k, pat in padroes:
        for txt, r in rot.items():
            if re.search(pat, txt):
                v, ref = cel(arq, aba, f"{col}{r}", cab, cab_ref)
                if v is not None:
                    out[k] = (v, ref)
                break
    return out


XL = {}  # período → quadro → chave → (valor, ref)
# 2023 (comparativo da planilha de 2024)
XL["2023"] = dict(
    IS=le_bloco("Orbia 2024.xlsx", "Income statement", "H", 2023, "H5", PADRAO, 5, 22),
    BS=le_bloco("Orbia 2024.xlsx", "Balance sheet", "D", "Dec 2023", "D5", PADRAO, 5, 34),
    CF=le_bloco("Orbia 2024.xlsx", "Cash Flow Statement", "H", 2023, "H5", PADRAO_CF, 5, 26),
    BI=le_bloco("Orbia 2024.xlsx", "Performance by Business Groups", "H", 2023, "H20",
                [("s", r"^total sales"), ("oi", r"^operating"), ("e", r"^ebitda$"), ("adj", r"^adjusted ebitda")], 20, 24),
)
XL["2023"]["IS"]["adj"] = cel("Orbia 2024.xlsx", "Financial Highlights", "H11", 2023, "H5")
# 2024 e 2025 (planilha de 2025)
for per, c_is, c_bs, c_cf, c_bi, h_bs in (("2024", "I", "E", "G", "G", "Dec 2024"), ("2025", "H", "D", "F", "F", "Dec 2025")):
    XL[per] = dict(
        IS=le_bloco("Orbia 2025.xlsx", "P&L Orbia", c_is, int(per), f"{c_is}3", PADRAO, 3, 20),
        BS=le_bloco("Orbia 2025.xlsx", "BS Orbia", c_bs, h_bs, f"{c_bs}4", PADRAO, 4, 40),
        CF=le_bloco("Orbia 2025.xlsx", "Cash Flow", c_cf, int(per), f"{c_cf}3", PADRAO_CF, 3, 24),
        BI=le_bloco("Orbia 2025.xlsx", "Financial Performance by BG", c_bi, int(per), f"{c_bi}11",
                    [("s", r"^total sales"), ("oi", r"^operating"), ("e", r"^ebitda$"), ("adj", r"^adjusted ebitda")], 11, 15),
    )
    XL[per]["IS"]["adj"] = cel("Orbia 2025.xlsx", "Financial Highlights", f"{'F' if per == '2025' else 'G'}10", int(per),
                               f"{'F' if per == '2025' else 'G'}4")
# semestres e trimestres (planilhas de 2026)
for per, c_is, c_cf in (("1S26", "H", "F"), ("1S25", "I", "G")):
    XL[per] = dict(IS=le_bloco("Orbia 2q26.xlsx", "P&L Orbia", c_is, 2026 if per == "1S26" else 2025, f"{c_is}3", PADRAO, 3, 20),
                   CF=le_bloco("Orbia 2q26.xlsx", "Cash Flow", c_cf, 2026 if per == "1S26" else 2025, f"{c_cf}3", PADRAO_CF, 3, 24))
for per, col, cab in (("jun/26", "D", "Jun 2026"), ("jun/25", "F", "Jun 2025")):
    XL.setdefault(per, {})["BS"] = le_bloco("Orbia 2q26.xlsx", "BS Orbia", col, cab, f"{col}4", PADRAO, 4, 33)
XL.setdefault("mar/26", {})["BS"] = le_bloco("Orbia 1q26.xlsx", "BS Orbia", "D", "Mar 2026", "D4", PADRAO, 4, 33)
BIQ = {}
for per, arq, aba, col, cab, ini in (("4T24", "Orbia 2025.xlsx", "Financial Performance by BG", "D", 2024, 11),
                                     ("4T25", "Orbia 2025.xlsx", "Financial Performance by BG", "C", 2025, 11),
                                     ("1T25", "Orbia 1q26.xlsx", "Financial Performance by BG", "D", 2025, 11),
                                     ("1T26", "Orbia 1q26.xlsx", "Financial Performance by BG", "C", 2026, 11),
                                     ("2T25", "Orbia 2q26.xlsx", "Financial Performance by BG", "D", 2025, 10),
                                     ("2T26", "Orbia 2q26.xlsx", "Financial Performance by BG", "C", 2026, 10)):
    BIQ[per] = le_bloco(arq, aba, col, cab, f"{col}{ini}",
                        [("s", r"^total sales"), ("oi", r"^operating"), ("e", r"^ebitda$"), ("adj", r"^adjusted ebitda")], ini, ini + 4)
# região — planilhas
RGX = {}
for per, arq, aba, col, cab_ref, ini, fim in (("2023", "Orbia 2024.xlsx", "Revenues by region", "I", "I5", 5, 11),
                                              ("2024", "Orbia 2025.xlsx", "Revenues by region", "D", "D20", 20, 26),
                                              ("2025", "Orbia 2025.xlsx", "Revenues by region", "C", "C20", 20, 26)):
    RGX[per] = le_bloco(arq, aba, col, int(per), cab_ref,
                        [("na", r"^north america"), ("eu", r"^europe"), ("sa", r"^south america"), ("as", r"^asia"),
                         ("af", r"^africa"), ("tot", r"^total")], ini, fim)

# ------------------------------------------------------------------ série única
PER = ["2020", "2021", "2022", "2023", "2024", "2025"]
serie, origem = {}, {}
for per in PER:
    for q, chaves in (("IS", IS), ("BS", BS), ("CF", CF), ("BI", BI), ("RG", REG)):
        for k in chaves:
            v = ref = None
            if per in ("2023", "2024", "2025"):
                src = RGX.get(per, {}) if q == "RG" else XL[per].get(q, {})
                if k in src:
                    v, ref = src[k]
            elif (per, q, k) in PDF:
                v, arq, n = PDF[(per, q, k)]
                ref = f"{arq} › p.{n}"
            if v is not None:
                serie[f"{q}.{k}.{per}"] = v
                origem[f"{q}.{k}.{per}"] = ref
for per in ("1S25", "1S26"):
    for q in ("IS", "CF"):
        for k, (v, ref) in XL[per][q].items():
            serie[f"{q}.{k}.{per}"], origem[f"{q}.{k}.{per}"] = v, ref
for per in ("jun/25", "mar/26", "jun/26"):
    for k, (v, ref) in XL[per]["BS"].items():
        serie[f"BS.{k}.{per}"], origem[f"BS.{k}.{per}"] = v, ref
for per, d in BIQ.items():
    for k, (v, ref) in d.items():
        serie[f"BI.{k}.{per}"], origem[f"BI.{k}.{per}"] = v, ref


def g(q, k, per, pad=0.0):
    return serie.get(f"{q}.{k}.{per}", pad)


# ------------------------------------------------------------------ identidades
avisos = []


def chk(nome, per, dif, tol):
    if abs(dif) > tol:
        falhas.append(f"{per} {nome}: diferença {dif:.3f}")
    elif abs(dif) > 0.6:
        avisos.append(f"{per} {nome}: diferença {dif:.3f} (arredondamento da própria Orbia)")


for per in PER + ["jun/25", "mar/26", "jun/26"]:
    tol = 3.5 if per in ("2020", "2021", "2022") else 2.0
    s = lambda k: g("BS", k, per)
    if f"BS.at.{per}" not in serie:
        continue
    chk("AC − componentes", per, s("ac") - (s("cash") + s("rec") + s("inv") + s("oca")), tol)
    chk("ANC − componentes", per, s("anc") - (s("ppe") + s("rou") + s("intg") + s("lta")), tol)
    chk("AT − AC − ANC", per, s("at") - s("ac") - s("anc"), tol)
    chk("PC − componentes", per, s("pc") - (s("cpltd") + s("sup") + s("lc") + s("stl") + s("ocl")), tol)
    chk("PNC − componentes", per, s("pnc") - (s("ltd") + s("emp") + s("dtl") + s("ltl") + s("oltl")), tol)
    chk("PL − minoritários − majoritários", per, s("eqt") - s("eqm") - s("eqj"), tol)
    chk("AT − passivo − PL", per, s("at") - s("tl") - s("eqt"), tol)
for per in PER + ["1S25", "1S26"]:
    tol = 3.5 if per in ("2020", "2021", "2022") else 2.0
    c = lambda k: g("CF", k, per)
    i = lambda k: g("IS", k, per)
    if f"IS.ns.{per}" in serie:
        chk("vendas − custo − lucro bruto", per, i("ns") - i("cogs") - i("gp"), tol)
        chk("lucro bruto − SG&A − EBIT", per, i("gp") - i("sga") - i("oi"), tol)
        chk("EBIT − financeiro + equivalência − impairment − venda − LAIR", per,
            i("oi") - i("fin") + i("eq") - i("imp") - i("loss") - i("ebt"), tol)
        chk("lucro − minoritários − majoritário", per, i("ni") - i("min") - i("maj"), tol)
    if f"CF.ocf.{per}" in serie:
        chk("DFC: EBITDA → OCF", per, c("ebitda") + c("taxp") + c("intp") + c("twc") + c("oth") + c("fx") - c("ocf"), tol)
        chk("DFC: OCF → FCF", per, c("ocf") + c("capex") + c("lease") - c("fcf"), tol)
        chk("DFC: FCF → Δcaixa", per, c("fcf") + c("div") + c("bb") + c("debt") + c("minp") + c("ma") + c("fio") - c("dcash"), tol)
        chk("DFC: início + Δ − fim", per, c("ini") + c("dcash") - c("fim"), tol)
        if per in PER:
            chk("DFC: caixa final − caixa do BP", per, c("fim") - g("BS", "cash", per), tol)
            chk("DFC: EBITDA − DRE", per, c("ebitda") - i("ebitda"), tol)
for i_, per in enumerate(PER[1:], 1):
    tol = 3.5
    chk("caixa inicial − caixa final do ano anterior", per, g("CF", "ini", per) - g("CF", "fim", PER[i_ - 1]), tol)

# release × planilha × Euroland (conferência)
REL = {  # o próprio ano no release/planilha do ano (original) — B&I e consolidado
    ("BI", "s", "2023"): (2678, "Orbia 2023.pdf p.5"), ("BI", "oi", "2023"): (142, "Orbia 2023.pdf p.5"),
    ("BI", "e", "2023"): (284, "Orbia 2023.pdf p.5"), ("BI", "s", "2021"): (2922, "Orbia 2021.pdf p.5"),
    ("BI", "oi", "2021"): (283, "Orbia 2021.pdf p.5"), ("BI", "e", "2021"): (424, "Orbia 2021.pdf p.5"),
    ("BI", "s", "2022"): (2926, "Orbia 2022.pdf p.5"), ("BI", "e", "2022"): (321, "Orbia 2022.pdf p.5"),
    ("IS", "ns", "2023"): (8204, "Orbia 2023.pdf p.11"), ("IS", "ebitda", "2023"): (1460, "Orbia 2023.pdf p.11"),
    ("IS", "tax", "2023"): (329, "Orbia 2023.pdf p.11"), ("BS", "sup", "2023"): (1228, "Orbia 2023.pdf p.12 (fornecedores + cartas de crédito)"),
}
conf = []
for (q, k, per), (v, ref) in REL.items():
    vs = g(q, k, per) + (g("BS", "lc", per) if (q, k) == ("BS", "sup") else 0)
    conf.append(dict(item=f"{q}.{k}.{per}", original=v, fonte_original=ref, vigente=round(vs, 3), dif=round(vs - v, 3)))
    if abs(vs - v) > 1:
        falhas.append(f"conferência {q}.{k}.{per}: vigente {vs:.1f} × original {v}")
# 2023: a planilha de 2024 traz dois valores de IR (Income statement 329,174 × Financial Highlights 328,674)
ir23_fh, _ = cel("Orbia 2024.xlsx", "Financial Highlights", "H15", 2023, "H5")


def euroland():
    data = open(os.path.join(RAIZ, "04_concorrentes/orbia_amanco", "Orbia.xls"), "rb").read()
    ss = 1 << struct.unpack_from("<H", data, 30)[0]
    nfat = struct.unpack_from("<I", data, 44)[0]
    difat = struct.unpack_from("<109I", data, 76)
    fat = []
    for s in difat[:nfat]:
        fat += struct.unpack_from(f"<{ss // 4}I", data, 512 + s * ss)

    def chain(s):
        out = b""
        while s < 0xFFFFFFFA:
            out += data[512 + s * ss:512 + (s + 1) * ss]
            s = fat[s]
        return out
    d = chain(struct.unpack_from("<I", data, 48)[0])
    wbs = None
    for i in range(len(d) // 128):
        e = d[i * 128:(i + 1) * 128]
        nl = struct.unpack_from("<H", e, 64)[0]
        if e[:nl - 2].decode("utf-16le") == "Workbook":
            wbs = chain(struct.unpack_from("<I", e, 116)[0])[:struct.unpack_from("<I", e, 120)[0]]

    def rk(v):
        x = float(v >> 2) if v & 2 else struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
        return x / 100 if v & 1 else x
    p, sst, cells = 0, [], {}
    while p + 4 <= len(wbs):
        t, ln = struct.unpack_from("<HH", wbs, p)
        r = wbs[p + 4:p + 4 + ln]
        p += 4 + ln
        if t == 0x00FC:
            n, q = struct.unpack_from("<I", r, 4)[0], 8
            for _ in range(n):
                cc, fl = struct.unpack_from("<HB", r, q)
                q += 3
                nr = ne = 0
                if fl & 8:
                    nr = struct.unpack_from("<H", r, q)[0]
                    q += 2
                if fl & 4:
                    ne = struct.unpack_from("<I", r, q)[0]
                    q += 4
                if fl & 1:
                    sst.append(r[q:q + 2 * cc].decode("utf-16le"))
                    q += 2 * cc
                else:
                    sst.append(r[q:q + cc].decode("latin1"))
                    q += cc
                q += 4 * nr + ne
        elif t == 0x00FD:
            ro, co, _, i = struct.unpack_from("<HHHI", r)
            cells[(ro, co)] = sst[i]
        elif t == 0x0203:
            ro, co, _, v = struct.unpack_from("<HHHd", r)
            cells[(ro, co)] = v
        elif t == 0x027E:
            ro, co, _, v = struct.unpack_from("<HHHI", r)
            cells[(ro, co)] = rk(v)
        elif t == 0x00BD:
            ro, c0 = struct.unpack_from("<HH", r)
            for k in range((ln - 6) // 6):
                _, v = struct.unpack_from("<HI", r, 4 + 6 * k)
                cells[(ro, c0 + k)] = rk(v)
    return cells


EU = euroland()
eu_conf = []
COLS = {str(int(float(v))): c for (r_, c), v in EU.items() if r_ == 3 and str(v).strip() in PER[1:]}
# Orbia.xls: linhas (0-index) e colunas 2..6 = 2021..2025
for nome, lin, q, k in (("Net sales", 4, "IS", "ns"), ("EBITDA", 10, "IS", "ebitda"), ("Total assets", 13, "BS", "at"),
                        ("Operating cash flow", 26, "CF", "ocf"), ("Cash balance", 29, "CF", "fim"),
                        ("B&I total sales", 34, "BI", "s"), ("B&I operating income", 43, "BI", "oi"),
                        ("B&I EBITDA", 52, "BI", "e"), ("South America", 62, "RG", "sa"), ("Net debt", 70, "ND", "")):
    for per in PER[1:]:
        ev = EU.get((lin, COLS[per]))
        if not isinstance(ev, float):
            continue
        if q == "ND":
            vs = None
        else:
            vs = g(q, k, per)
        eu_conf.append(dict(item=nome, per=per, euroland=round(ev, 3), serie=None if vs is None else round(vs, 3)))
        if vs is not None and abs(vs - ev) > 1.5:
            falhas.append(f"Euroland × série {nome} {per}: {ev:.1f} × {vs:.1f}")
# dívida líquida divulgada (releases e planilhas) — para conferir a conta
ND = {"2020": (2751, "Orbia 2021.pdf p.2"), "2021": (2738, "Orbia 2021.pdf p.3"), "2022": (3149, "Orbia 2022.pdf p.4"),
      "2023": (3430, "Orbia 2023.pdf p.4")}
for per, (cA, cB) in (("2024", ("Orbia 2025.xlsx", "G21")), ("2025", ("Orbia 2025.xlsx", "F21"))):
    v, ref = cel(cA, "Financial Highlights", cB, int(per), cB[0] + "4")
    ND[per] = (v, ref)
v, ref = cel("Orbia 2q26.xlsx", "Financial Highlights", "C19", 2026, "C4")
ND["jun/26"] = (v, ref)
for per, (v, ref) in ND.items():
    if isinstance(v, (int, float)) and ".pdf p." in ref:
        arq, pg = ref.split(" p.")
        if f"{int(v):,}" not in pag(arq, int(pg)):
            falhas.append(f"dívida líquida {per} {v} não achada em {ref}")

os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
json.dump(dict(avisos=avisos, serie=serie, origem=origem, rotulos=ROT, divida_liquida_divulgada=ND, conferencia_original=conf,
               conferencia_euroland=eu_conf, ir_2023_financial_highlights=ir23_fh, orig_divergentes={str(k): v for k, v in ORIG.items()}),
          open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"números de PDF conferidos no texto da página: {n_pdf}")
print(f"valores na série: {len(serie)} · conferências release/planilha: {len(conf)} · Euroland: {len(eu_conf)}")
for c in conf:
    print(f"  {c['item']:<14} original {c['original']:>8} ({c['fonte_original']}) · vigente {c['vigente']:>10} · dif {c['dif']}")
print(f"IR 2023 na planilha de 2024: Income statement {g('IS', 'tax', '2023'):.3f} × Financial Highlights {ir23_fh:.3f}")
print(f"AVISOS: {len(avisos)}")
for a in avisos:
    print("  ", a)
print(f"FALHAS: {len(falhas)}")
for f in falhas:
    print("  ", f)
sys.exit(1 if falhas else 0)
