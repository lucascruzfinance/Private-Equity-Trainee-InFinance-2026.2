"""P1 (Fase 12) — lista de ligação: estabelecimentos (matriz e filiais) das pessoas jurídicas da Tigre no Brasil.

Fonte: Cadastro Nacional da Pessoa Jurídica (dados abertos da Receita Federal), lido pela BrasilAPI
(https://brasilapi.com.br/api/cnpj/v1/{cnpj}); se ela falhar, pelo espelho minhareceita.org. Confiabilidade ALTA
para endereço, CNAE e situação; o telefone é o declarado à Receita (pode estar desatualizado — confirmar na ligação).

Método: o CNPJ tem 8 dígitos de raiz + 4 de ordem (0001 = matriz) + 2 dígitos verificadores. Para cada raiz, o script
gera as ordens 0001, 0002, … calcula os dígitos verificadores (módulo 11) e consulta cada número. Para depois de
PARADA ordens seguidas sem resposta além da maior encontrada. Ritmo: 1 consulta a cada ~1,2 s.
Raízes: 08.862.530 = Tigre Materiais e Soluções para Construção Ltda. (operacional; Serasa/Econodata, acesso 02/10/2026);
84.684.455 = Tigre S.A. Participações (holding; Formulário Cadastral p.2); 33.064.262 = Tigre Ferramentas para Construção
Civil S.A. (pincéis em Castro/PR e composto em Marechal Deodoro/AL; Econodata/Serasa); 36.636.489 = Tigre Indústria e
Comércio de Compostos Plásticos Ltda. (Marechal Deodoro/AL, 2020; incorporada em fev/2025 — DFP 2025).
Atenção: CNPJ "baixado" é encerramento cadastral, não prova de fechamento físico (operações migraram entre as pessoas
jurídicas do grupo, p.ex. da holding para a Tigre Materiais em 2009–2017).
Classificação por CNAE principal: divisões 10–33 (indústria de transformação) = fábrica; 46.xx = comércio atacadista
(CD/escritório comercial); 52.xx = armazém/logística; demais = escritório/outros. É leitura do cadastro, não visita.
Saída: 01_entregas/entrega_3/guidance/dados/unidades_tigre_cnpj.csv (copiada para o kit de campo).
Uso: python p1_unidades_cnpj.py
"""
import csv
import json
import os
import time
import urllib.error
import urllib.request

RAIZES = {"08862530": "Tigre Materiais e Soluções para Construção Ltda.", "84684455": "Tigre S.A. Participações",
          "33064262": "Tigre Ferramentas para Construção Civil S.A.", "36636489": "Tigre Ind. e Com. de Compostos Plásticos Ltda."}
MAX_ORDEM = 120
PARADA = 25
UA = {"User-Agent": "PEP InFinance research (estudo academico)"}


def dv(base12):
    def digito(nums, pesos):
        s = sum(int(n) * p for n, p in zip(nums, pesos)) % 11
        return "0" if s < 2 else str(11 - s)
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = digito(base12, p1)
    d2 = digito(base12 + d1, [6] + p1)
    return base12 + d1 + d2


def consulta(cnpj):
    for url in (f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}", f"https://minhareceita.org/{cnpj}"):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except Exception:
            continue
    return "erro"


def tipo(cnae):
    """Seção C da CNAE (divisões 10–33, indústria de transformação) = fábrica; 46 = atacado; 52 = armazém."""
    c = str(cnae or "").zfill(7)
    if 10 <= int(c[:2]) <= 33:
        return "fábrica (pelo CNAE)"
    if c.startswith("46"):
        return "comércio atacadista (CD ou escritório comercial)"
    if c.startswith("52"):
        return "armazém / logística"
    return "escritório / outros"


def fmt(c):
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def main():
    base = os.path.join(str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists())), "01_entregas", "entrega_3", "guidance", "dados")
    linhas = []
    for raiz, nome in RAIZES.items():
        maior, ordem = 0, 1
        while ordem <= MAX_ORDEM and ordem - maior <= PARADA:
            cnpj = dv(raiz + f"{ordem:04d}")
            d = consulta(cnpj)
            time.sleep(1.2)
            if d == "erro":
                linhas.append([fmt(cnpj), nome, "", "", "", "", "", "", "", "", "ERRO DE CONSULTA — repetir"])
            elif d:
                maior = ordem
                tel = d.get("ddd_telefone_1") or ""
                linhas.append([
                    fmt(cnpj), d.get("razao_social"), d.get("nome_fantasia") or "",
                    f"{d.get('descricao_tipo_de_logradouro') or ''} {d.get('logradouro') or ''}, {d.get('numero') or ''} {d.get('complemento') or ''}".strip(),
                    d.get("bairro") or "", d.get("municipio"), d.get("uf"), d.get("cep") or "",
                    f"{d.get('cnae_fiscal')} — {d.get('cnae_fiscal_descricao')}", tipo(d.get("cnae_fiscal")),
                    f"{d.get('descricao_situacao_cadastral')} desde {d.get('data_situacao_cadastral')}; aberta em {d.get('data_inicio_atividade')}; tel. ({tel[:2]}) {tel[2:]}" if tel else
                    f"{d.get('descricao_situacao_cadastral')} desde {d.get('data_situacao_cadastral')}; aberta em {d.get('data_inicio_atividade')}; sem telefone no cadastro",
                ])
            ordem += 1
    cab = ["cnpj", "razao_social", "nome_fantasia", "endereco", "bairro", "municipio", "uf", "cep", "cnae_principal",
           "tipo_pelo_cnae", "situacao_abertura_telefone"]
    with open(os.path.join(base, "unidades_tigre_cnpj.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cab)
        w.writerows(linhas)
    print(len(linhas), "estabelecimentos")


if __name__ == "__main__":
    main()
