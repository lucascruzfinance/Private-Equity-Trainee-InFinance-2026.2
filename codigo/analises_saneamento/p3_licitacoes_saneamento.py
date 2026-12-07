"""P3 (Fase 29) - quem vence as compras publicas de tubo de saneamento e a que preco.

Fonte: Compras.gov.br, Dados Abertos, modulo Pesquisa de Preco (API publica, sem login), endpoint 1_consultarMaterial por
codigo CATMAT. Cada registro e um item de compra homologado (preco unitario, quantidade, unidade, orgao, esfera, UF, MARCA declarada
pelo fornecedor vencedor). Cobertura: orgaos que compram pelo Compras.gov.br (federais, parte de estados e municipios e estatais que
aderiram); Sabesp, Copasa, Sanepar, Casan e Cesan usam portais proprios e NAO aparecem aqui (vies declarado no P3 §2).
Itens (CATMAT, descricao no catalogo): DEFoFo, PBA, coletor de esgoto, PEAD corrugado, PEAD de agua, ferro ductil.
Normalizacao: preco por metro (R$/m) = preco ÷ comprimento do tubo quando a unidade e tubo/barra/peca; 'M' = ja por metro.
Saida: dados/licitacoes_saneamento_sse.csv. Uso: python -I p3_licitacoes_saneamento.py"""
import csv, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

OUT = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados/licitacoes_saneamento_sse.csv"
UA = {"User-Agent": "PEP InFinance research (estudo academico)"}
DESDE = "2023-01-01"
# codigo: (familia, DN mm, comprimento padrao m)
ITENS = {
    274241: ("DEFoFo", 100, 6), 302187: ("DEFoFo", 150, 6), 274242: ("DEFoFo", 150, 6), 302188: ("DEFoFo", 200, 6),
    274244: ("DEFoFo", 200, 6), 302189: ("DEFoFo", 250, 6), 274240: ("DEFoFo", 250, 6), 274243: ("DEFoFo", 300, 6),
    302155: ("PBA", 50, 6), 302156: ("PBA", 75, 6), 392305: ("PBA", 75, 6), 302157: ("PBA", 100, 6),
    432117: ("Coletor esgoto PVC", 150, 6), 299424: ("Coletor esgoto PVC", 200, 6), 261042: ("Coletor esgoto PVC", 250, 6),
    261043: ("Coletor esgoto PVC", 300, 6), 600914: ("Coletor esgoto PVC", 350, 6), 462191: ("Coletor esgoto PVC", 400, 6),
    600854: ("Coletor esgoto PVC", 600, 6), 323203: ("Coletor esgoto PVC", 150, 6),
    626503: ("PEAD corrugado", 150, 6), 626506: ("PEAD corrugado", 250, 6), 626505: ("PEAD corrugado", 300, 6),
    626504: ("PEAD corrugado", 400, 6),
    444024: ("PEAD água", 110, 12), 444031: ("PEAD água", 160, 12), 444034: ("PEAD água", 200, 12), 444036: ("PEAD água", 250, 12),
    637113: ("PEAD água", 110, 12), 633015: ("PEAD água", 450, 12),
    638501: ("Ferro dúctil", 150, 6),
}
MARCAS = [("TIGRE", "Tigre"), ("AMANCO", "Amanco Wavin"), ("WAVIN", "Amanco Wavin"), ("MEXICHEM", "Amanco Wavin"),
          ("KRONA", "Krona"), ("FORTLEV", "Fortlev"), ("CORR PLASTIK", "Corr Plastik"), ("CORRPLASTIK", "Corr Plastik"),
          ("CORR PLÁSTIK", "Corr Plastik"), ("CORPLAST", "Corplástica"), ("PLASTILIT", "Plastilit"), ("MULTILIT", "Multilit"),
          ("ASPERBRAS", "Asperbras"), ("TUBOZAN", "Tubozan"), ("PLASTUBOS", "Plastubos"), ("SAINT", "Saint-Gobain PAM"),
          ("PAM", "Saint-Gobain PAM"), ("KANAFLEX", "Kanaflex"), ("TUPER", "Tuper"), ("POLIERG", "Polierg"),
          ("INPLASUL", "Inplasul"), ("PROVINIL", "Provinil"), ("VIQUA", "Viqua"), ("RAMFORT", "Ramfort"), ("TIGRE-ADS", "Tigre-ADS"),
          ("ADS", "Tigre-ADS"), ("INDUSPAR", "Induspar"), ("ACQUAPLAST", "Acquaplast"), ("PLASTIFLEX", "Plastiflex")]


def get(**q):
    url = "https://dadosabertos.compras.gov.br/modulo-pesquisa-preco/1_consultarMaterial?" + urllib.parse.urlencode(q)
    for tent in range(4):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read())
        except Exception:
            time.sleep(4 * (tent + 1))
    return {"resultado": [], "totalPaginas": 0}


def marca(m):
    m = (m or "").upper()
    for k, v in MARCAS:
        if re.search(r"\b" + re.escape(k) + r"\b", m):
            return v
    return "Outras / não declarada"


def por_metro(r, comp):
    sig = (r.get("siglaUnidadeFornecimento") or "").upper().strip()
    cap = r.get("capacidadeUnidadeFornecimento") or 0
    p = r.get("precoUnitario")
    if p is None or p <= 0:
        return None
    if sig in ("M", "MT", "MET", "METRO", "ML"):
        return p
    if sig in ("UN", "UND", "UNID", "TUBO", "TBO", "BR", "BARRA", "PC", "PÇ", "PEÇA", "VARA"):
        if cap in (0, 0.0, 1, 1.0):
            return p / comp
        if cap in (6, 6.0, 12, 12.0, 3, 3.0):
            return p / cap
    return None


def main():
    linhas, desc = [], 0
    for item, (fam, dn, comp) in ITENS.items():
        pg, tot, n0 = 1, 1, len(linhas)
        while pg <= tot:
            r = get(pagina=pg, tamanhoPagina=500, tipo="codigoItemCatalogo", codigo=str(item), dataCompraInicio=DESDE)
            tot = r.get("totalPaginas") or 0
            for x in r.get("resultado", []):
                if (x.get("dataCompra") or "") < DESDE:
                    continue
                pm = por_metro(x, comp)
                if pm is None:
                    desc += 1
                    continue
                linhas.append({"catmat": item, "familia": fam, "dn_mm": dn, "data_compra": x.get("dataCompra"), "uf": x.get("estado"),
                               "esfera": x.get("esfera"), "orgao": x.get("nomeOrgao"), "uasg": x.get("codigoUasg"),
                               "quantidade": x.get("quantidade"), "unidade": x.get("siglaUnidadeFornecimento"),
                               "preco_unitario": x.get("precoUnitario"), "preco_por_metro": round(pm, 2),
                               "valor_total_est": round((x.get("quantidade") or 0) * (x.get("precoUnitario") or 0), 2),
                               "marca_declarada": (x.get("marca") or "").strip(), "marca": marca(x.get("marca")),
                               "fornecedor": x.get("nomeFornecedor")})
            pg += 1
            time.sleep(0.4)
        print(item, fam, dn, len(linhas) - n0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    print(OUT, len(linhas), "registros;", desc, "descartados por unidade")


if __name__ == "__main__":
    main()
