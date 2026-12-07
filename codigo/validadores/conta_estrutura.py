"""Fase 12 — mede a estrutura do storytelling contra a regra do autor (02/10/2026).

Regra: 25 a 40 slides de CORPO (sem capa, agenda e Q&A), cada um com 3 a 4 visuais (### Gráfico, ### Visual ou
### Tabela — quadro de texto não conta); apêndice sem limite de slides, mas no máximo 4 GRÁFICOS por slide de apêndice
(cada seção "## Apêndice …" é um slide; um apêndice com mais de 4 gráficos precisa ser dividido).
Uso: python conta_estrutura.py [caminho do .md]   (padrão: _arquivo/storytelling/storytelling_entrega7_final.md, o ativo, na raiz)
Saída: relatório no terminal; código de saída 1 se alguma regra falhar.
Fase 14 (07/10/2026): o corpo vai do slide 3 ao anterior ao Q&A (os slides numerados depois do Q&A, como o apêndice do
registro da E3, não contam); um arquivo de registro pode declarar desvios na linha <!-- QA-DESVIOS: corpo; visuais -->,
que viram "desvio declarado" e não pendência.
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))  # raiz do repo (P2, 08/10/2026)
ARQ = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "_arquivo/storytelling/storytelling_entrega7_final.md")
NAO_CORPO = re.compile(r"\bcapa\b|agenda|assuntos desta apresentação|q&a", re.I)

slides, apendices, atual = [], [], None
for linha in open(ARQ, encoding="utf-8"):
    m = re.match(r"^## (Slide \d+|Apêndice [A-Z]+[\w.-]*)(.*)", linha)
    if m:
        atual = {"id": m.group(1), "titulo": m.group(2).strip(" —\n"), "g": 0, "v": 0, "t": 0}
        (slides if atual["id"].startswith("Slide") else apendices).append(atual)
        continue
    if linha.startswith("# "):
        atual = None
    if atual and linha.startswith("### "):
        if linha.startswith("### Gráfico"):
            atual["g"] += 1
        elif linha.startswith("### Visual"):
            atual["v"] += 1
        elif linha.startswith("### Tabela"):
            atual["t"] += 1

qa = [int(s["id"].split()[1]) for s in slides if re.match(r"q&a", s["titulo"], re.I)]
fim = qa[0] - 1 if qa else 10 ** 6
corpo = [s for s in slides if not NAO_CORPO.search(s["titulo"]) and 3 <= int(s["id"].split()[1]) <= fim]
texto = open(ARQ, encoding="utf-8").read()
m_dev = re.search(r"<!-- QA-DESVIOS: ([^>]*?) -->", texto)
DESVIOS = {x.strip() for x in m_dev.group(1).split(";")} if m_dev else set()
falhas, desvios = [], []
print("=" * 78 + f"\nESTRUTURA — {os.path.basename(ARQ)}\n" + "=" * 78)
print(f"Slides no total: {len(slides)} · de corpo: {len(corpo)} (meta 25–40)")
if not slides and apendices:
    print("Arquivo só de apêndice: a regra do corpo não se aplica")
elif not 25 <= len(corpo) <= 40:
    (desvios if "corpo" in DESVIOS else falhas).append(f"corpo com {len(corpo)} slides (meta 25–40)")
fora = [s for s in corpo if not 3 <= s["g"] + s["v"] + s["t"] <= 4]
print(f"Slides de corpo com 3–4 visuais: {len(corpo) - len(fora)} de {len(corpo)}")
for s in fora:
    n = s["g"] + s["v"] + s["t"]
    (desvios if "visuais" in DESVIOS else falhas).append(f"{s['id']} ({s['titulo'][:50]}): {n} visuais")
gordos = [a for a in apendices if a["g"] > 4]
print(f"Apêndices (seções): {len(apendices)} · com mais de 4 gráficos: {len(gordos)}")
for a in gordos:
    falhas.append(f"{a['id']} ({a['titulo'][:50]}): {a['g']} gráficos — dividir em slides de até 4")
print("=" * 78)
print(f"RESULTADO: {len(falhas)} pendência(s) contra a regra" + (f", {len(desvios)} desvio(s) declarado(s)" if desvios else ""))
for f in falhas:
    print("  -", f)
for f in desvios:
    print("  - DESVIO DECLARADO:", f)
sys.exit(1 if falhas else 0)
