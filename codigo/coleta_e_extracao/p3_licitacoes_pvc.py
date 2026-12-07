"""P3 (Fase 12) — preço do tubo de PVC em compras públicas, por marca: "infraestrutura/governo compra mais barato?" (F1.6).

Fonte: Compras.gov.br — Dados Abertos, módulo Pesquisa de Preço (API pública, sem login):
  https://dadosabertos.compras.gov.br/modulo-pesquisa-preco/1_consultarMaterial?tipo=codigoItemCatalogo&codigo=...
Cada registro é um item de compra homologado (preço unitário, quantidade, unidade de fornecimento, órgão, UF, MARCA
do fornecedor vencedor). Confiabilidade ALTA (registro oficial de compra); a marca é declarada pelo licitante.
Itens do catálogo CATMAT (PDM 659 "TUBO PVC SOLDÁVEL", marrom, DN 25 mm, 6 m): 396865, 249991, 214731, 255878, 240480.
Recorte: compras com data de 01/01/2025 em diante. Normalização: preço por TUBO DE 6 m — unidade "M"/metro × 6;
"UN"/"TUBO"/"BR"/"PC" com capacidade 0 ou 6 = 1 tubo; outras unidades ficam fora (registradas como descartadas).
Saídas: 01_entregas/entrega_3/guidance/dados/licitacoes_tubo25.csv (registros) e um resumo por marca no terminal.
Uso: python p3_licitacoes_pvc.py
"""
import csv
import json
import os
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "PEP InFinance research (estudo academico)"}
ITENS = [396865, 249991, 214731, 255878, 240480]
DESDE = "2025-01-01"
BASE = os.path.join(str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists())), "01_entregas", "entrega_3", "guidance", "dados")
MARCAS = {"TIGRE": "Tigre", "AMANCO": "Amanco Wavin", "WAVIN": "Amanco Wavin", "KRONA": "Krona", "FORTLEV": "Fortlev",
          "PLASTILIT": "Plastilit", "CORR PLASTIK": "Corr Plastik", "CORRPLASTIK": "Corr Plastik", "TUBOZAN": "Tubozan",
          "MULTILIT": "Multilit", "PLASTUBOS": "Plastubos", "ASPERBRAS": "Asperbras", "FORTI": "Fortlev"}


def get(**q):
    url = "https://dadosabertos.compras.gov.br/modulo-pesquisa-preco/1_consultarMaterial?" + urllib.parse.urlencode(q)
    for tent in range(3):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read())
        except Exception:
            time.sleep(3 * (tent + 1))
    return {"resultado": [], "totalPaginas": 0}


def marca(m):
    m = (m or "").upper().strip()
    for k, v in MARCAS.items():
        if k in m:
            return v
    return "Outras / não declarada"


def por_tubo(r):
    sig = (r.get("siglaUnidadeFornecimento") or "").upper()
    cap = r.get("capacidadeUnidadeFornecimento") or 0
    p = r.get("precoUnitario")
    if p is None or p <= 0:
        return None
    if sig in ("M", "MT", "MET", "METRO"):
        return p * 6
    if sig in ("UN", "UND", "UNID", "TUBO", "TBO", "BR", "BARRA", "PC", "PÇ", "PEÇA") and cap in (0, 0.0, 6, 6.0, 1, 1.0):
        return p
    return None


def main():
    linhas, descartes = [], 0
    for item in ITENS:
        pg, tot = 1, 1
        while pg <= tot:
            r = get(pagina=pg, tamanhoPagina=500, tipo="codigoItemCatalogo", codigo=str(item))
            tot = r.get("totalPaginas") or 0
            for x in r.get("resultado", []):
                if (x.get("dataCompra") or "") < DESDE:
                    continue
                pt = por_tubo(x)
                if pt is None:
                    descartes += 1
                    continue
                linhas.append([item, x.get("dataCompra"), x.get("estado"), x.get("esfera"), x.get("nomeOrgao"), x.get("quantidade"),
                               x.get("siglaUnidadeFornecimento"), x.get("precoUnitario"), round(pt, 2), (x.get("marca") or "").strip(),
                               marca(x.get("marca")), x.get("nomeFornecedor")])
            pg += 1
            time.sleep(0.5)
    with open(os.path.join(BASE, "licitacoes_tubo25.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["catmat", "data_compra", "uf", "esfera", "orgao", "quantidade", "unidade", "preco_unitario",
                    "preco_por_tubo_6m", "marca_declarada", "marca_normalizada", "fornecedor"])
        w.writerows(linhas)
    from statistics import median
    por = {}
    for l in linhas:
        por.setdefault(l[10], []).append(l[8])
    print(f"{len(linhas)} registros desde {DESDE}; {descartes} descartados por unidade")
    for k, v in sorted(por.items(), key=lambda kv: -len(kv[1])):
        print(f"{k:24s} n={len(v):4d} mediana R$ {median(v):7.2f}")


if __name__ == "__main__":
    main()
