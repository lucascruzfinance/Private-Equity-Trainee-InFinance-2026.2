# Fase 42: mede títulos e subtítulos de um storytelling (slide <= 51; subtítulo 90-105 com no máximo um número; gráfico <= 58) e a pontuação proibida.
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
ini = sys.argv[2] if len(sys.argv) > 2 else None
if ini: t = t[t.index(ini):]
fim = sys.argv[3] if len(sys.argv) > 3 else None
if fim and fim in t: t = t[:t.index(fim)]
erros = 0
for m in re.finditer(r"\*\*(Título do slide|Subtítulo do slide|Título|Subtítulo):\*\* `([^`]*)`", t):
    k, x = m.group(1), m.group(2)
    n = len(re.findall(r"\d+(?:,\d+)?", x)); bad = [c for c in ":;()—" if c in x] + (["."] if re.search(r"\.(?!\d)", x) else [])
    if k == "Título do slide": ok = len(x) <= 51
    elif k == "Título": ok = len(x) <= 58
    else: ok = 90 <= len(x) <= 105 and n <= 1
    if k.startswith("Subt") and bad: ok = False
    if not ok:
        erros += 1; print("XX", k, len(x), n, bad, x)
print("erros", erros)
