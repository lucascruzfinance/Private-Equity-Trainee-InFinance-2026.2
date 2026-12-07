"""P2 (Fase 29) - base municipal do SINISA 2024 (ano de referencia 2024) para as sete UFs: quem presta agua e esgoto em cada
municipio (natureza juridica, prestador, instrumento, inicio e fim do contrato), atendimento e investimento.
Saida: dados/p2_municipios_prestadores.csv (uma linha por municipio). So leitura dos arquivos-fonte."""
import csv, glob, sys
from pathlib import Path
import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

B = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste"
F = B / "fontes/sinisa_ref2024"
UFS = {"SP", "RJ", "MG", "ES", "PR", "SC", "RS"}


def le_base(padrao):
    arqs = glob.glob(str(F / padrao), recursive=True)
    assert len(arqs) == 1, (padrao, arqs)
    wb = openpyxl.load_workbook(arqs[0], read_only=True, data_only=True)
    rows = wb.worksheets[0].iter_rows(values_only=True)
    cods = None
    nomes = None
    out = []
    for r in rows:
        if cods is None:
            if r and r[0] == "cod_IBGE":
                cods = [str(c) if c is not None else "" for c in r]
            elif r and r[0] == "Codigo do IBGE":
                nomes = r
            continue
        if not r or r[0] is None:
            continue
        d = dict(zip(cods, r))
        if d.get("UF") in UFS:
            out.append(d)
    return out, dict(zip(cods, nomes or []))


def num(v):
    if v is None:
        return None
    try:
        return float(str(v).replace(".", "").replace(",", ".")) if isinstance(v, str) else float(v)
    except ValueError:
        return None


def main():
    ag_adm, nomes_ag = le_base("agua/**/*Base Municipal/*Administrativa*.xlsx")
    ag_ind, _ = le_base("agua/**/*Base Municipal/*Indicadores*.xlsx")
    es_adm, nomes_es = le_base("esgoto/*Base Municipal/*Administrativa*.xlsx")
    es_ind, _ = le_base("esgoto/*Base Municipal/*Indicadores*.xlsx")
    for nome, base in (("agua_adm", nomes_ag), ("esgoto_adm", nomes_es)):
        inv = {k: v for k, v in base.items() if k.startswith("GF") and v and "nvestimento" in str(v)}
        print(nome, "colunas de investimento:", {k: str(v)[:70] for k, v in list(inv.items())[:30]})
    idx = lambda L: {str(d["cod_IBGE"]): d for d in L}  # noqa: E731
    A, AI, E, EI = idx(ag_adm), idx(ag_ind), idx(es_adm), idx(es_ind)
    linhas = []
    for cod in sorted(set(A) | set(E)):
        a, ai, e, ei = A.get(cod, {}), AI.get(cod, {}), E.get(cod, {}), EI.get(cod, {})
        base = a or e
        linhas.append({
            "cod_ibge": cod, "municipio": base.get("Município"), "uf": base.get("UF"), "rm": base.get("RM / RIDE") or base.get("RM/RIDE"),
            "pop_total": num(a.get("DFE0001") or e.get("DFE0001")),
            "agua_natureza": a.get("CAD0002"), "agua_abrangencia": a.get("CAD0003"), "agua_prestador": a.get("CAD0005"),
            "agua_sigla": a.get("CAD0006"), "agua_forma": a.get("CAD2002"), "agua_instrumento": a.get("CAD2004"),
            "agua_inicio": a.get("CAD2005"), "agua_termino": a.get("CAD2006"),
            "esg_natureza": e.get("CAD0002"), "esg_abrangencia": e.get("CAD0003"), "esg_prestador": e.get("CAD0005"),
            "esg_sigla": e.get("CAD0006"), "esg_forma": e.get("CAD2002"), "esg_instrumento": e.get("CAD2004"),
            "esg_inicio": e.get("CAD2005"), "esg_termino": e.get("CAD2006"),
            "IAG0001": num(ai.get("IAG0001")), "IAG2013": num(ai.get("IAG2013")),
            "IES0001": num(ei.get("IES0001")), "IES0004": num(ei.get("IES0004")), "IES0007": num(ei.get("IES0007")),
            # agua (R$/ano): prestador e Estado; componentes do prestador
            "inv_agua_prestador": num(a.get("GFI2024")), "inv_agua_estado": num(a.get("GFI2036")),
            "inv_agua_proprio": num(a.get("GFI2021")), "inv_agua_oneroso": num(a.get("GFI2022")), "inv_agua_nao_oneroso": num(a.get("GFI2023")),
            "inv_agua_repos_captacao_trat": num(a.get("GFI2025")), "inv_agua_ampl_captacao_trat": num(a.get("GFI2026")),
            "inv_agua_captacao_trat": num(a.get("GFI2027")), "inv_agua_repos_distrib": num(a.get("GFI2028")),
            "inv_agua_ampl_distrib": num(a.get("GFI2029")), "inv_agua_distrib": num(a.get("GFI2030")), "inv_agua_outros": num(a.get("GFI2031")),
            # esgoto (R$/ano)
            "inv_esg_prestador": num(e.get("GFI2124")), "inv_esg_estado": num(e.get("GFI2136")),
            "inv_esg_proprio": num(e.get("GFI2121")), "inv_esg_oneroso": num(e.get("GFI2122")), "inv_esg_nao_oneroso": num(e.get("GFI2123")),
            "inv_esg_repos_coleta": num(e.get("GFI2125")), "inv_esg_ampl_coleta": num(e.get("GFI2126")),
            "inv_esg_coleta_transporte": num(e.get("GFI2127")), "inv_esg_repos_trat": num(e.get("GFI2128")),
            "inv_esg_ampl_trat": num(e.get("GFI2129")), "inv_esg_trat": num(e.get("GFI2130")), "inv_esg_outros": num(e.get("GFI2131")),
        })
    out = B / "dados" / "p2_municipios_prestadores.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    print(out, len(linhas))


if __name__ == "__main__":
    main()
