# -*- coding: utf-8 -*-
"""Confere a aba 'Ganho Share' (Tese Brasil: baixar preço no saneamento e roubar share da Corr Plastik).
Escopo: shares e sensibilidade, sem EBITDA/caixa/VPL. Uso: python f_ganho_share_confere.py [Excel do grupo]."""
import sys, openpyxl
XLSX = sys.argv[1] if len(sys.argv) > 1 else "modelo_do_grupo_versao_de_trabalho.xlsx"

def findrow(ws, txt):
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, 2).value
        if v and txt in str(v):
            return r
    return None

def main():
    ws = openpyxl.load_workbook(XLSX, data_only=True)["Ganho Share"]
    falhas = []
    def chk(nome, got, esp, tol):
        ok = got is not None and abs(got - esp) <= tol
        print(f"  [{'ok' if ok else 'FALHA'}] {nome}: {got} (esp {esp} ± {tol})")
        if not ok: falhas.append(nome)

    print("Conferência da aba Ganho Share (saneamento × Corr Plastik)")
    rt = findrow(ws, "Total Tigre (consequência)")
    chk("share total 2025", ws.cell(rt, 3).value, 0.267, 0.003)
    chk("share total com saneamento-base", ws.cell(rt, 5).value, 0.291, 0.003)
    # bloco 'Fatias resultantes no caso-base'
    rfr = findrow(ws, "Fatias resultantes")
    # 3 linhas abaixo do título: Tigre, Corr, Amanco (col D = depois)
    chk("Tigre saneamento base (depois)", ws.cell(rfr + 2, 4).value, 0.2355, 0.002)
    chk("Corr Plastik base (depois)", ws.cell(rfr + 3, 4).value, 0.0935, 0.002)
    chk("Amanco base (inalterada)", ws.cell(rfr + 4, 4).value, 0.118, 0.001)
    # otimizacao
    ro = findrow(ws, "Receita máxima")
    chk("receita saneamento máxima [R$ mi]", ws.cell(ro, 6).value, 713.0, 1.5)
    # base (-11%, 50%) na tabela de otimizacao = linha do corte 0,11
    rb = None
    for r in range(findrow(ws, "Melhor combinação"), ro):
        if ws.cell(r, 2).value == 0.11:
            rb = r; break
    chk("receita saneamento base (−11%, 50%)", ws.cell(rb, 6).value, 582.3, 1.5)
    errs = sum(1 for row in ws.iter_rows() for c in row
               if isinstance(c.value, str) and c.value.startswith("#"))
    chk("erros de fórmula", errs, 0, 0)
    print(f"\n{'0 falha.' if not falhas else str(len(falhas))+' FALHA(S): '+', '.join(falhas)}")
    sys.exit(1 if falhas else 0)

if __name__ == "__main__":
    main()
