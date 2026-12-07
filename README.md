# Tigre S.A. · Tese de Private Equity · Trainee InFinance 2026.2

> **Recomendação: comprar 25% da Tigre, direto da Advent International, por R$ 1,6 bi (8,4x EBITDA 2026E).**
> TIR de **25,4% a.a.** e MOIC de **2,25x** no caso base, com saída em 2030 ao mesmo múltiplo da entrada.
> O retorno vem de três teses de execução (América do Sul, EUA e Brasil), não de expansão de múltiplo.

<p align="center">
  <img src="docs/img/slides/slide_01.jpg" width="88%" alt="Capa do deck: Tigre · Private Equity · Trainee InFinance 2026.2">
</p>

Este repositório é a versão pública da tese que defendemos na banca do programa de Trainee de Private Equity da InFinance
(2º semestre de 2026). Ele reúne o deck apresentado, o modelo em Excel, um documento que explica o raciocínio por trás de cada
slide e o código que usamos para coletar dados, construir as teses e conferir os números. Há também uma **análise reproduzível**
que recalcula em Python todos os retornos do deck a partir do Excel e acrescenta o teste de estresse que o deck não fez.

| Quero... | Vá para |
|---|---|
| ver a apresentação (28 slides + Q&A) | [`Tigre l Trainee Private Equity l 2026.2.pdf`](Tigre%20l%20Trainee%20Private%20Equity%20l%202026.2.pdf) |
| abrir o modelo financeiro (29 abas) | [`Tigre l Trainee Private Equity l 2026.2.xlsx`](Tigre%20l%20Trainee%20Private%20Equity%20l%202026.2.xlsx) |
| entender a tese, os racionais e as críticas | [`Tese.md`](Tese.md) |
| recalcular os números e rodar o estresse | [`analise_reproduzivel/`](analise_reproduzivel/) |
| ver as ferramentas que construímos | [`codigo/`](codigo/) · seção [Código](#código) |

---

## Sumário

1. [A tese em 60 segundos](#1-a-tese-em-60-segundos)
2. [A tese em números](#2-a-tese-em-números)
3. [O deck, slide a slide](#3-o-deck-slide-a-slide)
4. [O modelo em Excel, aba a aba](#4-o-modelo-em-excel-aba-a-aba)
5. [Análise reproduzível: o deck recalculado e estressado](#5-análise-reproduzível-o-deck-recalculado-e-estressado)
6. [Código](#código)
7. [Método e controle de qualidade](#7-método-e-controle-de-qualidade)
8. [Mapa do repositório](#8-mapa-do-repositório)
9. [Como rodar](#9-como-rodar)
10. [Glossário](#10-glossário)
11. [Limitações](#11-limitações)
12. [Equipe, aviso legal e licença](#12-equipe-aviso-legal-e-licença)

---

## 1. A tese em 60 segundos

**O caso.** A Advent International comprou 25% da Tigre em 2022 e quer sair. A família Hansen mantém 75% e o controle. A
pergunta da banca: o fundo deve comprar a participação da Advent e, se sim, a que preço e com qual plano de criação de valor?

**O diagnóstico.** A Tigre tem uma vantagem real no **balcão** (marca, maior rede do setor, frete menor onde tem fábrica) e cobra
por ela. Essa mesma política de preço a deixa de fora dos canais que mais cresceram, **saneamento e incorporadoras**, onde a compra é
por cotação. Fora do Brasil, o valor está preso em dois problemas de execução: uma operação andina que não remunera o capital e uma
operação americana que perdeu clientes por atraso de entrega, não por falta de mercado.

**As três teses.**

| Tese | O que fazemos | Por que funciona | Número-chave |
|---|---|---|---|
| **I · América do Sul** | Liquidar o Peru e comprar três fábricas na Argentina e no Paraguai | O Peru não remunera o capital; os alvos saem por menos da metade do múltiplo da Tigre | R$ 647 mi de valor criado com R$ 19 mi de caixa do grupo |
| **II · EUA** | Corrigir a execução da Tigre USA: portfólio, prazo de entrega, estoque e venda cruzada | Há fábrica e mercado; o que falhou foi a operação | EBITDA de −US$ 1,1 mi para US$ 12,6 mi, sem fábrica nova |
| **III · Brasil** | Cortar 6% do preço só em saneamento e incorporadoras | Margem de contribuição de 52,8%: basta 12,8% a mais de volume para empatar | Ganho cabe na capacidade que a Tigre já tem |

**O deal.** Operação 100% secundária, sem dívida de aquisição: R$ 1.600 mi por 25%, equity de 100% de R$ 6,4 bi, EV de R$ 7,33 bi.
O fundo fica com 2 dos 6 assentos no conselho. Saída em 2030, por recompra da família ou venda a um estratégico.

**A crítica que fizemos a nós mesmos.** O preço fica 56% acima do valor standalone, então **o retorno depende da execução**. O deck
estressou só o múltiplo de saída. Depois da banca, estressamos a execução: com as teses atrasando dois anos, a TIR cai para 20,9% no
caso base e 17,6% no bear ([seção 5](#5-análise-reproduzível-o-deck-recalculado-e-estressado)).

A explicação completa, com os racionais, as fontes e os riscos, está em **[Tese.md](Tese.md)**.

---

## 2. A tese em números

<p align="center"><img src="docs/img/g01_cascata_tir.png" width="90%" alt="Cascata da TIR: standalone 16,4% até 25,4% com as três teses"></p>

| Métrica | Valor | Tipo |
|---|---:|---|
| Cheque do fundo (25%) | R$ 1.600 mi | premissa do deal |
| EV/EBITDA 2026E de entrada | 8,4x (8,2x LTM) | cálculo |
| Prêmio sobre o valor standalone (football field) | 56% | cálculo |
| TIR · MOIC no caso base (saída em 2030 a 8,4x) | **25,4% · 2,25x** | projeção |
| TIR no bear · bull (saída a 7,5x · 9,5x) | 21,9% · 29,1% | projeção |
| TIR sem as teses, pagando o mesmo preço | 16,4% | projeção |
| Contribuição para a TIR: LATAM · EUA · Brasil · dividendo incremental | +2,3 · +2,7 · +3,0 · +1,1 p.p. | projeção |
| TIR da Advent aceitando a proposta (2022 → 2026) | 19,9% nominal · 14,3% real · 1,76x | cálculo |
| Mediana do Monte Carlo de execução (20.000 cenários) | TIR de 21,8% · P(TIR < 20%) = 18,8% | simulação |

Todos os números acima são recalculados pelo script
[`01_reconcilia_retornos.py`](analise_reproduzivel/01_reconcilia_retornos.py) e conferidos célula a célula contra o Excel; os da
simulação vêm de [`03_estresse_das_teses.py`](analise_reproduzivel/03_estresse_das_teses.py).

---

## 3. O deck, slide a slide

O PDF tem 28 slides de conteúdo e o slide de Q&A. Cada slide responde a uma pergunta; a tabela diz qual, e onde a
[Tese.md](Tese.md) aprofunda o raciocínio.

> Nas imagens dos slides deste README, os nomes de pessoas entrevistadas foram omitidos e a foto da entrevista do slide 18 foi
> pixelada ([`05_gera_figuras.py`](analise_reproduzivel/05_gera_figuras.py) faz isso na renderização, sem alterar o PDF).

| # | Slide | O que prova | Na Tese.md |
|---:|---|---|---|
| 1 | Capa | — | — |
| 2 | Sumário executivo | A recomendação, as três teses e o retorno em uma página | [§1](Tese.md#1-a-tese-em-uma-página) |
| 3 | Agenda | Setor e Tigre → dinâmica competitiva → alavancas de valor → deal | — |
| 4 | O setor de tubos e conexões no Brasil | Mercado de quase R$ 11 bi que parou de crescer em 2021 e vende 80% para a construção | [§3](Tese.md#3-o-setor-um-mercado-que-parou-de-crescer) |
| 5 | Tigre, at-a-glance | O retrato da companhia: receita, margens, geografia e controle | [§4.1](Tese.md#41-o-retrato-slide-5) |
| 6 | Pricing power | A Tigre cobra mais sem perder o cliente do balcão (pesquisa de preço e de preferência) | [§4.2](Tese.md#42-a-vantagem-preço-mais-alto-sem-perder-o-cliente-slides-6-e-7) |
| 7 | A maior rede do setor, limitada pelo frete | Tubo é barato e volumoso: a rede só rende perto da fábrica | [§4.2](Tese.md#42-a-vantagem-preço-mais-alto-sem-perder-o-cliente-slides-6-e-7) |
| 8 | Rede internacional fraca | A região andina dá retorno negativo, o Centro-Sul é positivo e os EUA encolhem | [§4.3](Tese.md#43-onde-o-modelo-falha) |
| 9 | Teses de investimento | As três teses, uma para cada fraqueza | [§5](Tese.md#5-das-fraquezas-às-teses-o-raciocínio) |
| 10 | Divisória · Tese I | — | — |
| 11 | América do Sul: duas regiões com economias opostas | O Centro-Sul remunera o capital; os Andes não | [§6.1](Tese.md#61-diagnóstico-duas-regiões-com-economias-opostas-slide-11) |
| 12 | Saída do Peru | Liquidar devolve R$ 219 mi de caixa; manter não chega ao EBITDA que remunera o capital nem em 2035 | [§6.2](Tese.md#62-passo-1--sair-do-peru-slide-12) |
| 13 | Divisória · Tese I, passo 2 | — | — |
| 14 | Três fábricas no Centro-Sul | Alvos a 3,5x EBITDA, menos da metade do múltiplo da Tigre | [§6.3](Tese.md#63-passo-2--comprar-três-fábricas-no-centro-sul-slides-14-e-15) |
| 15 | R$ 647 mi de valor com R$ 19 mi de caixa | A conta da tese LATAM, do caixa do Peru ao EBITDA adicionado | [§6.3](Tese.md#63-passo-2--comprar-três-fábricas-no-centro-sul-slides-14-e-15) |
| 16 | Divisória · Tese II | — | — |
| 17 | A Dura dobrou a escala, mas a receita recua | Fábricas, produtos e canais da Tigre USA desde a aquisição | [§7.1](Tese.md#71-diagnóstico-a-queda-começou-fora-da-fábrica-e-continuou-dentro-dela-slides-17-e-18) |
| 18 | A queda começou fora da fábrica | Preço e mercado abriram a queda; a execução explica por que ela continuou | [§7.1](Tese.md#71-diagnóstico-a-queda-começou-fora-da-fábrica-e-continuou-dentro-dela-slides-17-e-18) |
| 19 | Alavancas operacionais | Portfólio, prazo, estoque e venda cruzada levam o EBITDA a US$ 12,6 mi | [§7.2](Tese.md#72-as-alavancas-slide-19) |
| 20 | Divisória · Tese III | — | — |
| 21 | O prêmio da Tigre custa o crescimento do B2B | Saneamento e incorporadoras cresceram mais de um terço sem a Tigre | [§8.1](Tese.md#81-diagnóstico-o-prêmio-custa-o-crescimento-do-b2b-slide-21) |
| 22 | O análogo da Supreme Industries | Uma líder de marca que trocou preço por volume | [§8.2](Tese.md#82-o-análogo-a-supreme-industries-na-índia-slide-22) |
| 23 | O ganho cabe na fábrica que já temos | A captura fecha em dois anos e ainda sobra capacidade | [§8.3](Tese.md#83-a-economia-do-corte) |
| 24 | Football field | O preço de entrada fica 56% acima do valor standalone | [§9.1](Tese.md#91-valuation-pagamos-pelas-teses-slide-24) |
| 25–26 | Estrutura da transação | Participação, conselho, cheque, múltiplo e prêmio; por que a Advent aceita | [§9.2](Tese.md#92-estrutura-por-que-a-advent-aceita-slides-25-e-26) |
| 27 | Resultado da entrada do fundo | TIR de 25,4% com as três teses; caixa fecha 2030 acima do nível de entrada | [§9.3](Tese.md#93-retorno-do-fundo-slides-27-e-28) |
| 28 | Estratégia de saída | Recompra pela família (compradora natural com 75%) ou venda a estratégico | [§9.4](Tese.md#94-saída-slide-28) |
| 29 | Q&A | — | — |

<details>
<summary><b>Galeria: todos os slides em miniatura</b> (clique para abrir)</summary>
<br>

| | | |
|:---:|:---:|:---:|
| <img src="docs/img/slides/slide_01.jpg" width="100%"><br>1 · Capa | <img src="docs/img/slides/slide_02.jpg" width="100%"><br>2 · Sumário executivo | <img src="docs/img/slides/slide_03.jpg" width="100%"><br>3 · Agenda |
| <img src="docs/img/slides/slide_04.jpg" width="100%"><br>4 · Setor | <img src="docs/img/slides/slide_05.jpg" width="100%"><br>5 · Tigre at-a-glance | <img src="docs/img/slides/slide_06.jpg" width="100%"><br>6 · Pricing power |
| <img src="docs/img/slides/slide_07.jpg" width="100%"><br>7 · Rede e frete | <img src="docs/img/slides/slide_08.jpg" width="100%"><br>8 · Rede internacional | <img src="docs/img/slides/slide_09.jpg" width="100%"><br>9 · Teses |
| <img src="docs/img/slides/slide_10.jpg" width="100%"><br>10 · Divisória | <img src="docs/img/slides/slide_11.jpg" width="100%"><br>11 · América do Sul | <img src="docs/img/slides/slide_12.jpg" width="100%"><br>12 · Saída do Peru |
| <img src="docs/img/slides/slide_13.jpg" width="100%"><br>13 · Divisória | <img src="docs/img/slides/slide_14.jpg" width="100%"><br>14 · Três fábricas | <img src="docs/img/slides/slide_15.jpg" width="100%"><br>15 · Valor criado LATAM |
| <img src="docs/img/slides/slide_16.jpg" width="100%"><br>16 · Divisória | <img src="docs/img/slides/slide_17.jpg" width="100%"><br>17 · Tigre USA | <img src="docs/img/slides/slide_18.jpg" width="100%"><br>18 · A queda dos EUA |
| <img src="docs/img/slides/slide_19.jpg" width="100%"><br>19 · Alavancas EUA | <img src="docs/img/slides/slide_20.jpg" width="100%"><br>20 · Divisória | <img src="docs/img/slides/slide_21.jpg" width="100%"><br>21 · Prêmio × B2B |
| <img src="docs/img/slides/slide_22.jpg" width="100%"><br>22 · Supreme | <img src="docs/img/slides/slide_23.jpg" width="100%"><br>23 · Capacidade | <img src="docs/img/slides/slide_24.jpg" width="100%"><br>24 · Football field |
| <img src="docs/img/slides/slide_25.jpg" width="100%"><br>25 · Estrutura | <img src="docs/img/slides/slide_26.jpg" width="100%"><br>26 · Estrutura (Advent) | <img src="docs/img/slides/slide_27.jpg" width="100%"><br>27 · Retorno |
| <img src="docs/img/slides/slide_28.jpg" width="100%"><br>28 · Saída | <img src="docs/img/slides/slide_29.jpg" width="100%"><br>29 · Q&A | |

</details>

---

## 4. O modelo em Excel, aba a aba

O workbook está organizado em quatro blocos, separados por abas divisórias (`>>`). Toda aba segue a mesma convenção: coluna de
unidade, anos realizados com sufixo **A** e projetados com **E**, entradas em azul sobre fundo amarelo, vínculos em verde e
cálculos em preto. No **Painel de Controle** escolhe-se o cenário (bear, base ou bull) e liga-se ou desliga-se cada tese; a escolha
se propaga para todo o modelo e o painel devolve a TIR, o MOIC e a alavancagem na saída.

| Bloco | Abas | Para que serve |
|---|---|---|
| Entrada | `Capa` · `Painel de Controle` | Seletor de cenário, chave liga/desliga de cada tese e o resultado (TIR, MOIC, alavancagem na saída) |
| **Deal** | `Deal e Retornos` · `Football Field` · `Multiplos InFinance vs Standal` · `Múltiplos InFinance` · `Múltiplos Standalone` | Premissas do deal (participação, anos de entrada e saída, múltiplos por cenário, covenant), estrutura da transação, fluxo do fundo, TIR e MOIC, cascata por tese e por alavanca, sensibilidades, decisão da Advent, valuation por metodologia e múltiplos com e sem as teses |
| **Modelo** | `Modelo InFinance` · `DCF InFinance` · `Modelo Standalone` · `DCF Standalone` · `Macro` · `WACC` | Projeção consolidada de 2022A a 2035E com e sem as teses, DCF de cada caso, premissas macroeconômicas e custo de capital |
| **Tese Brasil** | `Build Up Brasil InFinance` · `Ganho de Share Brasil` · `Build Up Brasil Standalone` · `Investimento por Driver` | Receita do Brasil por driver de demanda, corte de preço no B2B, ganho de share e investimento associado |
| **Tese EUA** | `Build Up EUA InFinance` · `Build Up EUA Standalone` · `EUA Premissas` · `EUA Contas` | Ponte do EBITDA da Tigre USA alavanca a alavanca, em US$ e em R$ |
| **Tese LATAM** | `Build Up LATAM InFinance` · `LATAM Contas` · `Build Up LATAM Standalone` | Caixa da saída do Peru, receita e EBITDA dos alvos, preço de compra, sinergia e valor criado |

### Prints das abas principais

<details open>
<summary><b>Painel de Controle</b>: cenário, teses ligadas e o resultado</summary>
<br>
<p align="center"><img src="docs/img/excel/x01_painel_de_controle.png" width="80%" alt="Aba Painel de Controle"></p>
</details>

<details>
<summary><b>Deal e Retornos</b>: estrutura, fluxo do fundo, TIR por tese e por alavanca</summary>
<br>
<p align="center"><img src="docs/img/excel/x02_deal_e_retornos.png" width="100%" alt="Aba Deal e Retornos, parte superior"></p>
</details>

<details>
<summary><b>Deal e Retornos · sensibilidades</b>: TIR e MOIC por ano e múltiplo de saída, e a TIR da Advent se recusar</summary>
<br>
<p align="center"><img src="docs/img/excel/x03_sensibilidades.png" width="70%" alt="Grades de sensibilidade da aba Deal e Retornos"></p>
</details>

<details>
<summary><b>Modelo InFinance</b>: a projeção consolidada com as três teses</summary>
<br>
<p align="center"><img src="docs/img/excel/x09_modelo_infinance.png" width="90%" alt="Aba Modelo InFinance"></p>
</details>

<details>
<summary><b>Build Up Brasil InFinance</b>: a receita do Brasil por driver</summary>
<br>
<p align="center"><img src="docs/img/excel/x05_build_up_brasil.png" width="100%" alt="Aba Build Up Brasil InFinance"></p>
</details>

<details>
<summary><b>Ganho de Share Brasil</b>: o corte de preço e o volume de breakeven</summary>
<br>
<p align="center"><img src="docs/img/excel/x06_ganho_de_share.png" width="60%" alt="Aba Ganho de Share Brasil"></p>
</details>

<details>
<summary><b>EUA Contas</b>: a ponte do EBITDA da Tigre USA</summary>
<br>
<p align="center"><img src="docs/img/excel/x07_eua_contas.png" width="70%" alt="Aba EUA Contas"></p>
</details>

<details>
<summary><b>LATAM Contas</b>: do caixa do Peru ao valor criado</summary>
<br>
<p align="center"><img src="docs/img/excel/x08_latam_contas.png" width="55%" alt="Aba LATAM Contas"></p>
</details>

---

## 5. Análise reproduzível: o deck recalculado e estressado

A pasta [`analise_reproduzivel/`](analise_reproduzivel/) é um pacote Python pequeno (`tigre_pe`) que lê o Excel publicado, recalcula
**todos** os números de retorno do deck e os confere contra as células do modelo. Ela existe por dois motivos:

1. **Prova de que o modelo fecha.** Se a TIR do slide 27 não sair do fluxo de caixa, algum número do deck está errado. Aqui,
   207 conferências célula a célula batem com diferença máxima da ordem de 10⁻¹³.
2. **O teste que o deck não fez.** O bear e o bull do deck mudam **só o múltiplo de saída**; a execução das teses fica fixa em 100%.
   Como o preço de entrada depende das teses, o risco relevante é de execução. Os scripts 02 e 03 estressam esse risco.

| Script | O que faz | Confere com o Excel |
|---|---|---|
| [`01_reconcilia_retornos.py`](analise_reproduzivel/01_reconcilia_retornos.py) | Fluxo do fundo, TIR, MOIC, TIR real, cascata por tese, ponte e TIR por alavanca, bear e bull, retorno da Advent | 20 de 20 |
| [`02_sensibilidades.py`](analise_reproduzivel/02_sensibilidades.py) | Grades ano × múltiplo (TIR e MOIC do fundo, TIR da Advent) e duas que o deck não mostra: TIR sem as teses e prêmio de execução | 147 células |
| [`03_estresse_das_teses.py`](analise_reproduzivel/03_estresse_das_teses.py) | Tornado por tese, execução × múltiplo, atraso, execução mínima para 20% e Monte Carlo com correlação de Spearman | extremos do modelo reduzido |
| [`04_contas_das_teses.py`](analise_reproduzivel/04_contas_das_teses.py) | Livro-razão das três teses (LATAM, EUA, Brasil) e a grade de breakeven do corte de preço | 15 linhas + 25 células |
| [`05_gera_figuras.py`](analise_reproduzivel/05_gera_figuras.py) | Renderiza os slides e gera os gráficos `g01`–`g09` desta página e da Tese.md | — |
| [`tests/`](analise_reproduzivel/tests/) | 27 testes `pytest`: matemática financeira com casos de borda e a reconciliação inteira | — |

**Como o estresse funciona.** Um modelo reduzido escreve cada série (EBITDA, dívida líquida, dividendos) como
`standalone + x_LATAM·Δ_LATAM + x_EUA·Δ_EUA + x_Brasil·Δ_Brasil`, em que `x` é a fração executada de cada tese e Δ é o incremental
que o Excel atribui a ela. Com `x = 0` o modelo reproduz exatamente o standalone (16,36%); com `x = 1`, exatamente o caso base (25,38%).
Um atraso desloca o incremental no tempo. O Monte Carlo sorteia a execução de cada tese numa Beta(4,2) (média de 67%), o atraso em
{0, 1, 2} anos com probabilidades {50%, 35%, 15%} e o múltiplo de saída numa triangular entre o bear e o bull do deck. Todas as
premissas ficam num dicionário no topo do script e podem ser trocadas.

<table>
<tr>
<td width="50%"><img src="docs/img/g05_estresse.png" alt="TIR por execução das teses e múltiplo de saída"></td>
<td width="50%"><img src="docs/img/g06_monte_carlo.png" alt="Distribuição da TIR no Monte Carlo"></td>
</tr>
<tr>
<td><b>Execução × múltiplo.</b> No bear, a TIR só passa de 20% com 77% das teses executadas; com dois anos de atraso, com 98%.</td>
<td><b>Monte Carlo (20.000 cenários).</b> P5 18,5% · mediana 21,8% · P95 25,1%. Chance de TIR abaixo de 20%: 18,8%. MOIC mediano de 2,03x.</td>
</tr>
<tr>
<td><img src="docs/img/g02_ponte_valor.png" alt="Ponte de valor por alavanca"></td>
<td><img src="docs/img/g03_grade_tir.png" alt="Grade de TIR por ano e múltiplo de saída"></td>
</tr>
<tr>
<td><b>Ponte de valor.</b> R$ 1.600 mi viram R$ 3.595 mi: +1.499 de geração de EBITDA, −362 de alavancagem e +859 de dividendos; zero de múltiplo.</td>
<td><b>Ano × múltiplo de saída.</b> A grade do deck, recalculada e conferida nas 49 células.</td>
</tr>
<tr>
<td><img src="docs/img/g07_advent.png" alt="Decisão da Advent: aceitar ou recusar"></td>
<td><img src="docs/img/g04_football_field.png" alt="Football field"></td>
</tr>
<tr>
<td><b>A decisão da Advent.</b> Aceitar rende 19,9% a.a.; recusar só supera isso em 10 de 49 combinações, todas com saída a 9,4x ou mais.</td>
<td><b>Football field.</b> O preço de entrada contra as faixas de valor de cada metodologia.</td>
</tr>
<tr>
<td><img src="docs/img/g08_ebitda_teses.png" alt="EBITDA incremental por tese"></td>
<td><img src="docs/img/g09_corte_preco.png" alt="Breakeven do corte de preço"></td>
</tr>
<tr>
<td><b>EBITDA por tese.</b> O EBITDA standalone e o incremental de cada tese até a saída.</td>
<td><b>Breakeven do corte de preço.</b> Volume extra = corte / (margem − corte): com 6% de corte e 52,8% de margem de contribuição, 12,8%.</td>
</tr>
</table>

**O que o estresse mudou na leitura da tese.** O múltiplo de saída explica mais da variação da TIR (Spearman +0,72) do que qualquer
tese isolada, mas o **atraso** vem logo atrás (−0,53). A tese sobrevive a execução parcial no caso base (38% de execução já dão 20%)
e quase nunca fica abaixo do standalone (0,1% dos cenários abaixo de 16,4%), mas o MOIC fica abaixo de 2x em 40% dos cenários. A leitura completa está na
[Tese.md, seção 10](Tese.md#10-estresse-das-teses-o-teste-que-o-deck-não-fez).

---

## Código

A pasta [`codigo/`](codigo/) reúne **81 scripts Python** (mais um PowerShell) que escrevemos durante o projeto para coletar dados
públicos, construir as teses, desenhar os mapas e auditar o próprio trabalho. Eles não foram escritos para este repositório: são as
ferramentas de trabalho do grupo, saneadas para publicação (caminhos locais removidos, a raiz encontrada a partir da `Tese.md`).

> **Importante.** A maior parte desses scripts depende de bases brutas que **não** redistribuímos aqui (demonstrações em PDF,
> extrações de bases públicas, planilhas intermediárias e a versão de trabalho do modelo). Eles estão publicados para mostrar
> **como** cada número foi produzido, não para rodar de ponta a ponta neste repositório. O que roda aqui, do zero, é a
> [análise reproduzível](#5-análise-reproduzível-o-deck-recalculado-e-estressado).

### Fontes de dados públicos usadas pelo código

| Fonte | Acesso | Usada para |
|---|---|---|
| CVM · DFP e ITR da Tigre | PDF, extração por `pymupdf` | Demonstrações consolidadas 2021–2T26 |
| SEC EDGAR · XBRL `companyfacts` | API pública | Pares listados nos EUA (Advanced Drainage Systems, Atkore) |
| Compras.gov.br · Pesquisa de Preço | API pública | Preço do tubo de PVC em compras públicas, por marca |
| Receita Federal · CNPJ (via BrasilAPI) | API pública | Unidades da Tigre e fábricas de concorrentes |
| IBGE · SIDRA (Censo 2022, PNAD Contínua, PMC, PIM-PF, Censo Agro 2017) | API pública | Inadequação habitacional, varejo de materiais, produção de tubos, irrigação |
| SINISA / SNIS e Painel Saneamento Brasil | Planilhas e séries públicas | Cobertura, investimento e prestadores de água e esgoto por município |
| Fundação João Pinheiro | Publicação | Déficit e inadequação habitacional |
| OSRM | Serviço público de rotas | Distância rodoviária das fábricas até a demanda |
| BLS / FRED | API pública | Construção e mercado nos EUA |
| Publicações legais de concorrentes e releases da Orbia | PDF e planilhas | Krona e Orbia (Wavin/Amanco) |

### Catálogo por pasta

<details open>
<summary><b><code>coleta_e_extracao/</code></b> · 13 scripts: tirar dado de PDF, API e cadastro público</summary>

| Script | O que faz |
|---|---|
| `extract_pdf.py` | Extrator de texto de PDF com mapa de títulos por página e intervalo de páginas |
| `extrai_cvm.py` | Lê as demonstrações consolidadas no formato padrão CVM (DFP 2025, ITR 1T26 e 2T26) linha a linha |
| `extrai_auditado.py` | Lê as DFPs auditadas de 2021 e 2022 (consolidado), separando o número da nota explicativa |
| `p1_peers_sec_xbrl.py` | Puxa dados anuais de 10-K de pares americanos pela API XBRL da SEC, só fatos de 10-K anuais |
| `p1_unidades_cnpj.py` | Gera as ordens de CNPJ de cada raiz, calcula o dígito verificador (módulo 11) e consulta o cadastro |
| `p3_cnpj_concorrentes.py` | Confirma no cadastro de CNPJ as fábricas de concorrentes no Norte e Nordeste |
| `p3_licitacoes_pvc.py` | Preço do tubo de PVC em compras públicas homologadas, por marca vencedora |
| `p3_distancia_frete.py` | Distância rodoviária (OSRM) das plantas até a demanda, ponderada pela população do Censo |
| `p13_extrai_krona.py` | Série 2020–2025 da Krona a partir das publicações legais, conferindo cada número no texto do PDF e fechando as identidades contábeis |
| `p13_extrai_orbia.py` | Consolidado e segmento Building & Infrastructure da Orbia (Wavin/Amanco), 2020–1S26, com conferência cruzada |
| `e4_p3_mercado_e_volume.py` | Mercado de tubos × volume da Tigre e sensibilidade a Selic e desemprego (IBGE PIM-PF e séries do BCB) |
| `f18_captura_demanda.py` | Separa necessidade social de demanda habitacional financiada (contratações do MCMV por município) |
| `gerar_base.py` | Gera a base de dados única do projeto a partir de dados versionados no próprio script |

</details>

<details>
<summary><b><code>analises_brasil/</code></b> · 13 scripts: o motor da Tese Brasil</summary>

| Script | O que faz |
|---|---|
| `engine.py` | Motor que replica o DCF do modelo do grupo, com modos alternativos de custo (IPCA, % da receita, resina) |
| `cenarios.py` | Bateria de cenários sobre o motor validado |
| `retornos.py` | Caso do patrocinador: EBITDA com as três teses, desalavancagem, TIR e MOIC |
| `f52_autoconstrucao_regional.py` | Autoconstrução e reforma por região e UF (FJP, PNAD, PMC, frete por player) |
| `f53_modelo_autoconstrucao.py` | Modelo de retorno 2026–2033 da autoconstrução; uma especificação gera o cálculo, as operações do Excel e a conferência |
| `f54_irrigacao_regional.py` | Irrigação por região a partir do Censo Agro 2017 por município e método |
| `f55_modelo_irrigacao.py` | Modelo de retorno da irrigação (PVC-O pelos integradores) |
| `f56_build_up_brasil.py` | Build-up da receita Brasil 2025A–2033E por driver e região: volume, ociosidade, COGS, frete e repasse de preço |
| `f57_tese_brasil_final.py` | Tese Brasil consolidada, sensibilidades do conjunto e ponte para o retorno do fundo |
| `f59_share_build_up_uf.py` | Share da Tigre por cadeias de proxies e build-up da receita por driver, UF e ano |
| `f60_tese_brasil_fechamento.py` | Fechamento: receita, COGS e margem bruta por ano e região, ancorados no 1S26 e no ciclo da resina, com VPL, cenários e tornado |
| `figuras.py` · `relatorio.py` | Figuras em 300 dpi e o relatório em PDF do diagnóstico de valuation |

</details>

<details>
<summary><b><code>analises_saneamento/</code></b> · 21 scripts: o mercado de saneamento até 2033</summary>

| Script | O que faz |
|---|---|
| `p1_baixa_painel_series.py` · `p1_extrai_sinisa_uf.py` · `p1_ibge_pnad_censo.py` | Séries por UF do Painel Saneamento Brasil, planilhas do SINISA e PNAD/Censo 2022 organizados em formato longo |
| `p1_relogio_2033.py` | O "relógio de 2033": ritmo de cobertura de cada UF contra a meta do Marco Legal |
| `p1_mapas_sse.py` · `p2_mapas.py` · `p3_mapas.py` · `p4_mapas_cobertura.py` | Mapas municipais de déficit de esgoto e água, operadores, investimento per capita e demanda de tubo, com as fábricas |
| `p2_sinisa_municipal.py` · `p2_matriz_demanda_dinheiro.py` | Quem presta o serviço em cada município, quanto investe e a matriz demanda × dinheiro por UF |
| `p3_demanda_tubo.py` | Do capex ao tubo: toneladas por UF, comprador, ano, uso, material e diâmetro, por três contas que precisam se encontrar |
| `p3_frete_distancias.py` | Distância ponderada pela demanda até a fábrica mais próxima de cada player, com frete calibrado |
| `p3_licitacoes_saneamento.py` | Quem vence as compras públicas de tubo de saneamento e a que preço |
| `p3_matriz_comprador.py` | Matriz UF × comprador com teste de sensibilidade do ranking aos pesos |
| `p4_*.py` (5 scripts) | Investimento em água e esgoto por UF, por ano, público × privado e rede × tratamento |
| `f40_build_up_receita.py` · `aplica_ops_com.ps1` | Build-up da receita de saneamento e aplicação das operações no Excel via COM |

</details>

<details>
<summary><b><code>analises_eua/</code></b>, <b><code>analises_autoconstrucao/</code></b> e <b><code>analises_incorporadoras/</code></b> · 8 scripts</summary>

| Script | O que faz |
|---|---|
| `analises_eua/f50_modelo_retorno_eua.py` | Modelo incremental do turnaround da Tigre USA, 2026–2033: três decisões, cinco alavancas |
| `analises_eua/p1_mercado_operacao_e_mapas.py` | Bases derivadas, validações e mapas diagnósticos dos EUA (BLS/FRED) |
| `analises_eua/p1b_mapas_demanda_eua.py` | Mapas de demanda, funding, canal e cobertura de estoque, sem somar proxies incompatíveis |
| `analises_autoconstrucao/f44_build_up_autoconstrucao.py` | Build-up de reforma e autoconstrução no Sul e Sudeste, reconciliando três abordagens de mercado |
| `analises_autoconstrucao/f45_historico_pmc.py` · `f45_demanda_canais_mapas.py` | Histórico da Pesquisa Mensal de Comércio e mapas de demanda por canal |
| `analises_autoconstrucao/f46_deficit_funding_mapas.py` | Déficit habitacional × funding por região |
| `analises_incorporadoras/f41_build_up_incorporadoras.py` | Build-up da receita com incorporadoras |

</details>

<details>
<summary><b><code>mapas/</code></b> · 8 scripts: geografia da oferta e da demanda</summary>

| Script | O que faz |
|---|---|
| `_comum.py` | Malha de UFs do IBGE e buffer geodésico de raio econômico (`pyproj.Geod`, em km e não em graus) |
| `mapa1_fabricas.py` | Fábricas da Tigre, Krona e Amanco |
| `mapa2_inadequacao.py` · `mapa3_deficit.py` | Inadequação habitacional (Censo 2022, por município) e déficit habitacional (FJP, por UF) |
| `mapa4_saneamento.py` · `mapa5_agro.py` | Déficit de rede de água e área irrigada relevante para PVC |
| `mapa6_dura.py` | EUA: plantas da Dura, concorrentes e canais com raio econômico |
| `scatter_uf_demanda.py` | Estados posicionados em déficit relativo × absoluto |

</details>

<details>
<summary><b><code>validadores/</code></b> · 15 scripts: o projeto auditando a si mesmo</summary>

| Script | O que confere |
|---|---|
| `p17_audita_demonstracoes.py` | DRE, balanço e fluxo de caixa do Excel contra os filings, conta a conta |
| `f29_confere_saneamento.py` · `f50_confere_modelo_eua.py` · `f53_…` · `f55_…` · `f57_…` · `f59_…` · `f60_…` | Cada aba de tese do Excel contra o motor em Python que a gerou, com regressão nas outras abas |
| `f49_confere_benchmarks_eua.py` · `f_ganho_share_confere.py` | Benchmarks dos EUA e a aba de ganho de share |
| `valida_story_excel.py` | Todo gráfico do roteiro aponta para uma célula do Excel que existe e tem o valor citado |
| `p6_qa_storytelling.py` · `conta_estrutura.py` | Estrutura do roteiro: slides, gráficos, blocos obrigatórios por slide e limite de caracteres |
| `p4_estetica.py` · `f42_mede_titulos.py` | Regras de estética do deck e tamanho dos títulos |

</details>

<details>
<summary><b><code>auditoria_excel_pe/</code></b> · 3 scripts: inspeção não destrutiva de workbooks</summary>

| Script | O que faz |
|---|---|
| `inventario_universal.py` | Inventário de todos os arquivos Excel (inclusive formatos legados), com hash e limitações declaradas |
| `extrai_formulas_chave.py` | Extrai as fórmulas-chave com os rótulos de contexto, sem editar o arquivo |
| `audita_cache_workbooks.py` | Compara a fórmula crua com o valor salvo em cache, sem recalcular |

</details>

### Uso de inteligência artificial

O projeto usou o **Claude Code** como par de programação, revisor e auditor. A regra foi sempre a mesma: **nenhum número entra no
deck se um script ou uma fonte não o reproduz**. A IA escreveu e revisou código, conferiu o roteiro contra o Excel e apontou
inconsistências; as decisões de tese, as premissas e o julgamento sobre o que apresentar foram do grupo. Os validadores acima são o
mecanismo que impede que um erro, humano ou da IA, chegue ao slide.

---

## 7. Método e controle de qualidade

- **Hierarquia de fontes.** Demonstração auditada → ITR → Formulário de Referência → materiais da companhia → bases públicas e
  associações setoriais → imprensa. Quando duas fontes divergem, vale a de cima.
- **Separação epistemológica.** Cada afirmação é rotulada como fato, cálculo, premissa, estimativa ou projeção. Número sem fonte
  vira lacuna declarada.
- **Rastreabilidade.** O roteiro de cada slide trazia a célula do Excel que sustenta cada número; um validador confere que a célula
  existe e tem o valor citado.
- **Reconciliação independente.** Cada tese foi construída num motor em Python e conferida contra a aba do Excel que ela gerou; o
  retorno do fundo é recalculado do zero na [análise reproduzível](#5-análise-reproduzível-o-deck-recalculado-e-estressado).
- **Campo.** Pesquisa de preço de mesmo mix em lojas, formulário de preferência de marca com 30 clientes e profissionais de obra e
  conversas com profissionais do setor. Nenhuma informação não pública entra nos números.
- **Autocrítica.** A [Tese.md, seção 13](Tese.md#13-limitações-divergências-e-errata) registra as limitações e a errata do deck.

---

## 8. Mapa do repositório

```
.
├── README.md                                       este arquivo
├── Tese.md                                         a tese explicada: racionais, números, riscos e errata
├── Tigre l Trainee Private Equity l 2026.2.pdf     o deck apresentado na banca
├── Tigre l Trainee Private Equity l 2026.2.xlsx    o modelo financeiro (29 abas)
├── requirements.txt                                dependências com versão fixada
├── LICENSE                                         MIT (código)
│
├── analise_reproduzivel/                           roda do zero contra o Excel publicado
│   ├── tigre_pe/
│   │   ├── modelo.py        leitura do Excel e âncoras de cada número
│   │   ├── financas.py      VPL, TIR (escalar e vetorizada), MOIC, TIR real
│   │   ├── retornos.py      fluxo do fundo, cascata, ponte, grades, Advent, estresse, Monte Carlo
│   │   ├── teses.py         contas das teses LATAM, EUA e Brasil
│   │   └── saida.py         tabelas, conferências e CSVs
│   ├── 01_reconcilia_retornos.py
│   ├── 02_sensibilidades.py
│   ├── 03_estresse_das_teses.py
│   ├── 04_contas_das_teses.py
│   ├── 05_gera_figuras.py
│   └── tests/               27 testes pytest
│
├── codigo/                                         as ferramentas do projeto (ver seção Código)
│   ├── coleta_e_extracao/   analises_brasil/   analises_saneamento/   analises_eua/
│   ├── analises_autoconstrucao/   analises_incorporadoras/   mapas/
│   ├── validadores/   auditoria_excel_pe/
│   └── paths.py
│
└── docs/img/
    ├── slides/              os 29 slides em JPG
    ├── excel/               prints das abas principais
    └── g01…g09              gráficos da análise reproduzível
```

---

## 9. Como rodar

Requer Python 3.11 ou superior (os testes foram rodados em 3.14) e o `.xlsx` na raiz do repositório.

```bash
git clone https://github.com/lucascruzfinance/Private-Equity-Trainee-InFinance-2026.2.git
cd Private-Equity-Trainee-InFinance-2026.2

python -m venv .venv
# Windows: .venv\Scripts\activate    ·    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

pytest analise_reproduzivel/tests                     # 27 testes
python analise_reproduzivel/01_reconcilia_retornos.py # retorno do deck, conferido célula a célula
python analise_reproduzivel/02_sensibilidades.py      # grades ano × múltiplo, sem as teses e Advent
python analise_reproduzivel/03_estresse_das_teses.py  # tornado, atraso, execução mínima e Monte Carlo
python analise_reproduzivel/04_contas_das_teses.py    # livro-razão das três teses
python analise_reproduzivel/05_gera_figuras.py        # regenera docs/img (use --sem-slides para pular os slides)
```

Cada script imprime as tabelas no terminal, grava CSVs em `analise_reproduzivel/saidas/` (ignorada pelo git) e termina com código
de saída diferente de zero se alguma conferência falhar. O Excel é lido em modo somente leitura e nunca é alterado.

---

## 10. Glossário

| Termo | Significado |
|---|---|
| **TIR** | Taxa interna de retorno: a taxa que zera o valor presente dos fluxos do fundo |
| **MOIC** | Múltiplo do capital investido: total recebido ÷ total investido |
| **EV / EBITDA** | Valor da firma (equity + dívida líquida) dividido pelo EBITDA; o "preço" de uma empresa em múltiplo |
| **LTM · 2026E** | Últimos doze meses · ano projetado (E de *estimated*); A indica ano realizado |
| **Standalone** | A Tigre sem as teses do fundo, como ela seguiria sozinha |
| **Operação secundária** | O dinheiro vai para o acionista vendedor (a Advent), não para a companhia |
| **Football field** | Gráfico que compara o preço pago com as faixas de valor de cada metodologia de valuation |
| **Cascata da TIR** | Decomposição da TIR do fundo na contribuição de cada tese |
| **Balcão · B2B** | Venda pulverizada no varejo de materiais · venda por cotação a construtoras, concessionárias e governo |
| **Breakeven de volume** | Aumento de volume que compensa um corte de preço: corte ÷ (margem − corte) |
| **Monte Carlo** | Simulação que sorteia milhares de cenários para ver a distribuição do resultado |
| **Spearman** | Correlação por posto: mede quanto cada variável sorteada move o resultado |

---

## 11. Limitações

- **A Tigre é uma companhia fechada.** Os números históricos vêm das demonstrações publicadas; tudo o que é projeção, proxy setorial
  ou comparável está rotulado como tal no Excel e na Tese.md.
- **O caso é acadêmico.** A estrutura da transação, a saída da Advent e as propostas descritas fazem parte do enunciado do
  programa, não de uma negociação real.
- **O modelo reduzido do estresse é linear** nas teses: ele reproduz exatamente os dois extremos do Excel, mas os pontos
  intermediários são uma aproximação. As distribuições do Monte Carlo são premissas, não estimativas calibradas.
- **O código de [`codigo/`](codigo/) depende de bases brutas não publicadas** e não roda de ponta a ponta aqui.
- A lista completa de limitações, divergências entre fontes e a errata do deck está na
  [Tese.md, seção 13](Tese.md#13-limitações-divergências-e-errata).

---

## 12. Equipe, aviso legal e licença

**Equipe.** Guilherme Len, Lucas Cruz e Ricardo Castro, com gerência de Thiago Nogueira · Trainee InFinance de Private Equity, 2026.2.

**Aviso legal.** Material produzido para fins educacionais, dentro de um programa de formação. Não é recomendação de investimento,
oferta ou solicitação de compra ou venda de qualquer ativo. A Tigre S.A. e a Advent International não participaram da elaboração
deste material e não o endossam. Os números de mercado e de terceiros pertencem às respectivas fontes, citadas em cada slide e aba.

**Licença.** O código deste repositório é distribuído sob a [licença MIT](LICENSE). O deck, o modelo e os textos são de autoria do
grupo e podem ser citados com atribuição.
