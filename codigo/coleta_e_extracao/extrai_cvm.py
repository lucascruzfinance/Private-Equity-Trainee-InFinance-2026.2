# -*- coding: utf-8 -*-
"""
Fase 12 (Excel) - extrator das demonstracoes CONSOLIDADAS no formato padrao CVM
(DFP 2025, ITR 1T26 e ITR 2T26). Le as paginas 'DFs Consolidadas / ...' e devolve,
para cada demonstracao, as linhas (codigo, descricao, valores por coluna).
Saida: codigo/coleta_e_extracao/cvm_extraido.json

Nao altera nenhum arquivo-fonte: so le os PDFs.
"""
import json, os, re, sys
import pymupdf

sys.stdout.reconfigure(encoding="utf-8")
ROOT = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))
SRC = os.path.join(ROOT, "02_tigre/filings", "itr_e_dfp")
OUT = os.path.join(ROOT, "05_analises_e_teses/pesquisas_fase11", "calculos_p7_excel", "cvm_extraido.json")

ARQUIVOS = {
    "DFP2025": "tigre_dfp_2025.pdf",
    "ITR1T26": "tigre_itr_1t26.pdf",
    "ITR2T26": "tigre_itr_2t26.pdf",
}
COD = re.compile(r"^[1-9](\.\d{2})*$")
NUM = re.compile(r"^-?\d{1,3}(\.\d{3})*(,\d+)?$")


def num(s):
    return float(s.replace(".", "").replace(",", "."))


def parse_pagina(texto):
    linhas = [l.strip() for l in texto.split("\n") if l.strip()]
    # cabecalho de colunas: linhas com periodo/data depois de 'Descrição da Conta'
    cols = []
    for l in linhas[:30]:
        if re.search(r"\d{2}/\d{2}/\d{4}", l):
            cols.append(l)
    def eh_cod(k):
        # codigo CVM: 1 digito + grupos de 2 digitos; linha seguinte e a descricao (texto)
        if not COD.match(linhas[k]):
            return False
        if "." in linhas[k]:
            return True
        return k + 1 < len(linhas) and not NUM.match(linhas[k + 1])

    regs, i = [], 0
    while i < len(linhas):
        if eh_cod(i) and i + 1 < len(linhas):
            cod, desc = linhas[i], linhas[i + 1]
            vals, j = [], i + 2
            # descricao quebrada em mais de uma linha
            while j < len(linhas) and not NUM.match(linhas[j]) and not eh_cod(j) and not vals:
                if re.search(r"PÁGINA|DFP -|ITR -|Versão", linhas[j]):
                    break
                desc += " " + linhas[j]
                j += 1
            while j < len(linhas) and NUM.match(linhas[j]) and not eh_cod(j):
                vals.append(num(linhas[j]))
                j += 1
            regs.append({"cod": cod, "desc": desc, "vals": vals})
            i = j
        else:
            i += 1
    return cols, regs


resultado = {}
for chave, arq in ARQUIVOS.items():
    doc = pymupdf.open(os.path.join(SRC, arq))
    demos = {}
    for n, p in enumerate(doc):
        t = p.get_text()
        m = re.search(r"DFs Consolidadas\s*/\s*([^\n]+)", t)
        if not m:
            continue
        nome = m.group(1).strip()
        if "Mutações" in nome:
            continue
        cols, regs = parse_pagina(t)
        d = demos.setdefault(nome, {"colunas": cols, "paginas": [], "linhas": []})
        d["paginas"].append(n + 1)
        if not d["colunas"] and cols:
            d["colunas"] = cols
        d["linhas"].extend(regs)
    resultado[chave] = demos
    print(chave, {k: (v["paginas"], len(v["linhas"])) for k, v in demos.items()})

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(resultado, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("salvo:", OUT)
