"""P4 (Fase 12) — checagem de estética do deck (F4.2, F4.3, F4.4 e F3.11 do feedback da banca).

Sem argumento: confere o storytelling. Com um PDF: confere também o texto extraído do PDF exportado do deck.
  [1] F4.2  "Observações" no lugar de "Notas"
  [2] F4.4  decimal com ponto (12.5%, 3.12x) em título, subtítulo e dados — o padrão é vírgula
  [3] F4.4  negativo entre parênteses nos dados dos gráficos — o padrão do deck é o sinal de menos (−30)
  [4] F4.3  título de gráfico em caixa de título (palavra de conteúdo com inicial maiúscula) e título de slide em caixa
            de frase (só a primeira palavra e nomes próprios em maiúscula)
  [5] F3.11 "% do total" ao lado de valor absoluto no mesmo gráfico (só no PDF; no roteiro, a unidade está no título)
Uso: python p4_estetica.py [caminho do .md] [caminho do PDF]   (padrão do .md: _arquivo/storytelling/storytelling_entrega7_final.md; a ordem não importa)
Fase 14 (07/10/2026): o .md é argumento; o trecho conferido vai da PARTE 2 até a PARTE 4 (ou até o fim, se não houver).
Saída: relatório; código 1 se houver falha ([1], [2] e [4] para gráfico são falha; [3] e caixa de frase são aviso).
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))  # raiz do repo (P2, 08/10/2026)
ARGS = sys.argv[1:]
MDS = [a for a in ARGS if a.lower().endswith(".md")]
PDFS = [a for a in ARGS if a.lower().endswith(".pdf")]
MD = MDS[0] if MDS else os.path.join(RAIZ, "_arquivo/storytelling/storytelling_entrega7_final.md")
t = open(MD, encoding="utf-8").read()
_ini = t.find("# PARTE 2")
_ini = _ini if _ini >= 0 else 0  # arquivo só de apêndice (apendices.md): confere o arquivo inteiro
_fim = t.find("# PARTE 4", _ini) if _ini else -1
deck = t[_ini:_fim if _fim > 0 else len(t)]
falhas, avisos = [], []
MINUSC = {"de", "da", "do", "das", "dos", "e", "em", "por", "para", "com", "sobre", "a", "o", "as", "os", "no", "na",
          "nos", "nas", "ao", "aos", "à", "às", "até", "entre", "contra", "sem", "ou", "que", "um", "uma", "x", "×", "se",
          "pelo", "pela", "pelos", "pelas", "como", "mais", "menos", "já", "só", "não", "vs", "antes", "após", "sob",
          "seus", "suas", "seu", "sua", "onde", "quando", "mm", "m", "km", "kt", "t", "bi", "ha"}
PROPRIOS = {"Tigre", "Krona", "Advent", "João", "Hansen", "Júnior", "Brasil", "Nordeste", "Norte", "Alagoas", "Escada",
            "Amanco", "Wavin", "Braskem", "Unipar", "Unit", "Economics", "Private", "Equity", "Trainee"}

print("=" * 78 + f"\nESTÉTICA — {os.path.basename(MD)}" + (" + PDF" if PDFS else "") + "\n" + "=" * 78)

# [1] Observações
n = len(re.findall(r"\bObservaç(?:ão|ões)\b", deck))
print(f"[1] 'Observações' no deck: {n}")
if n:
    falhas.append(f"{n} ocorrência(s) de 'Observações' (usar 'Notas')")

# linhas de título, subtítulo e dados dos blocos de gráfico
linhas = []
for bloco in re.split(r"(?m)^### ", deck)[1:]:
    if not bloco.startswith(("Gráfico", "Visual", "Tabela")):
        continue
    ident = bloco.split(" — ")[0]
    dentro = False
    for ln in bloco.split("\n")[1:]:
        if ln.startswith(("- **Título:**", "- **Subtítulo:**", "- **Dados:**")):
            dentro = True
            linhas.append((ident, ln))
            continue
        if ln.startswith(("- **", "**", "#", "|")) or not ln.strip():
            dentro = False
        elif dentro:
            linhas.append((ident, ln))

# [2] decimal com ponto
RE_PONTO = re.compile(r"(?<![\w.,/§])\d{1,3}\.\d{1,2}(?=\s?(?:%|x\b|p\.p\.| bi\b| mm\b| p\.p))")
pontos = [(i, m.group(0)) for i, ln in linhas for m in RE_PONTO.finditer(ln)]
print(f"[2] decimal com ponto em título, subtítulo ou dados: {len(pontos)}")
for i, x in pontos[:10]:
    print(f"      {i}: {x}")
if pontos:
    falhas.append(f"{len(pontos)} decimal(is) com ponto")

# [3] negativo entre parênteses nos dados
par = [(i, m.group(0)) for i, ln in linhas if "**Dados:**" in ln or not ln.startswith("- **")
       for m in re.finditer(r"\(\d{1,3}(?:\.\d{3})*,\d+\)", ln)]
print(f"[3] negativo entre parênteses nos dados: {len(par)} (aviso — o padrão do deck é −30)")
for i, x in par[:10]:
    print(f"      {i}: {x}")
if par:
    avisos.append(f"{len(par)} negativo(s) entre parênteses nos dados")

# [4] caixa dos títulos
fora_titulo = []
for i, ln in linhas:
    m = re.match(r"- \*\*Título:\*\* `([^`\[]+)", ln)
    if not m or not i.startswith("Gráfico"):
        continue
    for w in re.findall(r"[A-Za-zÀ-ú][\wÀ-ú'’-]*", m.group(1)):
        if w.lower() in MINUSC or w[0].isupper() or any(c.isdigit() for c in w):
            continue
        fora_titulo.append((i, m.group(1).strip(), w))
        break
print(f"[4a] título de gráfico fora da caixa de título: {len(fora_titulo)}")
for i, tit, w in fora_titulo[:12]:
    print(f"      {i}: '{w}' em \"{tit[:70]}\"")
if fora_titulo:
    falhas.append(f"{len(fora_titulo)} título(s) de gráfico fora da caixa de título")
frase = []
for n_sl, tit in re.findall(r"(?m)^## Slide (\d+) — .*\n\n- \*\*Título do slide:\*\* `([^`]+)`", deck):
    palavras = [w for w in re.findall(r"[A-Za-zÀ-ú][\wÀ-ú'’-]*", tit)[1:]
                if w.lower() not in MINUSC and len(w) > 3 and not w.isupper() and w not in PROPRIOS]
    if palavras and sum(w[0].isupper() for w in palavras) / len(palavras) <= 0.6:  # 14/10/2026: padrão = Caixa de Título (molde Constellation)
        frase.append((n_sl, tit))
print(f"[4b] título de slide em caixa de frase (o padrão, desde 14/10/2026, é Caixa de Título): {len(frase)} (aviso)")
for n_sl, tit in frase:
    print(f"      slide {n_sl}: {tit}")
if frase:
    avisos.append(f"{len(frase)} título(s) de slide em caixa de frase")

# [5] PDF
if PDFS:
    # Fase 14: o texto conferido é o VISÍVEL da página (PyMuPDF corta na área do slide). O pypdf também lê caixas fora da
    # área do slide (no deck da E3, o guia de estilo do template, com "Fontes, Observações e divisões…"), que a banca não vê:
    # elas viram aviso, não falha.
    import pymupdf
    from pypdf import PdfReader
    txt = "\n".join(pg.get_text() for pg in pymupdf.open(PDFS[0]))
    tudo = "\n".join((pg.extract_text() or "") for pg in PdfReader(PDFS[0]).pages)
    obs = len(re.findall(r"\bObservaç(?:ão|ões)\b", txt))
    ocultos = len(re.findall(r"\bObservaç(?:ão|ões)\b", tudo)) - obs
    if ocultos > 0:
        avisos.append(f"PDF: {ocultos} 'Observações' fora da área visível do slide (texto oculto do template)")
    pts = re.findall(r"(?<![\w.,/§])\d{1,3}\.\d{1,2}(?=\s?(?:%|x\b|p\.p\.))", txt)
    tot = len(re.findall(r"% do total", txt))
    print(f"[5] PDF {os.path.basename(PDFS[0])}: 'Observações' {obs} · decimal com ponto {len(pts)} · '% do total' {tot}")
    if obs:
        falhas.append(f"PDF: {obs} 'Observações'")
    if pts:
        falhas.append(f"PDF: {len(pts)} decimal(is) com ponto (ex.: {', '.join(pts[:5])})")
    if tot:
        avisos.append(f"PDF: {tot} '% do total' — conferir se não divide eixo com valor absoluto (F3.11)")

print("=" * 78 + f"\nRESULTADO: {len(falhas)} falha(s), {len(avisos)} aviso(s)")
for x in falhas:
    print("  FALHA ", x)
for x in avisos:
    print("  AVISO ", x)
sys.exit(1 if falhas else 0)
