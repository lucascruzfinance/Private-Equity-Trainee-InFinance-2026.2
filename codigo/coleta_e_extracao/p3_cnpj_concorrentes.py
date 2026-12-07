"""P3 (Fase 12) — verifica no cadastro de CNPJ as fábricas de concorrentes no Norte/Nordeste citadas no levantamento do autor.

Mesmo método de p1_unidades_cnpj.py (dígito verificador + BrasilAPI/minhareceita; Receita Federal, confiabilidade ALTA).
Raízes encontradas por busca (Serasa/Econodata, acesso 02/10/2026 — só para descobrir a raiz; o dado vem da Receita):
  Krona 07.655.523 (holding) e Krona Tubos e Conexões do Nordeste 11.907.140 · Corr Plastik Nordeste 08.984.318 · Corr Plastik Tech Nordeste 56.926.634 · Fortlev 10.921.911 ·
  Mexichem Brasil (Amanco Wavin, Orbia) 58.514.928 · FlexTubos 18.056.153 · Amazônia PVC 44.579.857
Lanaplast e "Amazon PVC" de Manaus: raiz não localizada — "não verificável". A "Amazônia PVC" 44.579.857 é de MT.
Saída: 01_entregas/entrega_3/guidance/dados/concorrentes_cnpj.csv (todas as ordens encontradas) e resumo N/NE no terminal.
Uso: python p3_cnpj_concorrentes.py
"""
import csv
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p1_unidades_cnpj import consulta, dv, fmt, tipo  # noqa: E402

RAIZES = {"07655523": ("Krona (holding, Joinville)", 25), "11907140": ("Krona Nordeste", 5), "08984318": ("Corr Plastik Nordeste", 5), "56926634": ("Corr Plastik Tech Nordeste", 4),
          "10921911": ("Fortlev", 20), "58514928": ("Mexichem Brasil (Amanco Wavin)", 60), "18056153": ("FlexTubos", 4),
          "44579857": ("Amazônia PVC", 4)}
NNE = {"AC", "AL", "AM", "AP", "BA", "CE", "MA", "PA", "PB", "PE", "PI", "RN", "RO", "RR", "SE", "TO"}
SAIDA = os.path.join(str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists())), "01_entregas", "entrega_3", "guidance", "dados", "concorrentes_cnpj.csv")


def main():
    linhas = []
    for raiz, (nome, maxo) in RAIZES.items():
        vazias = 0
        for ordem in range(1, maxo + 1):
            cnpj = dv(raiz + f"{ordem:04d}")
            d = consulta(cnpj)
            time.sleep(1.2)
            if not d or d == "erro":
                vazias += 1
                if vazias > 12:
                    break
                continue
            vazias = 0
            linhas.append([nome, fmt(cnpj), d.get("razao_social"), d.get("municipio"), d.get("uf"),
                           f"{d.get('descricao_tipo_de_logradouro') or ''} {d.get('logradouro') or ''}, {d.get('numero') or ''} {d.get('complemento') or ''}".strip(),
                           f"{d.get('cnae_fiscal')} — {d.get('cnae_fiscal_descricao')}", tipo(d.get("cnae_fiscal")),
                           d.get("descricao_situacao_cadastral"), d.get("data_situacao_cadastral"), d.get("data_inicio_atividade")])
    with open(SAIDA, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["empresa", "cnpj", "razao_social", "municipio", "uf", "endereco", "cnae", "tipo_pelo_cnae", "situacao",
                    "data_situacao", "inicio_atividade"])
        w.writerows(linhas)
    print(len(linhas), "estabelecimentos")
    for l in linhas:
        if l[4] in NNE:
            print(l[0], "|", l[1], "|", l[3], l[4], "|", l[5][:60], "|", l[6][:55], "|", l[8], l[9], "| desde", l[10])


if __name__ == "__main__":
    main()
