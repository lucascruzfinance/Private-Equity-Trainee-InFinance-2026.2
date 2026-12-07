# -*- coding: utf-8 -*-
"""
Fase 12 (Excel) - extrator das demonstracoes no formato AUDITADO (DFP 2021 e DFP 2022):
colunas Controladora (ano, ano-1) e Consolidado (ano, ano-1). Guarda so o CONSOLIDADO.
Regra: cada rotulo e seguido de 4 valores; se vierem 5 numeros, o primeiro e o numero da nota.
Saida: codigo/coleta_e_extracao/auditado_extraido.json
"""
import json, os, re, sys
import pymupdf

sys.stdout.reconfigure(encoding="utf-8")
ROOT = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))
SRC = os.path.join(ROOT, "02_tigre/filings", "itr_e_dfp")
OUT = os.path.join(ROOT, "05_analises_e_teses/pesquisas_fase11", "calculos_p7_excel", "auditado_extraido.json")

PAGINAS = {  # arquivo: {demonstracao: [paginas]}
    "tigre_dfp_2022.pdf": {"BP": [15], "DRE": [16], "DFC": [19, 20]},
    "tigre_dfp_2021.pdf": {"BP": [16], "DRE": [17], "DFC": [20, 21]},
}
NUM = re.compile(r"^\(?-?\d{1,3}(\.\d{3})*(,\d+)?\)?$|^-$")
NOTA = re.compile(r"^\d{1,2}(\s*\([a-z]\))?$")
IGNORA = re.compile(r"Tigre S\.A\.|Balanço patrimonial|Demonstração|Exercícios findos|Em milhares|"
                    r"As notas explicativas|^\d+ de \d+$|DocuSign|^Nota$|^Controladora$|^Consolidado$|"
                    r"^20\d\d$|^Ativo$|^Passivo$")


def valor(s):
    s = s.strip()
    if s == "-":
        return 0.0
    neg = s.startswith("(") or s.startswith("-")
    s = s.strip("()-")
    v = float(s.replace(".", "").replace(",", "."))
    return -v if neg else v


def parse(textos):
    toks = []
    for t in textos:
        for l in t.split("\n"):
            l = l.strip()
            if not l or IGNORA.search(l):
                continue
            toks.append(l)
    regs, rotulo, buf = [], None, []

    def fecha():
        if rotulo is None or not buf:
            return
        nums = list(buf)
        if len(nums) == 5 and NOTA.match(nums[0]):
            nums = nums[1:]
        if len(nums) >= 4:
            regs.append({"rotulo": rotulo, "vals": [valor(x) for x in nums[-4:]]})
        elif len(nums) == 2:  # linhas so do consolidado (raras)
            regs.append({"rotulo": rotulo, "vals": [None, None] + [valor(x) for x in nums]})

    for tk in toks:
        if NUM.match(tk) or (NOTA.match(tk) and rotulo and not buf):
            buf.append(tk)
        else:
            fecha()
            rotulo, buf = tk, []
    fecha()
    return regs


res = {}
for arq, demos in PAGINAS.items():
    doc = pymupdf.open(os.path.join(SRC, arq))
    res[arq] = {}
    for nome, pgs in demos.items():
        regs = parse([doc[p - 1].get_text() for p in pgs])
        # guarda consolidado (colunas 3 e 4 = ano, ano-1)
        res[arq][nome] = [{"rotulo": r["rotulo"], "ano": r["vals"][2], "ano_ant": r["vals"][3]} for r in regs]
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for arq in res:
    for nome, regs in res[arq].items():
        print("=====", arq, nome, len(regs))
        for r in regs:
            print(f"   {r['rotulo'][:55]:55s} {r['ano']!s:>14} {r['ano_ant']!s:>14}")
