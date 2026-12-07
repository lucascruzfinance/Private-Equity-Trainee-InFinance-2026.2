# -*- coding: utf-8 -*-
"""Monta o PDF do diagnóstico. Saída: Tigre_Diagnostico_Valuation_PEP2026.pdf"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_RIGHT
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Table, TableStyle, Image, KeepTogether, PageBreak, NextPageTemplate)
from engine import ANOS

D = json.load(open("cenarios.json", encoding="utf-8"))
SAIDA = "Tigre_Diagnostico_Valuation_PEP2026.pdf"

MAR = colors.HexColor("#1F3A5F")
CIN = colors.HexColor("#8A8F98")
TIJ = colors.HexColor("#9C3B2E")
PET = colors.HexColor("#2E6E7E")
CLARO = colors.HexColor("#F2F4F7")
LIN = colors.HexColor("#D5D9DF")

def n(v, c=1):
    s = ("{:,.%df}" % c).format(v)
    return s.replace(",", "@").replace(".", ",").replace("@", ".")
def pc(v, c=1):
    return n(100*v, c) + "%"

S = ParagraphStyle("c", fontName="Times-Roman", fontSize=9.6, leading=13.4,
                   alignment=TA_JUSTIFY, spaceAfter=5, textColor=colors.HexColor("#1a1a1a"))
SB = ParagraphStyle("b", parent=S, fontName="Times-Bold")
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=14.5, leading=17, textColor=MAR,
                    spaceBefore=10, spaceAfter=9, keepWithNext=1)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=10.6, leading=13, textColor=MAR,
                    spaceBefore=11, spaceAfter=5, keepWithNext=1)
H3 = ParagraphStyle("h3", fontName="Helvetica-BoldOblique", fontSize=9.4, leading=12,
                    textColor=PET, spaceBefore=8, spaceAfter=3, keepWithNext=1)
CAP = ParagraphStyle("cap", fontName="Helvetica", fontSize=7.2, leading=9.2, textColor=CIN,
                     spaceBefore=2, spaceAfter=9)
TD = ParagraphStyle("td", fontName="Helvetica", fontSize=7.1, leading=8.8)
TDb = ParagraphStyle("tdb", parent=TD, fontName="Helvetica-Bold")
TDr = ParagraphStyle("tdr", parent=TD, alignment=TA_RIGHT)
TH = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=7.1, leading=8.8,
                    textColor=colors.white)
BOX = ParagraphStyle("box", parent=S, fontSize=9.2, leading=12.6, spaceAfter=0)

ELS = []
def p(t, st=S): ELS.append(Paragraph(t, st))
def sp(h=5): ELS.append(Spacer(1, h))
def fig(nome, cap, larg=15.2):
    f = "fig/%s.png" % nome
    from PIL import Image as PI
    w, h = PI.open(f).size
    ELS.append(Image(f, width=larg*cm, height=larg*cm*h/w))
    ELS.append(Paragraph(cap, CAP))

def tabela(dados, larguras, cab=True, estilo=None, fundo=None):
    t = Table(dados, colWidths=[w*cm for w in larguras], repeatRows=1 if cab else 0)
    cmds = [("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, -1), .35, LIN),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if cab:
        cmds += [("BACKGROUND", (0, 0), (-1, 0), MAR),
                 ("LINEBELOW", (0, 0), (-1, 0), .8, MAR)]
    if fundo:
        for r in fundo: cmds.append(("BACKGROUND", (0, r), (-1, r), CLARO))
    if estilo: cmds += estilo
    t.setStyle(TableStyle(cmds))
    ELS.append(t)
    return t

def caixa(titulo, texto, cor=MAR):
    t = Table([[Paragraph("<b>%s</b>&nbsp;&nbsp;%s" % (titulo, texto), BOX)]],
              colWidths=[16.6*cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CLARO),
                           ("LINEBEFORE", (0, 0), (0, -1), 2.4, cor),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    ELS.append(t); sp(7)

# =================== CAPA ===================
cp = ParagraphStyle("cp", fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=MAR,
                    spaceAfter=6)
cs = ParagraphStyle("cs", fontName="Helvetica", fontSize=11.5, leading=15,
                    textColor=colors.HexColor("#444444"), spaceAfter=4)
ELS.append(Spacer(1, 3.6*cm))
p("Diagnóstico do modelo de valuation", cp)
p("Tigre S.A. Participações", cp)
sp(8)
p("Onde o modelo erra, quanto isso vale em enterprise value é o que mudar na planilha", cs)
sp(16)
p("PEP InFinance 2026.2 &nbsp;|&nbsp; Guilherme Len, Lucas Cruz, Ricardo Castro &nbsp;|&nbsp; "
  "gerente Thiago Nogueira", cs)
p("Data-base do valuation: 31/12/2025 &nbsp;|&nbsp; Documento de 31/10/2026 &nbsp;|&nbsp; "
  "Entrega final: 17/11/2026", cs)
sp(18)
caixa("Status.", "Rascunho técnico, não aprovado para circulação externa. Todas as células citadas "
      "foram reverificadas contra o arquivo <i>Excel da Tigre.xlsx</i> (25 abas) com openpyxl, "
      "fórmulas e valores em cache. O motor do Apêndice B reproduz o DCF Ex-InFinance em "
      "R$ 2.520.080 mil contra R$ 2.520.095 do arquivo, diferença de 0,0006%, vinda do arredondamento "
      "das receitas regionais. Números marcados [EST-DIAG] são estimativas do motor, não fatos. "
      "Números da DFP, do ITR e da Braskem vieram do grupo e <b>não foram verificados na fonte</b>: "
      "estao marcados [OBS-GRUPO].")
caixa("Regra de método.", "Nenhuma premissa deste relatório foi escolhida para chegar a um "
      "enterprise value alvo. O EV sobe porque o custo deixa de ser indexado a inflação e porque o "
      "custo de capital passa a ser calculado por um método defensável. Onde a correção derruba o "
      "valor, ela esta registrada do mesmo jeito.", TIJ)
ELS.append(PageBreak())

# =================== 1. SUMARIO EXECUTIVO ===================
p("1. Sumário executivo", H1)
casc = D["cascata"]
ev0, evf = casc[0]["ev"], casc[-1]["ev"]
p("O enterprise value do modelo não é R$ 2,59 bi: nenhuma célula do arquivo dá esse número. "
  "O <b>DCF Ex-InFinance</b> da <b>R$ %s bi</b> (célula D45) e o <b>DCF InFinance</b> da "
  "<b>R$ %s bi</b> (D44). A base certa para o preço de entrada é o Ex-InFinance, porque o preço "
  "não pode embutir o valor que o próprio fundo vai criar; o valor da tese é a diferença entre os dois."
  % (n(ev0, 2), n(3.450, 2)))
p("Corrigindo o que está tecnicamente errado, sem escolher nenhum número-alvo, o EV vai de "
  "<b>R$ %s bi para R$ %s bi</b>. Dos %s bi de diferença, apenas <b>R$ %s bi</b> vem de premissa de "
  "crescimento. O resto é estrutura de custo e custo de capital." %
  (n(ev0, 2), n(evf, 2), n(evf-ev0, 2), n(casc[2]["ev"]-casc[1]["ev"], 2)))
sp(3)
caixa("O erro que mais pesa.", "Nos dois cenários, <b>I26:R26</b> projeta o COGS como "
      "<font face='Courier'>=H26*(1+Macro!I11)</font>: o custo cresce com o IPCA, não com volume nem "
      "com resina. Como a receita de 2026 cai 2,19% e o custo sobe 5,1%, a margem EBITDA desaba de "
      "16,6% para 9,8% e nunca recupera. Pior: o COGS fica <b>idêntico em reais nos dois cenários</b>, "
      "então cada real de receita da tese vira quase um real de EBITDA, e o valor da tese no modelo "
      "está inflado.", TIJ)
p("A régua externa é a transação da Advent: R$ 1,35 bi por 25%% em 18/02/2022, 100%% primário, "
  "enterprise value implícito de R$ 5,28 bi sobre o EBITDA de 2021 de R$ 1,00 bi, ou "
  "<b>5,3x</b> [OBS-GRUPO]. O EBITDA de 2025 é R$ 818 mi, 18%% menor. Os mesmos 5,3x dão "
  "<b>R$ 4,34 bi</b>. O DCF corrigido chega a R$ %s bi, ou 5,6x o EBITDA de 2025 e 5,2x o dos doze "
  "meses até jun/26. Esta na régua." % n(evf, 2))
sp(4)
p("Os cinco números que o grupo precisa levar para a banca", H3)
res = [["Número", "Hoje", "Corrigido", "De onde vem"],
       ["Enterprise value", "R$ %s bi" % n(ev0, 2), "R$ %s bi" % n(evf, 2),
        "correção de custo, drivers, prêmio, Kd, Rf, pesos e data-base"],
       ["Margem EBITDA de 2030", pc(D["base_anos"]["2030"]["mebitda"]),
        pc(D["resina_anos"]["2030"]["mebitda"]), "custo variável segue a resina, não o IPCA"],
       ["WACC", "14,8%", pc(D["wacc_recomendado"]["wacc"]),
        "Rf spot, prêmio aditivo de 2 p.p., Kd na curva, D/V alvo de 30%"],
       ["EV/EBITDA implícito", "3,1x", "%sx" % n(evf/0.818439, 1),
        "sobre o EBITDA de 2025; a Advent pagou 5,3x"],
       ["Valor da tese Brasil", "+R$ 0,93 bi", "-R$ %s bi" % n(D["ev_so_brasil"]-D["ev_sem_tese"], 2).replace("-", ""),
        "o corte de preço de 6% tem de persistir enquanto o share persistir"]]
tabela([[Paragraph(c, TH) for c in res[0]]] + [[Paragraph(c, TD) for c in r] for r in res[1:]],
       [3.6, 2.1, 2.3, 8.6], fundo=[5])
sp(8)
p("O que mais surpreende", H3)
p("<b>A tese Brasil, como esta modelada, destroi valor.</b> O corte de preço de 6% só e cobrado em "
  "2026 (células D50 e D60 do <i>Build Up Brasil InFinance</i>), mas o share continua elevado até "
  "2035. Isso é ganho permanente com custo de um ano. Cobrando o corte enquanto o share dura, e com "
  "a margem de contribuição real, o incremento de EBITDA e <b>negativo em todos os anos</b>, mesmo "
  "sem nenhum desconto sobre o caso Índia. O valor que o fundo cria vem dos EUA e da América do Sul, "
  "não do corte de preço no Brasil.")
p("<b>As teses dos EUA e da América do Sul não estao no valuation.</b> As linhas I22:R22 e I23:R23 do "
  "<i>Modelo InFinance</i> apontam para <i>Build Up EUA</i> e <i>Build Up LATAM</i>, os mesmos do "
  "cenário sem o fundo. A aba <i>Build Up EUA InFinance</i> existe, está calculada e está órfã.")
ELS.append(PageBreak())

# =================== 2. ERROS ===================
p("2. Os erros, por impacto em enterprise value", H1)
p("Impactos medidos no motor do Apêndice B, um de cada vez, sobre o DCF Ex-InFinance, salvo onde "
  "indicado. <font color='#9C3B2E'><b>Erro</b></font> se conserta sem discussão; "
  "<font color='#2E6E7E'><b>Premissa</b></font> se defende na banca.")
sp(4)
E = lambda: "<font color='#9C3B2E'><b>Erro</b></font>"
P_ = lambda: "<font color='#2E6E7E'><b>Premissa</b></font>"
cst = D["custo"]; drv = D["drivers"]
linhas = [
 ["A1", "Modelo Ex e InFinance<br/>I26:R26", "COGS = ano anterior x (1+IPCA)",
  "custo variável segue a resina e o volume; só a parte semifixa anda com o IPCA",
  "+%s bi voltando a %% da receita de 2025;<br/>+%s bi na arquitetura do cap. 3" % (n(cst["pct2025"]-cst["ipca"], 2), n(cst["resina"]-cst["ipca"], 2)), E()],
 ["A3", "WACC!D34", "prêmio de empresa fechada de 30% <b>multiplicando</b> o Ke (13,9% para 18,1%)",
  "prêmio aditivo de 2 p.p. como prêmio de tamanho", "+%s bi" % n(.48, 2), E()],
 ["A5", "Modelo InFinance<br/>I22:R22 e I23:R23", "EUA e LATAM ligados nas abas do cenário sem o fundo",
  "ligar em <i>Build Up EUA InFinance</i> e em <i>LATAM Contas</i>",
  "+%s bi de EV com as duas teses" % n(D["ev_so_eua_latam"]-D["ev_sem_tese"], 2), E()],
 ["A4", "Build Up Brasil InFinance<br/>D50 e D60", "o corte de 6% só entra em 2026; o share fica alto até 2035",
  "o corte persiste enquanto o share persistir", "-%s bi: a tese passa a destruir valor" % n(abs(D["ev_so_brasil"]-D["ev_sem_tese"]), 2), E()],
 ["A6", "WACC!D24", "Rf = Treasury <b>projetado</b> de 2026 (5,40%)",
  "Rf observável na data-base: 4,18% (Macro!H21)", "+%s bi" % n(.43, 2), E()],
 ["A2", "I32:R32", "SG&amp;A = ano anterior x 0,99 x (1+IPCA). O 0,99 esta só em 2026 e 2027, não "
  "e 1% ao ano, e e alavanca da tese dentro do cenário sem o fundo",
  "SG&amp;A variável mais fixo; a eficiencia vai para o cenário com o fundo, com meta e prazo",
  "+0,28 bi isolado", E()],
 ["A8", "WACC!D39:E40", "pesos a valor contábil, D/V de 43,2%", "estrutura-alvo de 30%", "-%s bi" % n(.24, 2), E()],
 ["A10", "DCF Ex D38:D39 e<br/>DCF In D37:D38", "fator de desconto zero em 2026; um DCF usa a dívida de "
  "2026 e o outro a de 2025", "data-base única em 31/12/2025, meio de ano, dívida líquida de 2025 nos dois",
  "+%s bi; os dois EVs passam a ser comparáveis" % n(.08, 2), E()],
 ["A7", "DCF InFinance D31:M31", "alíquota de 22,78% (efetiva com JCP) tirada do <b>outro</b> cenário e "
  "aplicada ao EBIT, sem linha de JCP", "34% mais o benefício do JCP, como o DCF Ex já faz",
  "cerca de -0,3 bi no InFinance", E()],
 ["A14", "Ganho Share Brasil<br/>C46, D51:F59, C112", "lucro bruto fixado em 10%; blocos com #REF! e "
  "#DIV/0!; grades de sensibilidade vazias", "lucro bruto de 41,8%; refazer o bloco; preencher C112",
  "invalida o breakeven feito no arquivo", E()],
 ["A15", "aba FCFF", "crescimento ligado na taxa de <b>desemprego</b>; capex em linha vazia; capital de "
  "giro em nível; #REF! e #DIV/0!; EV de -R$ 154 mi", "arquivar ou excluir a aba",
  "não pode ir para a banca", E()],
 ["A9", "Modelo InFinance<br/>G24 e H31", "histórico diferente do Ex: EBITDA de 2025 de 840,9 contra 818,4",
  "histórico único nos dois cenários", "contamina todo o SG&amp;A indexado", E()],
 ["A12/A13", "Modelo InFinance<br/>D150:G150 e I39", "alavancagem usa obrigações sociais (linha 70) no "
  "lugar de empréstimos (73); I39 omite a receita financeira de 2026",
  "(D73+D78)/D49 e SUM(I35:I38)", "muda a meta de dívida e o lucro de 2026", E()],
 ["A17", "sensibilidades dos DCFs", "as grades são tabelas de dados vivas, mas os eixos não contem o "
  "caso base: WACC centrado em 14,73% contra 14,76% e g em 5,40% contra 4,60%",
  "recentrar os eixos no caso base", "a grade nunca mostra o próprio EV", E()],
 ["A18", "Investimento Drivers<br/>L43:M47", "2034 e 2035 repetem 2033", "estender com IPCA mais crescimento real",
  "próximo de zero", E()],
 ["B1", "trajetória do PVC Ásia", "887 / 821 / 756 com miniciclo em 2030-32",
  "o miniciclo contraria o Brent da própria aba Macro, que só cai de 73 para 63",
  "-%s bi contra a trajetória do diagnóstico" % n(abs(D["ev_resina_grupo_drivers"]-drv["resina"]["prop"]), 2), P_()],
 ["B3", "Investimento Drivers<br/>col. E", "crescimento real por região escolhido a dedo",
  "nacional com fonte mais spread do PIB regional do IBGE",
  "+%s bi na arquitetura correta" % n(drv["resina"]["prop"]-drv["resina"]["arq"], 2), P_()],
 ["B6", "Investimento Drivers<br/>D43:M47", "plano de saneamento em reais de uma data só",
  "<b>cuidado</b>: NE, CO e N já crescem IPCA x real. Só SE e Sul podem precisar de correção",
  "+%s bi se tudo for corrigido; dobra a inflação em três regiões" % n(D["saneamento_ipca"]["resina"], 2), P_()],
]
dados = [[Paragraph(c, TH) for c in ["#", "Célula", "O que está lá", "O que fazer", "Impacto no EV", "Classe"]]]
for r in linhas:
    dados.append([Paragraph(r[0], TDb), Paragraph(r[1], TD), Paragraph(r[2], TD),
                  Paragraph(r[3], TD), Paragraph(r[4], TD), Paragraph(r[5], TD)])
tabela(dados, [.9, 2.5, 4.8, 4.3, 2.5, 1.6], fundo=list(range(1, len(dados), 2)))
sp(6)
p("Ordem importa: com o custo indexado a inflação, mexer nos drivers parece valer "
  "<b>+R$ %s bi</b>; com o custo em %% da receita, os mesmos drivers valem <b>+R$ %s bi</b>; e na "
  "arquitetura de resina, onde receita nova dilui custo fixo, valem <b>+R$ %s bi</b>. Arrume o custo "
  "primeiro." % (n(drv["ipca"]["prop"]-drv["ipca"]["arq"], 2), n(drv["pct"]["prop"]-drv["pct"]["arq"], 2),
                 n(drv["resina"]["prop"]-drv["resina"]["arq"], 2)))
fig("f01_mapa", "Figura 1. Fluxo de dados das 25 abas. Em vermelho, as abas com defeito ou desligadas "
    "do valuation. Fonte: leitura direta do arquivo [OBS-ARQ].")
sp(10)

# =================== 3. COGS ===================
p("3. O custo: o erro central e como consertar", H1)
p("A resina é 43,5% da receita é cerca de 75% do CPV [OBS-GRUPO, DFP 2025 nota 25]. É um custo "
  "<b>variável e dolarizado</b>, que acompanha volume e preço do PVC, não o IPCA. A Tigre repassa "
  "cerca de <b>63%</b> do movimento ao preço, com um trimestre de defasagem de estoque "
  "[OBS-GRUPO, ITR 2T26 nota 24]. Por isso a margem bruta sobe quando a resina cai e cede quando a "
  "resina sobe, nunca na proporcao cheia.")
fig("f03_cadeia", "Figura 2. Cadeia econômica do custo. Fonte: DFP 2025 nota 25 e releases da Braskem "
    "[OBS-GRUPO].", 16.0)
p("Voltar o COGS para o percentual da receita de 2025 também erra, por motivo oposto: congela o melhor "
  "ano da série. A margem bruta de 2025 foi 41,8%, a do 1T26 44,1% e a do 2T26 43,1%, com volume "
  "ainda cerca de 18% abaixo de 2021 [OBS-GRUPO]. A média da matéria-prima sobre a receita entre "
  "2021 e 2025 e 47,9%: essa é a régua de ciclo. Projetar 43,5% para sempre é apostar que o melhor "
  "ano vira o normal.")
sp(3)
p("A arquitetura proposta", H2)
p("Criar uma aba <b>Premissas Resina</b>, lida pelos dois cenários, e trocar duas fórmulas:")
sp(2)
arq = [["Linha", "Fórmula proposta", "Por que"],
       ["Matéria-prima", "MP% x Receita, com MP% = 43,5% x (1+&#916;R) / (1 + 63% x 43,5% x &#916;R)",
        "&#916;R e a variação do PVC em reais contra 2025, com um trimestre de defasagem. O denominador "
        "e o repasse ao preço"],
       ["Custo semifixo", "R$ 582.601 x IPCA acumulado x (volume real)<super>0,4</super>",
        "582.601 = COGS de 2025 menos matéria-prima menos 75% da D&amp;A. O expoente traduz diluição: "
        "a ociosidade medida no próprio arquivo é de 18,7% (Ganho Share Brasil C105), não 30%"],
       ["D&amp;A no CPV", "75% da D&amp;A, que já vem do capex (linha 118)", "a D&amp;A não anda com o IPCA"],
       ["SG&amp;A", "9,66% x Receita + R$ 954.454 x IPCA acumulado x (volume real)<super>0,5</super>",
        "9,66% = despesas variáveis de venda de 2025 (475.900) sobre a receita. O 0,99 sai daqui e vira "
        "alavanca explícita no cenário com o fundo"]]
tabela([[Paragraph(c, TH) for c in arq[0]]] + [[Paragraph(c, TD) for c in r] for r in arq[1:]],
       [2.5, 6.3, 7.8], fundo=[2, 4])
sp(7)
p("A linha de PVC Ásia em US$/t e o único input azul: 887 em 2026 (média ponderada de 657 no 1T e 963 "
  "nos demais), 850 em 2027, 790 em 2028 e 756 de 2029 em diante, que é a média de 2024, 2025 e do "
  "1S26 [OBS-GRUPO, Braskem]. <b>Crítica a trajetória do grupo:</b> o miniciclo de 2030-32 contraria o "
  "Brent da própria aba Macro, que cai de 73 para 63 US$/bbl, e o 821 de 2027 ignora o Brent de 96 "
  "no mesmo ano. Vale R$ %s bi a menos de EV." % n(abs(D["ev_resina_grupo_drivers"]-drv["resina"]["prop"]), 2))
fig("f04_pvc", "Figura 3. Trajetória do PVC Ásia: diagnostico contra a do grupo, com o Brent da aba "
    "Macro ao fundo. Fonte: Braskem [OBS-GRUPO] e Macro!H17:R17 [OBS-ARQ].")
sp(10)

# =================== 4. MARGEM ANO A ANO ===================
p("4. Margem bruta ano a ano, com o motivo de cada movimento", H1)
motivos = {2026: "4T25 barato ainda no custo do 1T; a resina a 963 entra no 2S com defasagem",
           2027: "ano cheio do pico defasado; resina cerca de 14% mais cara em reais que em 2025; pior ano",
           2028: "resina a 790, alivio parcial", 2029: "resina no meio do ciclo, a 756",
           2030: "meio de ciclo pleno; D&A menor que a de 2025", 2031: "câmbio da Macro sobe a 5,47 e encarece a resina",
           2032: "câmbio a 5,52", 2033: "câmbio a 5,58", 2034: "estável", 2035: "estável"}
dd = [[Paragraph(c, TH) for c in ["Ano", "MP / receita", "Margem bruta", "Margem EBITDA",
                                  "EBITDA [R$ mi]", "Motivo"]]]
for a in ANOS:
    x = D["resina_anos"][str(a)]
    dd.append([Paragraph(str(a), TDb), Paragraph(pc(D["resina_mp"][str(a)]), TDr),
               Paragraph(pc(x["mb"]), TDr), Paragraph(pc(x["mebitda"]), TDr),
               Paragraph(n(x["ebitda"]/1000, 0), TDr), Paragraph(motivos[a], TD)])
tabela(dd, [1.2, 2.1, 2.1, 2.2, 2.4, 6.6], fundo=list(range(2, 11, 2)))
sp(6)
caixa("Banda de controle.", "A margem bruta não passa de 42% em regime, porque 2025 e o 1S26 são o pico "
      "da série, nem cai abaixo de 35%, que foi 2021, o pior ano de resina. Todos os dez anos ficam "
      "dentro da banda. [EST-DIAG]")
fig("f02_margens", "Figura 4. Margem bruta e margem EBITDA: realizado, modelo de hoje e arquitetura de "
    "resina. Fonte: Modelo Ex-InFinance linhas 14 e 50 [OBS-ARQ] e motor do Apêndice B [EST-DIAG].")
sp(2)
p("Ciclo e tese: o que a tese pode reivindicar", H2)
p("No cenário sem o fundo o volume real consolidado <b>nunca volta ao de 2025</b>: índice de "
  "%s em 2026 e %s em 2035, puxado pelos EUA. Sem volume novo não há diluição de custo fixo, "
  "e todo o movimento de margem e ciclo de resina e câmbio. <b>A tese não pode cobrar crédito pela "
  "queda do PVC.</b> O 2T26, com volume 21,9%% acima do 1T26 e margem ainda em 43,1%% [OBS-GRUPO], é a "
  "evidência de que volume e margem podem subir juntos, mas é um trimestre, não um regime." %
  (n(D["volume_real_ex"]["2026"], 2), n(D["volume_real_ex"]["2035"], 2)))
sp(4)
p("Sensibilidade: PVC x câmbio", H2)
fig("f05_heat", "Figura 5. Enterprise value e margem bruta de 2030 por nível de PVC Ásia e deslocamento "
    "do câmbio. Repasse de 63%, WACC do arquivo. [EST-DIAG]")
q = D["quebra"]
p("Linhas de quebra: a margem bruta cai abaixo de 35%% com PVC a partir de <b>%s US$/t</b> no câmbio "
  "da Macro; o EV volta ao nível de hoje com PVC a partir de <b>%s US$/t</b>; com PVC a 756, a margem "
  "fura 35%% com câmbio de 2030 acima de <b>%s</b> e o EV volta a 2,52 com câmbio acima de <b>%s</b>." %
  (n(q["pvc_mb35"], 0), n(q["pvc_ev252"], 0), n(q["cambio_mb35"], 2), n(q["cambio_ev252"], 2)))
p("Os cantos negativos da tabela são estresse, não previsão: 63%% é o repasse de <b>curto prazo</b>, de um "
  "trimestre. Mantido para sempre, ele subestima a defesa de margem da marca. Com repasse de longo prazo "
  "de 90%%, o centro vai de R$ %s bi para R$ %s bi. Recomendação: repasse em curva, de 63%% no primeiro "
  "ano a 90%% no terceiro. [A PRODUZIR: preço médio Brasil contra PVC Ásia em reais, 2015 a 2026, pelos ITRs]" %
  (n(drv["resina"]["prop"], 2), n(D["heat90_centro"], 2)))
sp(10)

# =================== 5. WACC ===================
p("5. Custo de capital", H1)
wc = [["Componente", "Hoje", "Problema", "Proposta"],
      ["Rf (D24)", "5,40%", "Treasury <b>projetado</b> de 2026; a nota de fonte em Macro!B21 aponta para "
       "uma página de inflação, não de Treasury", "4,18%, o observável na data-base [A PRODUZIR: UST 10 anos em 31/12/2025]"],
      ["Beta (D23)", "1,1976", "pares: Westlake, que <b>produz resina</b> e ganha com PVC alto, e Mueller, "
       "que faz tubo de <b>cobre</b>", "cesta de tubos e PVC [A PRODUZIR: betas de 5 anos de Orbia, ADS, "
       "Genuit, Georg Fischer]. Relavancado a D/V de 30%: 1,023"],
      ["Risco-país", "ERP 7,47% menos CRP 3,24%, mais CDS 2,21%", "não há dupla contagem literal, mas ha "
       "<b>duas medidas</b> do mesmo risco, que se cancelam em cerca de 1 p.p.", "uma medida só, com fonte e data"],
      ["Prêmio (D32)", "30% <b>multiplicando</b> o Ke", "escala com o Rf e com a inflação; nenhum manual usa "
       "prêmio multiplicativo", "+2 p.p. aditivo, como prêmio de <b>tamanho</b>. Iliquidez é atributo da "
       "participação, não do fluxo: um fundo que compra controle e sai por IPO não desconta iliquidez no WACC"],
      ["Kd (D19)", "15,65% (CDI de 2025 + 0,65%)", "15% é o pico do ciclo Selic",
       "MEDIA(Macro!I13:R13) + 0,65% = 12,05%. O certo seria a curva de DI futuro no prazo médio da dívida"],
      ["Pesos (D39:E40)", "contábil, D/V 43,2%", "patrimônio líquido contábil não é valor de mercado",
       "estrutura-alvo de 30%, ou cerca de 22% a mercado pela régua de R$ 4,3 bi"]]
tabela([[Paragraph(c, TH) for c in wc[0]]] + [[Paragraph(c, TD) for c in r] for r in wc[1:]],
       [2.0, 2.6, 5.2, 6.8], fundo=[2, 4, 6])
sp(6)
fig("f11_wacc", "Figura 6. WACC por combinacao de escolhas. O recomendado é Rf spot, prêmio aditivo de "
    "2 p.p., Kd na curva e D/V alvo de 30%. [EST-DIAG]")
p("O WACC recomendado é <b>%s</b>, com Ke de %s e beta de %s. O do arquivo, 14,76%%, não é absurdo como "
  "número: é absurdo como <b>método</b>, porque chega lá multiplicando um Rf projetado por 1,3." %
  (pc(D["wacc_recomendado"]["wacc"], 2), pc(D["wacc_recomendado"]["ke"], 2), n(D["wacc_recomendado"]["beta"], 3)))
sp(4)
p("Convenção do DCF", H2)
p("Data-base única em <b>31/12/2025</b>, com meio de ano (n = 0,5 até 9,5), valor terminal descontado em "
  "9,5 e dívida líquida de 31/12/2025 (R$ 933.500 mil) nos dois cenários. Hoje o FCFF de 2026 tem fator "
  "zero e some do valor nos dois DCFs; o Ex usa a dívida de 2026 e o In a de 2025, o que apaga justamente "
  "o custo do corte de preço de 2026. O peso da perpetuidade passa de 46,6% para cerca de 51%.")
sp(10)

# =================== 6. CASCATA E FOOTBALL ===================
p("6. Do modelo de hoje ao corrigido", H1)
dc = [[Paragraph(c, TH) for c in ["Passo", "EV [R$ bi]", "&#916;", "WACC", "EV/EBITDA 2025"]]]
prev = None
for c in casc:
    d = "" if prev is None else (("+" if c["ev"] > prev else "") + n(c["ev"]-prev, 2))
    dc.append([Paragraph(c["passo"], TD), Paragraph(n(c["ev"], 2), TDr), Paragraph(d, TDr),
               Paragraph(pc(c["wacc"], 2), TDr), Paragraph(n(c["ev"]/0.818439, 1) + "x", TDr)])
    prev = c["ev"]
tabela(dc, [7.4, 2.4, 2.0, 2.3, 2.5], fundo=list(range(2, 10, 2)))
sp(6)
fig("f08_cascata", "Figura 7. Ponte do enterprise value. Verde: ganho; vermelho: perda. [EST-DIAG]")
caixa("A regra dos 5,3x.", "A cascata ultrapassa os 5,3x que a Advent pagou no passo do Rf. A única "
      "justificativa disponível é o EBITDA dos doze meses até jun/26 (R$ 884,7 mi), sobre o qual "
      "R$ %s bi são 5,2x. Sobre o EBITDA de 2025 não há justificativa: a Selic a 15%% contra 9,25%% em "
      "2021 puxa o múltiplo para baixo, não para cima. Recomendação para a banca: <b>manchete de "
      "R$ 4,3 bi</b> (passo do Kd, que coincide com a régua da Advent) é R$ %s bi como DCF tecnicamente "
      "corrigido, com a ressalva escrita." % (n(evf, 2), n(evf, 2)), TIJ)
fig("f09_football", "Figura 8. Football field. As barras de múltiplos de pares vem de "
    "LATAM Premissas!D39:D45, cuja fonte declarada não é oficial e precisa ser substituida "
    "[A PRODUZIR: EV/EBITDA de Orbia, ADS e Westlake pela SEC e pela B3, com data].")
p("A faixa de imprensa de mais de R$ 7 bi (Morgan Stanley, jul/2026) não é premissa deste relatório. "
  "Se os R$ 7 bi forem equity, o EV implícito é cerca de R$ 7,85 bi, ou 8,9x o EBITDA dos últimos doze "
  "meses. Ela serve para mostrar a distância entre o que o vendedor quer é o que a conta sustenta. "
  "<b>É exatamente nessa distância que mora a tese</b>: a Tigre vale menos hoje porque perdeu margem, "
  "perdeu os EUA e opera com juro mais alto.")
sp(10)

# =================== 7. TESE BRASIL ===================
p("7. A tese Brasil não se paga como está", H1)
bk = D["breakeven"]
p("O arquivo lê o caso Índia de forma <b>relativa</b>: C11 = 18,5% x (6% / 5%) x 1 = <b>22,2%</b> de "
  "aumento de volume. Isso está certo, e é a leitura que defendemos: elasticidade e variação percentual "
  "de volume sobre variação percentual de preço. A leitura em pontos absolutos sobre a fatia dos rivais "
  "infla o efeito e depende do tamanho dos rivais, não da elasticidade. A elasticidade implícita e "
  "-3,7, aplicada ao Brasil sem nenhum desconto (C24 = 1), num mercado com marca forte e rivais que reagem.")
p("O corte de preço se paga se o ganho de volume for maior que <b>c / (MC - c)</b>, sendo MC a margem de "
  "contribuição sobre o preço. Com o corte de 6%:")
sp(3)
be = [[Paragraph(c, TH) for c in ["Margem de contribuição", "De onde vem", "Ganho de volume de breakeven", "Veredito"]],
      [Paragraph("27,8%", TDb), Paragraph("a própria divisão do arquivo: C41 = 59% dos outros COGS são fixos", TD),
       Paragraph("27,5%", TDr), Paragraph("<b>acima dos 22,2% da Índia</b>: não se paga nem com fator 1", TD)],
      [Paragraph("40,8%", TDb), Paragraph("estimativa intermediária", TD), Paragraph("17,2%", TDr),
       Paragraph("exige fator Índia-Brasil de 0,78 ou mais", TD)],
      [Paragraph("46,8%", TDb), Paragraph("só matéria-prima (43,5%) e despesas variáveis de venda (9,66%)", TD),
       Paragraph(pc(bk["dv_be"]), TDr), Paragraph("exige fator de %s ou mais" % n(bk["fator_be"], 2), TD)]]
tabela(be, [3.0, 6.4, 3.6, 3.6], fundo=[2])
sp(6)
fig("f06_breakeven", "Figura 9. Curva de breakeven do corte de preço. [EST-DIAG]")
p("<b>O erro de C46 invalida qualquer conta de breakeven feita no arquivo:</b> o lucro bruto está fixado "
  "em 10%, contra 41,8% reais, o que leva o custo variável a 62,6% e erra o ponto de equilíbrio.")
sp(3)
p("Mas o problema maior é de tempo, não de elasticidade", H2)
p("O corte de 6% só entra em D50 e D60, ou seja, em 2026, quando ainda não há ganho de share. De 2027 "
  "em diante o share fica elevado até 2035 é o preço volta ao cheio. Para segurar share, o desconto tem "
  "de <b>persistir</b>. Cobrando o corte enquanto o share dura, o incremento de EBITDA da tese Brasil "
  "fica negativo em todos os anos testados:")
sp(3)
gb = [[Paragraph(c, TH) for c in ["MC", "Fator 0,5", "Fator 0,65", "Fator 0,8", "Fator 1,0 (o do arquivo)"]]]
for l in D["grade_brasil"]:
    gb.append([Paragraph(pc(l["mc"]), TDb)] +
              [Paragraph(n(c["inc2030"]/1000, 1), TDr) for c in l["cels"]])
tabela(gb, [2.4, 3.3, 3.3, 3.3, 4.3], fundo=[2])
ELS.append(Paragraph("Tabela. Incremento de EBITDA da tese Brasil em 2030, R$ mi, com o corte "
                     "persistente e reação dos rivais de 20% ao ano. [EST-DIAG]", CAP))
fig("f07_share", "Figura 10. Trajetória de share do arquivo: o ganho dura até 2035, o custo dura um ano.")
caixa("O que fazer.", "(i) manter a leitura relativa; (ii) cobrar o corte enquanto o share durar; "
      "(iii) aplicar um desconto de 0,5 a 0,8 sobre o caso Índia e tratar o fator 1 como <i>bull</i>; "
      "(iv) rodar a reação dos rivais em 10%, 20% e 40% ao ano; (v) testar o desconto em uma região "
      "antes de assumi-lo no país inteiro, com critério de parada: abandonar se o ganho de volume medido "
      "ficar abaixo do breakeven em dois trimestres. "
      "[A PRODUZIR: fonte primaria do caso Índia - empresa, ano, mercado e reação dos rivais. Sem isso a "
      "tese inteira repousa sobre um ponto único não verificado.]", TIJ)
sp(10)

# =================== 8. RETORNOS ===================
p("8. Retorno do fundo", H1)
p("Premissas: entrada em 31/12/2026, 100% equity, sem dividendos, dívida amortizada com o caixa livre. "
  "O EBITDA com as três teses usa a arquitetura de resina, os drivers com fonte, as alavancas dos EUA "
  "pela aba <i>Build Up EUA InFinance</i>, cerca de R$ 15 mi por ano da América do Sul e a tese Brasil "
  "com fator 0,65 e corte persistente, que entra negativa. [EST-DIAG]")
sp(3)
rt = [l for l in D["retornos"] if abs(l["entrada"]-4.34) < .01][0]
dr = [[Paragraph(c, TH) for c in ["Entrada (EV)", "Equity investido", "Saída 2029", "Saída 2030", "Saída 2031"]]]
for l in D["retornos"]:
    cel = lambda a: "%sx &nbsp; %s" % (n(l["cels"]["%d_5.3" % a]["moic"], 2), pc(l["cels"]["%d_5.3" % a]["tir"]))
    dr.append([Paragraph("R$ %s bi" % n(l["entrada"], 2), TDb),
               Paragraph("R$ %s bi" % n(l["eq_in"], 2), TDr),
               Paragraph(cel(2029), TDr), Paragraph(cel(2030), TDr), Paragraph(cel(2031), TDr)])
tabela(dr, [3.0, 3.4, 3.4, 3.4, 3.4], fundo=[2])
ELS.append(Paragraph("Tabela. MOIC e TIR com saída a 5,3x, o mesmo múltiplo que a Advent pagou. "
                     "A regra e múltiplo de saída menor ou igual ao de entrada no caso base. [EST-DIAG]", CAP))
p("No caso base, entrada a R$ 4,34 bi e saída em 2030 a 5,3x: <b>MOIC de %sx e TIR de %s</b> em reais "
  "nominais. Sem as teses, %sx. A Advent, pela régua de R$ 4,3 bi, está em cerca de 0,65x sobre os "
  "R$ 1,35 bi que pos em 2022 [EST-DIAG]: um fundo entrou aqui e ganhou pouco, e a banca vai perguntar "
  "por que nos ganhariamos mais." %
  (n(rt["cels"]["2030_5.3"]["moic"], 2), pc(rt["cels"]["2030_5.3"]["tir"]),
   n(D["retornos_sem_tese"][0]["cels"]["2030_5.3"]["moic"], 2)))
fig("f10_retornos", "Figura 11. Matriz de retorno e atribuição do ganho de equity. [EST-DIAG]")
at = D["atribuicao"]
p("A atribuição é a resposta: de R$ %s bi de ganho de equity, <b>R$ %s bi são desalavancagem</b> e "
  "R$ %s bi são crescimento de EBITDA, dos quais <b>R$ %s bi são ciclo de resina</b> e só "
  "<b>R$ %s bi são tese</b>. Expansao de múltiplo é zero por construção. Dito de outro modo: boa parte "
  "do retorno vem de comprar um ativo desalavancado num ano ruim de margem, e não de executar." %
  (n(at["eq_out"]-at["eq_in"], 2), n(at["desalavancagem"], 2), n(at["ebitda"], 2),
   n(at["ciclo"], 2), n(at["tese"], 2)))
sp(4)
p("Antítese, riscos é o que derruba a tese", H2)
p("<b>Antítese:</b> o EV justo é R$ 2,4 a 3,3 bi, porque a margem de 2025 é pico de ciclo. Com a "
  "matéria-prima na régua de 47,9%% da receita, o EV volta a R$ %s bi, praticamente o de hoje. Esta e a "
  "única crítica que realmente derruba o número, e ela precisa de resposta com dado, não com narrativa. "
  "O EV e muito mais sensível a régua de ciclo da resina do que a qualquer premissa operacional." %
  n(D["custo"]["resina_mp479"], 2))
p("<b>Falsificadores mensuráveis:</b> margem bruta do Brasil abaixo de 38%% por dois trimestres com PVC "
  "abaixo de 800 US$/t; ganho de volume do teste de preço abaixo do breakeven em dois trimestres; PVC "
  "acima de %s US$/t; câmbio de 2030 acima de %s; reação dos rivais acima de 20%% ao ano; EUA sem virada "
  "até 2028." % (n(q["pvc_mb35"], 0), n(q["cambio_mb35"], 2)))
ELS.append(PageBreak())

# =================== 9. PLANO ===================
p("9. Plano de correção, na ordem", H1)
pl = [["#", "Passo", "Como testar"],
      ["1", "Congelar uma copia do arquivo como v0 e abrir um log de alteracoes", "o v0 ainda da EV de R$ 2.520.095 mil"],
      ["2", "Unificar o histórico dos dois cenários (A9) e corrigir A12 e A13",
       "EBITDA de 2025 igual a 818.439 nos dois; linha 150 usando (73+78)"],
      ["3", "Arquivar a aba FCFF e preencher ou apagar a Múltiplos (A15, A16)", "zero #REF! é zero #DIV/0! no arquivo"],
      ["4", "Criar <b>Premissas Resina</b> e trocar I26:R26 e I32:R32 nos dois cenários (A1, A2)",
       "margem bruta de 2025 reproduzida; todos os anos entre 35% e 42%; <b>COGS do InFinance diferente do Ex</b> quando o volume difere"],
      ["5", "Drivers regionais com fonte (B3) e saneamento (B6, A18)",
       "ponderados de 2,47%, 1,82% e 2,24%; <b>não</b> aplicar IPCA em NE, CO e N"],
      ["6", "Tese Brasil: corte persistente (A4), C46 em 41,8%, haircut e breakeven (A14)",
       "breakeven registrado abaixo de C25; o bloco D51:F59 volta a calcular"],
      ["7", "Ligar EUA e LATAM no cenário com o fundo (A5)",
       "I22:R22 apontando para <i>Build Up EUA InFinance</i>; EV do InFinance sobe"],
      ["8", "Balanco: caixa mínimo, revolver e dividendos = MINIMO(payout x LL; caixa livre) (A11)",
       "linha 54 nunca negativa nos dois cenários"],
      ["9", "IR único de 34% com JCP explícito nos dois DCFs (A7)", "alíquota efetiva de 22,78% como <b>resultado</b>, não input"],
      ["10", "WACC: Rf spot, prêmio aditivo, uma medida de risco-país, Kd na curva, pesos-alvo, pares de "
       "PVC e tubos (A3, A6, A8)", "WACC de %s com Ke de %s" % (pc(D["wacc_recomendado"]["wacc"], 2), pc(D["wacc_recomendado"]["ke"], 2))],
      ["11", "DCF: data-base única em 31/12/2025, meio de ano, dívida líquida de 2025 nos dois (A10)",
       "sem fator zero; os dois EVs comparáveis; InFinance menos Ex = valor da tese"],
      ["12", "Recentrar as grades de sensibilidade no caso base (A17) e acrescentar PVC x câmbio e múltiplo x ano",
       "a célula do centro da grade reproduz o EV do modelo"],
      ["13", "Football field e comps com fonte primaria; aba de retornos com TIR, MOIC e atribuição",
       "cada barra com fonte e data; atribuição somando o ganho de equity"]]
tabela([[Paragraph(c, TH) for c in pl[0]]] + [[Paragraph(c, TD) for c in r] for r in pl[1:]],
       [.9, 9.3, 6.4], fundo=list(range(2, 14, 2)))
sp(8)
p("Lacunas que seguram conclusões", H2)
p("Nenhuma delas pode virar zero ou \"estimado\" sem registro: série do PVC Ásia de 2015 a 2026 e os "
  "valores de 2024 e 2025 (685 e 773 são derivados); UST de 10 anos em 31/12/2025; curva de DI futuro da "
  "B3; spread da escritura da debenture; betas e múltiplos de Orbia, ADS, Westlake e Georg Fischer com "
  "data; base monetária do plano de saneamento; D&amp;A por funcao, para separar o que esta no CPV; "
  "fonte primaria do caso Índia; cronograma da dívida; balanco completo para a ponte de EV para equity "
  "(arrendamentos, contingencias, minoritarios); se os R$ 7 bi da imprensa são equity ou enterprise value; "
  "imposto de importação do PVC; status do JCP na reforma tributária. Os números da DFP e do ITR usados "
  "aqui vieram do grupo e não foram conferidos na fonte.")
sp(4)
caixa("O que este relatório não afirma.", "Não afirma que o EV justo da Tigre é R$ %s bi: afirma que esse "
      "é o resultado do mesmo modelo com os erros corrigidos e com premissas que tem fonte. Não afirma "
      "que a tese Brasil e impossível: afirma que, do jeito que esta modelada, ela destroi valor, é que o "
      "caso Índia não foi verificado. Não afirma que a Tigre vale os R$ 7 bi da imprensa. E não substitui "
      "a conferência dos números da DFP e do ITR na fonte." % n(evf, 2))
ELS.append(PageBreak())

# =================== APENDICE A ===================
p("Apêndice A. Especificação célula a célula", H1)
ap = [["Aba", "Célula", "Hoje", "Proposta"],
      ["Modelo Ex e InFinance", "I26:R26", "=H26*(1+Macro!I11)",
       "=-( 'Premissas Resina'!D19*I25 + 582601*'Investimento Drivers'!D11*(volume real)^0,4 + 0,75*I48 )"],
      ["Modelo Ex e InFinance", "I32:R32", "=H32*0,99*(1+Macro!I11)",
       "=-( 9,66%*I25 + 954454*'Investimento Drivers'!D11*(volume real)^0,5 )"],
      ["Premissas Resina (nova)", "D10:M10", "-", "PVC Ásia em US$/t, <b>input azul</b>: 887 / 850 / 790 / 756..."],
      ["Premissas Resina (nova)", "D11:M11", "-", "=0,75*D10+0,25*C10 (defasagem de um trimestre)"],
      ["Premissas Resina (nova)", "D15:M15", "-", "=D11*Macro!I24*(1+tarifa)*(1+internação)"],
      ["Premissas Resina (nova)", "D16:M16", "-", "=D15/$C$15-1"],
      ["Premissas Resina (nova)", "D17:M17", "-", "repasse, <b>input azul</b>: 63% subindo a 90% no 3o ano"],
      ["Premissas Resina (nova)", "D19:M19", "-", "=43,5%*(1+D16)/(1+D17*43,5%*D16)"],
      ["WACC", "D24", "=Macro!I21 (5,40%)", "=Macro!H21 (4,18%)"],
      ["WACC", "D32", "0,30", "0 (e somar 2 p.p. em D34)"],
      ["WACC", "D34", "=(D24+D23*(D25-D26)+D30+D31)*(1+D32)", "=(D24+D23*(D25-D26)+D30+D31)+2%"],
      ["WACC", "D19", "=Macro!H13+0,65%", "=MEDIA(Macro!I13:R13)+0,65%"],
      ["WACC", "E39:E40", "pesos contábeis", "0,70 / 0,30 (estrutura-alvo)"],
      ["DCF Ex-InFinance", "D38:M38", "0,1,2...9", "0,5 / 1,5 / ... / 9,5"],
      ["DCF Ex-InFinance", "D39", "0 fixo", "=1/(1+$D$26)^D38"],
      ["DCF Ex-InFinance", "D48:D49", "dívida e caixa de 2026", "=H73+H78 e =-(H54+H55), de 2025"],
      ["DCF InFinance", "D31:M31", "='Modelo Ex-InFinance'!I171", "='Modelo InFinance'!I16 (34%), com linha de JCP =I170"],
      ["DCF InFinance", "D37:M37 e D38", "0,1,...9 com fator zero", "0,5 a 9,5, sem fator zero"],
      ["Modelo InFinance", "G24", "-34311", "34311 (igual ao Ex)"],
      ["Modelo InFinance", "H31", "=70489+(22469)", "=70489"],
      ["Modelo InFinance", "I39", "=SUM(I36:I38)", "=SUM(I35:I38)"],
      ["Modelo InFinance", "D150:G150", "=(D70+D78)/D49", "=(D73+D78)/D49"],
      ["Modelo InFinance", "I22:R22", "='Build Up EUA'!J9", "='Build Up EUA InFinance'!J9"],
      ["Modelo InFinance", "I23:R23", "='Build Up LATAM'!J9", "build-up da LATAM com as compras e a saída do Peru"],
      ["Build Up Brasil InFinance", "E50:M50 e E60:M60", "sem o fator de corte",
       "=...*(1-'Ganho Share Brasil'!D$56) enquanto o share estiver acima da base"],
      ["Build Up Brasil InFinance", "D11:D14 e D22", "0,641 / 0,16 / 0,132 / 0,067 e 37.200.000 fixos",
       "tirar os percentuais para células de premissa é ligar D22 em 'Investimento Drivers'!D48"],
      ["Ganho Share Brasil", "C46", "0,10", "0,418 (margem bruta real de 2025)"],
      ["Ganho Share Brasil", "C24", "1", "0,5 a 0,8 no caso base; 1 só no bull, rotulado"],
      ["Ganho Share Brasil", "C112", "=E22 (célula vazia)", "volume do Brasil em toneladas"],
      ["Ganho Share Brasil", "D51:F59, C67:F72", "#REF!", "refazer o bloco e registrar o breakeven abaixo de C25"],
      ["Investimento Drivers", "E16:E20", "1,1 / 1,7 / 2,5 / 1,0 / 2,0%", "2,0 / 2,9 / 2,8 / 3,5 / 4,1%"],
      ["Investimento Drivers", "E24:E28", "0,5 / 1,0 / 2,0 / 0,5 / 1,0%", "1,3 / 2,2 / 2,1 / 2,8 / 3,4%"],
      ["Investimento Drivers", "E35:E39", "2,0 / 0,5 / 3,0 / 1,0 / 0,5%", "1,7 / 2,6 / 2,5 / 3,2 / 3,8%"],
      ["Investimento Drivers", "L43:M47", "repetem 2033", "estender com IPCA mais crescimento real"],
      ["FCFF", "aba inteira", "quebrada", "arquivar"],
      ["Múltiplos", "aba inteira", "só rotulos", "preencher ou excluir"]]
tabela([[Paragraph(c, TH) for c in ap[0]]] + [[Paragraph(c, TD) for c in r] for r in ap[1:]],
       [3.4, 2.7, 4.4, 6.1], fundo=list(range(2, len(ap), 2)))
sp(7)
p("Padrao: azul = input, preto = fórmula, verde = link entre abas. Todo input azul com nota "
  "\"Fonte: documento, data, referência\".")
ELS.append(PageBreak())

# =================== APENDICE B e C ===================
p("Apêndice B. Motor de reproducao", H1)
p("Receita por região (Brasil por driver, EUA e LATAM pelas abas de build-up); eliminações = -1,5889% "
  "da soma das regiões; COGS e SG&A conforme o modo (IPCA, percentual ou arquitetura de resina); "
  "D&A = 13,2547% do imobilizado de abertura; capex = 3,6064% da receita, que é a média de <b>2022, "
  "2023 e 2025</b> (I122 = (H122+F122+E122)/3, e não 2022, 2024 e 2025); imobilizado = abertura + capex "
  "- D&A; capital de giro por dias (63,19 / 88,92 / 63,18 / 18,70); dívida EOP = 2,2158 x EBITDA; "
  "despesa financeira = Kd x dívida EOP; receita financeira = CDI x caixa do ano anterior; JCP = "
  "MINIMO(9,16% x PL de abertura; 50% do lucro depois do IR); IR = -(EBT - JCP) x 34%; dividendos = "
  "MAXIMO(92,93% x lucro; JCP); FCFF = EBIT x 66% + JCP x 34% + D&A - capex - variação do capital de "
  "giro; desconto de fim de ano com fator zero em 2026 (modo arquivo) ou meio de ano a partir de "
  "31/12/2025 (modo corrigido); valor terminal de Gordon com g = 4,6%.")
sp(3)
vl = D["validacao"]
tabela([[Paragraph(c, TH) for c in ["Checagem", "Motor", "Arquivo", "Diferença"]],
        [Paragraph("Enterprise value", TD), Paragraph(n(vl["ev_motor"], 1), TDr),
         Paragraph(n(vl["ev_arquivo"], 1), TDr), Paragraph("0,0006%", TDr)],
        [Paragraph("Soma do VP dos FCFF", TD), Paragraph(n(vl["vp_motor"], 1), TDr),
         Paragraph(n(vl["vp_arquivo"], 1), TDr), Paragraph("0,0001%", TDr)],
        [Paragraph("VP do valor terminal", TD), Paragraph(n(vl["tv_motor"], 1), TDr),
         Paragraph(n(vl["tv_arquivo"], 1), TDr), Paragraph("0,0011%", TDr)]],
       [6.0, 3.6, 3.6, 3.4], fundo=[2])
sp(10)

p("Apêndice C. Divergências entre o briefing e o arquivo", H1)
dv2 = [["Afirmado no briefing", "O que o arquivo mostra"],
       ["EV do modelo = R$ 2,59 bi", "nenhuma célula da 2,59. DCF Ex D45 = 2.520.095; DCF In D44 = 3.450.445"],
       ["existe uma aba <i>Sheet1</i> com a leitura relativa do caso Índia (x1,13; reação mínima de 2,82)",
        "<b>a aba não existe</b> e a análise não foi encontrada em nenhuma outra. Lacuna registrada"],
       ["o grupo descreveu o 0,99 do SG&amp;A como 1% ao ano", "o 0,99 esta só em I32 e J32 (2026 e 2027)"],
       ["as linhas 38 e 39 do Build Up InFinance estariam cruzadas",
        "não estao: a 38 (incorporadoras) le a 17 e a 39 (saneamento) le a 16, que é o certo"],
       ["captura de 9,5% em pontos absolutos sobre a fatia dos rivais; C20",
        "C11 e relativa (22,2%) e <b>C20 está vazia</b>. A leitura absoluta não existe no arquivo"],
       ["as grades de sensibilidade dos DCFs são valores colados",
        "são <b>tabelas de dados vivas</b> do Excel. O defeito real é que os eixos não contem o caso base"],
       ["capex projetado = média de 2022, 2024 e 2025", "I122 = (H122+F122+E122)/3, ou seja 2022, 2023 e 2025; 2024, o ano de pico, fica de fora"],
       ["ociosidade do Brasil de cerca de 30%", "Ganho Share Brasil C105 da 18,71%, com utilização de 81,29%"],
       ["o setor de tubos no Brasil, D29 do Build Up", "10.700.000 contra 11.179.041 da soma dos quatro mercados: o arquivo não fecha consigo mesmo"]]
tabela([[Paragraph(c, TH) for c in dv2[0]]] + [[Paragraph(c, TD) for c in r] for r in dv2[1:]],
       [6.6, 10.0], fundo=list(range(2, len(dv2), 2)))

# =================== MONTAGEM ===================
class Doc(BaseDocTemplate):
    def __init__(self, *a, **k):
        BaseDocTemplate.__init__(self, *a, **k)
        fr = Frame(2.0*cm, 1.9*cm, A4[0]-4.0*cm, A4[1]-4.0*cm, id="n")
        self.addPageTemplates([PageTemplate(id="p", frames=[fr], onPage=self.deco)])
    def deco(self, c, d):
        c.saveState()
        if d.page > 1:
            c.setFont("Helvetica", 7)
            c.setFillColor(CIN)
            c.drawString(2.0*cm, A4[1]-1.45*cm, "Diagnóstico do modelo de valuation  |  Tigre S.A. Participações")
            c.drawRightString(A4[0]-2.0*cm, A4[1]-1.45*cm, "PEP InFinance 2026.2")
            c.setStrokeColor(LIN); c.setLineWidth(.5)
            c.line(2.0*cm, A4[1]-1.62*cm, A4[0]-2.0*cm, A4[1]-1.62*cm)
            c.line(2.0*cm, 1.62*cm, A4[0]-2.0*cm, 1.62*cm)
            c.drawString(2.0*cm, 1.25*cm, "Rascunho técnico - não aprovado para circulação externa")
            c.drawRightString(A4[0]-2.0*cm, 1.25*cm, "página %d" % d.page)
        c.restoreState()

Doc(SAIDA, pagesize=A4, title="Diagnóstico do modelo de valuation - Tigre S.A. Participações",
    author="PEP InFinance 2026.2").build(ELS)
print("PDF:", SAIDA)
