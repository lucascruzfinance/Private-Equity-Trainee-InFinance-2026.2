"""P1 (Fase 29) - extrai as planilhas consolidadas por UF do SINISA (indicadores e informacoes)
para CSV longo: ano, modulo, arquivo, uf, codigo, nome, unidade, valor. So leitura dos arquivos-fonte."""
import csv, glob, sys
from pathlib import Path
import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ as ROOT  # noqa: E402

BASE = ROOT / "05_analises_e_teses/teses/saneamento_sul_sudeste"
FONTES = BASE / "fontes"
OUT = BASE / "dados" / "sinisa_uf_longo.csv"
MACRO = {"Brasil": "BR", "Norte": "REG_N", "Nordeste": "REG_NE", "Sudeste": "REG_SE", "Sul": "REG_S", "Centro-Oeste": "REG_CO"}


def le(f, ano, modulo):
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    # acha a linha dos codigos (celula 'Sigla' na coluna B e codigos alfanumericos)
    icod = next(i for i, r in enumerate(rows) if r and len(r) > 2 and r[1] == "Sigla"
                and isinstance(r[2], str) and r[2][:3].isalpha() and r[2][3:].isdigit())
    nomes, unid, cods = rows[icod - 2], rows[icod - 1], rows[icod]
    out = []
    for r in rows[icod + 1:]:
        if not r or not r[1]:
            continue
        for j in range(2, len(cods)):
            if cods[j] is None:
                continue
            uf = MACRO.get(str(r[0]).strip(), r[1])  # 'SE' e Sergipe e Sudeste: desambigua pelo nome
            out.append([ano, modulo, Path(f).name, uf, cods[j], nomes[j], unid[j], r[j]])
    return out


def main():
    alvo = [
        (2024, "agua", "sinisa_ref2024/agua/**/*UF_MR_BR*.xlsx"),
        (2024, "esgoto", "sinisa_ref2024/esgoto/**/*UF_MR_BR*.xlsx"),
        (2023, "esgoto", "sinisa_ref2023/esgoto/**/*UF_Macrorregiao_Brasil*.xlsx"),
        (2023, "agua", "sinisa_ref2023/agua/**/*UF_Macrorregiao_Brasil*.xlsx"),
    ]
    linhas = []
    for ano, mod, pat in alvo:
        for f in sorted(glob.glob(str(FONTES / pat), recursive=True)):
            linhas += le(f, ano, mod)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["ano", "modulo", "arquivo", "uf", "codigo", "nome", "unidade", "valor"])
        w.writerows(linhas)
    print(OUT, len(linhas))


if __name__ == "__main__":
    main()
