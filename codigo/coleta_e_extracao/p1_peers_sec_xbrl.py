"""P1 (Fase 12) — puxa dados anuais de 10-K de peers listados na SEC via XBRL companyfacts.

Fonte: SEC EDGAR, https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json (filings 10-K; confiabilidade ALTA).
Peers: Advanced Drainage Systems (ADS, tubos plásticos corrugados, EUA; ano fiscal termina em 31/mar) e
Atkore (eletroduto de PVC/aço, EUA; ano fiscal termina em set). Acesso: 02/10/2026.
Saída: 01_entregas/entrega_3/guidance/dados/peers_sec_xbrl.csv (US$ mil, como reportado; um valor por conceito × ano fiscal).
Regra: usa só fatos com form == '10-K' e fp == 'FY'; para itens de fluxo pega o período de ~12 meses;
se houver reapresentação, fica o valor do 10-K mais recente (filed mais tarde).
"""
import csv, json, os, urllib.request
from datetime import date

UA = {'User-Agent': __import__('os').environ.get('SEC_USER_AGENT', 'academic-research-script contato@exemplo.com')}
PEERS = {'ADS': '0001604028', 'Atkore': '0001666138'}
CONCEITOS = {
    'receita': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet'],
    'cpv': ['CostOfGoodsAndServicesSold', 'CostOfRevenue', 'CostOfGoodsSold'],  # ADS não reporta: cpv = receita − lucro bruto
    'lucro_bruto': ['GrossProfit'],
    'lucro_operacional': ['OperatingIncomeLoss'],
    'lucro_liquido': ['NetIncomeLoss'],
    'da': ['DepreciationDepletionAndAmortization', 'DepreciationAndAmortization'],
    'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'],
    'ocf': ['NetCashProvidedByUsedInOperatingActivities'],
    'juros': ['InterestExpense', 'InterestExpenseNonoperating'],
    'ir': ['IncomeTaxExpenseBenefit'],
    'recebiveis': ['ReceivablesNetCurrent', 'AccountsReceivableNetCurrent'],
    'estoques': ['InventoryNet'],
    'fornecedores': ['AccountsPayableCurrent'],
    'caixa': ['CashAndCashEquivalentsAtCarryingValue'],
    'divida_lp': ['LongTermDebtNoncurrent', 'LongTermDebt'],
    'divida_cp': ['LongTermDebtCurrent', 'DebtCurrent'],
    'pl': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'],
    'ativo': ['Assets'],
}
FLUXO = {'receita', 'cpv', 'lucro_bruto', 'lucro_operacional', 'lucro_liquido', 'da', 'capex', 'ocf', 'juros', 'ir'}


def anual(facts, conceitos, fluxo):
    """Une os conceitos na ordem de preferência: o primeiro que tiver o ano vale; os seguintes só preenchem anos vazios."""
    out = {}
    for c in conceitos:
        achados = {}
        if c not in facts:
            continue
        for unit, vals in facts[c]['units'].items():
            if unit != 'USD':
                continue
            for v in vals:
                if v.get('form') != '10-K' or v.get('fp') != 'FY':
                    continue
                if fluxo:
                    ini, fim = date.fromisoformat(v['start']), date.fromisoformat(v['end'])
                    if not 350 <= (fim - ini).days <= 380:
                        continue
                fim = v['end']
                if fim not in achados or v['filed'] > achados[fim][1]:
                    achados[fim] = (v['val'], v['filed'], c)
        for fim, tupla in achados.items():
            out.setdefault(fim, tupla)
    return out


def main():
    base = os.path.join(os.path.dirname(__file__), '..', 'dados')
    linhas = []
    for nome, cik in PEERS.items():
        req = urllib.request.Request(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json', headers=UA)
        facts = json.load(urllib.request.urlopen(req, timeout=60))['facts']['us-gaap']
        for chave, conceitos in CONCEITOS.items():
            for fim, (val, filed, c) in sorted(anual(facts, conceitos, chave in FLUXO).items()):
                if fim >= '2020-06-30':
                    linhas.append([nome, chave, fim, val / 1000, c, filed])
    with open(os.path.join(base, 'peers_sec_xbrl.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['peer', 'item', 'fim_periodo', 'usd_mil', 'conceito_xbrl', 'filed'])
        w.writerows(linhas)
    print(len(linhas), 'linhas')


if __name__ == '__main__':
    main()
