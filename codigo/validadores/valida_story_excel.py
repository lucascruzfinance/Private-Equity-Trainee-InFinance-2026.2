# -*- coding: utf-8 -*-
"""
Fase 12b - valida que o _arquivo/storytelling/storytelling_entrega3_consertado.md puxa os dados do Excel_Trainee_Tigre.xlsx.
[1] todo grafico tem linha **Excel:**;  [2] toda celula citada existe e tem valor;
[3] todo numero da linha **Dados:** aparece nas celulas citadas (com o arredondamento do texto; aceita escala
    % <-> fracao, R$ mil <-> R$ mm <-> R$ bi, t <-> mil t e sinal entre parenteses).
Uso: python valida_story_excel.py [caminho do .md]   (depois de recalcular o Excel; padrão: _arquivo/storytelling/storytelling_entrega7_final.md)
Fase 14 (07/10/2026): o caminho é argumento. Gráficos com id numérico (corpo e apêndice numerado, ex.: 15.1) precisam da
linha **Excel:**; gráficos de apêndice com id de letra (ex.: N.9, S15.1, P34.2) são conferidos quando têm a linha (aba e
células precisam existir) e, sem ela, viram aviso.
"""
import os, re, sys
import openpyxl
from openpyxl.utils import range_boundaries
sys.stdout.reconfigure(encoding="utf-8")
RAIZ = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))  # raiz do repo (P2, 08/10/2026)
wb = openpyxl.load_workbook(os.path.join(RAIZ, "Excel_Trainee_Tigre.xlsx"), data_only=True)
ARQ = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "_arquivo/storytelling/storytelling_entrega7_final.md")
L = open(ARQ, encoding="utf-8").read().split("\n")

# blocos de grafico
blocos, atual = [], None
for i, l in enumerate(L):
    m = re.match(r"^### Gráfico ([A-Z]*\d+\.\d+|[A-Z]+\d*\.\d+[a-z]?) — ", l)
    if m:
        atual = {"id": m.group(1), "dados": "", "excel": None, "linha": i + 1}
        blocos.append(atual)
        continue
    if l.startswith("### ") or l.startswith("## ") or l.startswith("**FALA"):
        atual = None
        continue
    if atual is None:
        continue
    if l.startswith("- **Dados:**"):
        atual["dados"] = l; atual["_d"] = True
    elif atual.get("_d") and l.startswith("  "):
        atual["dados"] += " " + l.strip()
    else:
        atual["_d"] = False
    if l.startswith("- **Excel:**"):
        atual["excel"] = l

re_ref = re.compile(r"`([A-Za-zÀ-ú_ 0-9]+)!([A-Z]+\d+(?::[A-Z]+\d+)?(?:, [A-Z]+\d+(?::[A-Z]+\d+)?)*)`")
re_num = re.compile(r"(?<![\w/])[\(−+-]?\d{1,3}(?:\.\d{3})*(?:,\d+)?\)?%?")

falhas, avisos = [], []
print("=" * 78 + f"\nVALIDAÇÃO {os.path.basename(ARQ)} ↔ Excel\n" + "=" * 78)
for b in blocos:
    if not b["excel"]:
        (falhas if b["id"][0].isdigit() else avisos).append(f"{b['id']}: sem linha **Excel:**")
        continue
    vals, textos = [], []
    for aba, rng in re_ref.findall(b["excel"]):
        if aba not in wb.sheetnames:
            falhas.append(f"{b['id']}: aba inexistente {aba}")
            continue
        ws = wb[aba]
        for parte in rng.split(", "):
            c0, r0, c1, r1 = range_boundaries(parte if ":" in parte else f"{parte}:{parte}")
            vazias = 0
            for r in range(r0, r1 + 1):
                linha_vals = [ws.cell(r, c).value for c in range(c0, c1 + 1)]
                if all(v is None for v in linha_vals):
                    vazias += 1
                vals += [v for v in linha_vals if isinstance(v, (int, float))]
                textos.extend(v for v in linha_vals + [ws.cell(r, 1).value] if isinstance(v, str))
            if vazias:
                falhas.append(f"{b['id']}: {aba}!{parte} tem {vazias} linha(s) vazia(s)")
    # numeros do texto
    txt = re.sub(r"\b\d{2}/\d{2}(?:/\d{2,4})?\b", " ", b["dados"])  # datas
    txt = re.sub(r"\b(19|20)\d{2}\b", " ", txt)                     # anos
    txt = re.sub(r"\b[1-4]T\d{2}\b|FY\d{4}|jun/\d{2,4}|jan–\w+/\d{2}|gráfico \d+\.\d+", " ", txt)
    txt = re.sub(r"(?<![\d.,])(?<!R\$ )\b\d+(?:\.\d{3})? (?:mm|L)\b(?! \*)", " ", txt)  # diâmetros e litros
    txt = re.sub(r"\b\d+ (?:meses|itens|estados|cidades|empresas|pessoas|anos|assentos)\b", " ", txt)
    faltam = []
    for tok in re_num.findall(txt):
        neg = tok.startswith(("(", "−", "-")) and not tok.startswith("+")
        t = tok.strip("()+−-%")
        dec = len(t.split(",")[1]) if "," in t else 0
        x = float(t.replace(".", "").replace(",", "."))
        if x == 0 or (dec == 0 and x < 10 and not tok.endswith("%")):
            continue  # contagens pequenas (3 anos, 2 assentos...)
        ok = any(tok.strip("()") in x for x in textos)  # spreads e choques guardados como texto/rótulo
        tol = 10 ** (-dec) * 0.5 + 1e-9
        for v in ([] if ok else vals):
            for esc in (1, 100, 0.001, 0.000001, 1000):
                y = abs(v) * esc
                if abs(y - x) <= tol or abs(abs(v - 100) - x) <= tol:  # índice base 100 → variação
                    ok = True; break
            if ok:
                break
        if not ok:
            faltam.append(tok)
    if faltam:
        avisos.append(f"{b['id']}: número(s) do Dados sem célula correspondente: {', '.join(faltam)}")
print(f"[1] gráficos: {len(blocos)}; com linha Excel: {sum(1 for b in blocos if b['excel'])}")
print(f"[2]/[3] ver abaixo")
print("=" * 78)
print(f"RESULTADO: {len(falhas)} falha(s), {len(avisos)} aviso(s)")
for f in falhas:
    print("  FALHA ", f)
for a in avisos:
    print("  AVISO ", a)
sys.exit(1 if falhas else 0)
