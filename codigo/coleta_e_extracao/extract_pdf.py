#!/usr/bin/env python
"""
extract_pdf.py — utilitário de extração de texto para o projeto Tigre (Private Equity).

Uso:
    python codigo/coleta_e_extracao/extract_pdf.py "caminho/arquivo.pdf"            # imprime o texto
    python codigo/coleta_e_extracao/extract_pdf.py "caminho/arquivo.pdf" saida.txt  # salva em .txt
    python codigo/coleta_e_extracao/extract_pdf.py --titles "caminho/arquivo.pdf"   # só títulos/1as linhas por página (mapa rápido)
    python codigo/coleta_e_extracao/extract_pdf.py --pages 1-10 "arquivo.pdf" saida.txt  # só um intervalo de páginas

Por que existe: o Read nativo de PDF do Claude Code depende de poppler
(pdftoppm). Quando o poppler não está instalado (caso deste ambiente Windows),
este script (pdfplumber) gera um .txt legível que o Claude pode ler com Read.

Os PDFs da Tigre (FRE 210 p., ITR/DFP ~50-90 p. cada) são grandes; use `saida.txt`
para materializar o texto e depois `Read` no .txt em blocos.
"""
import sys
import pdfplumber


def _parse_pages(spec, n):
    """'1-10' -> range(0,10); '5' -> [4]; None -> todas."""
    if not spec:
        return range(n)
    if "-" in spec:
        a, b = spec.split("-", 1)
        return range(max(0, int(a) - 1), min(n, int(b)))
    return [int(spec) - 1]


def extract_text(src, dst=None, pages_spec=None):
    with pdfplumber.open(src) as pdf:
        n = len(pdf.pages)
        idxs = _parse_pages(pages_spec, n)
        parts = []
        for i in idxs:
            page = pdf.pages[i]
            parts.append(f"\n===== PÁGINA {i+1}/{n} =====\n" + (page.extract_text() or ""))
    out = "".join(parts)
    if dst:
        with open(dst, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"OK: {len(list(idxs))} de {n} páginas -> {dst}")
    else:
        print(out)


def extract_titles(src):
    with pdfplumber.open(src) as pdf:
        for i, page in enumerate(pdf.pages):
            lines = (page.extract_text() or "").strip().split("\n")
            title = " ".join(lines[:2]) if lines else ""
            print(f"p{i+1}: {title[:120]}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    if args[0] == "--titles":
        extract_titles(args[1])
    elif args[0] == "--pages":
        pages_spec = args[1]
        src = args[2]
        dst = args[3] if len(args) > 3 else None
        extract_text(src, dst, pages_spec)
    else:
        src = args[0]
        dst = args[1] if len(args) > 1 else None
        extract_text(src, dst)
