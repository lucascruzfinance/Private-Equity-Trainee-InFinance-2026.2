# Tigre S.A. · Tese de Private Equity

**Compra secundária de 25% da Tigre, a maior fabricante de tubos e conexões de PVC do Brasil, com três teses de criação
de valor e saída em 2030.** Trabalho final do Trainee de Private Equity do InFinance, semestre 2026.2, apresentado à banca
em 19/11/2026.

> Este documento explica **o que defendemos, por que, como chegamos lá e onde a tese é frágil**. Os números são do deck
> ([PDF na raiz](Tigre%20l%20Trainee%20Private%20Equity%20l%202026.2.pdf)) e do modelo do grupo
> ([Excel na raiz](Tigre%20l%20Trainee%20Private%20Equity%20l%202026.2.xlsx)), e foram recalculados de forma independente em
> Python ([`analise_reproduzivel/`](analise_reproduzivel/)). A seção 10 traz uma análise de estresse feita **depois da banca**,
> que não estava no deck.

**Convenções.** Valores em R$ nominais, sem correção pela inflação. "2026E" = projeção para 2026. Cada afirmação traz o tipo:
**[fato]** reportado pela empresa ou por fonte pública · **[cálculo]** conta nossa sobre fatos · **[premissa]** escolha do
modelo · **[estimativa]** número construído por proxy · **[projeção]** saída do modelo. Slide = página do PDF.

---

## Sumário

1. [A tese em uma página](#1-a-tese-em-uma-página)
2. [O caso e a pergunta](#2-o-caso-e-a-pergunta)
3. [O setor: um mercado que parou de crescer](#3-o-setor-um-mercado-que-parou-de-crescer)
4. [A Tigre: forte no balcão, fraca onde se compra por preço](#4-a-tigre-forte-no-balcão-fraca-onde-se-compra-por-preço)
5. [Das fraquezas às teses: o raciocínio](#5-das-fraquezas-às-teses-o-raciocínio)
6. [Tese I · América do Sul: trocar o Peru por três fábricas no Centro-Sul](#6-tese-i--américa-do-sul-trocar-o-peru-por-três-fábricas-no-centro-sul)
7. [Tese II · EUA: corrigir a execução, sem construir fábrica](#7-tese-ii--eua-corrigir-a-execução-sem-construir-fábrica)
8. [Tese III · Brasil: ceder preço só onde a marca não vende](#8-tese-iii--brasil-ceder-preço-só-onde-a-marca-não-vende)
9. [O deal: preço, estrutura, retorno e saída](#9-o-deal-preço-estrutura-retorno-e-saída)
10. [Estresse das teses: o teste que o deck não fez](#10-estresse-das-teses-o-teste-que-o-deck-não-fez)
11. [Riscos e o que mataria a tese](#11-riscos-e-o-que-mataria-a-tese)
12. [Como executamos](#12-como-executamos)
13. [Limitações, divergências e errata](#13-limitações-divergências-e-errata)
14. [Aviso legal](#14-aviso-legal)

---

## 1. A tese em uma página

**Recomendação: comprar.** Pagamos R$ 1.600 mi pelos 25% que a Advent International detém na Tigre, a 8,4x o EBITDA de 2026E,
em operação 100% secundária e sem dívida de aquisição. A família Hansen segue com 75% e o controle; o fundo fica com 2 dos 6
assentos no conselho.

| | | Tipo |
|---|---|---|
| **O que compramos** | 25% da Tigre, direto da Advent; nenhum real entra na companhia | [premissa do deal] |
| **Preço** | R$ 1.600 mi · equity de 100% de R$ 6,40 bi · EV de R$ 7,33 bi · **8,4x EBITDA 2026E** (8,2x LTM) | [cálculo] |
| **Tese I · América do Sul** | liquidar o Peru (devolve R$ 219 mi) e comprar três fábricas na Argentina e no Paraguai a 3,5x EBITDA, pagas 92% com esse caixa | [projeção] |
| **Tese II · EUA** | corrigir a execução da Tigre USA (portfólio, prazo, estoque, venda cruzada) e encher as três fábricas atuais, sem capex de capacidade | [projeção] |
| **Tese III · Brasil** | cortar 6% do preço só em saneamento e incorporadoras, onde a compra é por cotação, para ganhar volume e ocupar a fábrica | [projeção] |
| **Saída** | 2030, ao **mesmo** múltiplo da entrada, por recompra da família ou venda a um estratégico | [premissa] |
| **Retorno** | **TIR de 25,4% a.a. e MOIC de 2,25x** no caso base · bear 21,9% · bull 29,1% | [projeção] |
| **De onde vem** | a Tigre sozinha entrega 16,4%; LATAM +2,3 p.p., EUA +2,7 p.p., Brasil +3,0 p.p., dividendo incremental +1,1 p.p. | [projeção] |

<p align="center"><img src="docs/img/g01_cascata_tir.png" width="88%" alt="Cascata da TIR por tese"></p>

**Por que a tese para em pé, em três frases.**
1. A Tigre tem uma vantagem real e mensurável no **balcão** (marca, rede de 90 mil pontos de venda, frete menor no Sudeste) e
   cobra por ela, mas essa mesma política de preço a deixa de fora dos canais que mais cresceram: **saneamento e incorporadoras**.
2. O resto do valor está preso em **dois problemas de execução fora do Brasil**: uma operação andina que não remunera o capital e
   uma operação americana que perdeu clientes por atraso de entrega, não por falta de mercado.
3. As três teses usam **ativos que a Tigre já tem** (fábricas com ociosidade, caixa do Peru, marca) e não dependem de expansão de
   múltiplo: a saída repete os 8,4x da entrada.

**O que a tese exige que dê certo (e onde ela é frágil).** O preço de entrada fica **56% acima do valor justo standalone** (seção 9).
Sem as teses, pagando o mesmo preço, a TIR é 16,4% **e ainda depende de sair a 8,4x**, acima de todas as barras do football field.
A seção 10 mostra que, se as teses atrasarem dois anos, a TIR cai para 20,9% no caso base e 17,6% no bear: a tese é uma aposta
em execução, e o deck testou só o múltiplo.

---

## 2. O caso e a pergunta

**O desafio.** O Trainee de Private Equity do InFinance propõe a cada grupo uma empresa real e uma pergunta de investimento. A nossa:

> **Um fundo de Private Equity deveria comprar a participação de 25% que a Advent International tem na Tigre? A que preço, e como
> ganharia dinheiro?**

**O ponto de partida (slides 2, 25 e 26).**
- A Advent entrou na Tigre em **março de 2022** com aporte primário de **R$ 1,35 bi por 25%**, em ações preferenciais, a **5,3x
  EV/EBITDA 2021**, e indicou 2 dos 6 conselheiros. As ações tinham direito a R$ 640 mi em dividendos fixos; até 2026 a Advent
  recebeu **R$ 774 mi** em dividendos. [fato, conforme o deck]
- O deck parte do cenário em que, em **julho de 2026**, a Advent contrata um banco para vender a participação, com a janela de IPO
  fechada desde 2021, e o InFinance faz uma oferta. [cenário do caso]

**Por que a Tigre é um caso difícil.** É uma companhia de **capital fechado, sem cobertura de bancos**. Não há consenso de mercado,
preço de tela nem guidance. Todo número foi construído a partir de fontes públicas (demonstrações auditadas na CVM, formulário de
referência, dados setoriais, empresas comparáveis listadas), de pesquisa de campo e de conversas com profissionais do setor
(seção 12).

---

## 3. O setor: um mercado que parou de crescer

<p align="center"><img src="docs/img/slides/slide_04.jpg" width="88%" alt="Slide 4 — O setor de tubos e conexões no Brasil"></p>

| Fato | Leitura | Fonte |
|---|---|---|
| Receita do setor de **R$ 6,0 bi (2019) para R$ 11,5 bi (2021)** e **R$ 10,7 bi em 2024** | a receita quase dobrou com PVC mais caro e reformas da pandemia, e encolhe desde que ambos recuaram | ABRAMAT, IBPVC (slide 4) [fato] |
| **Autoconstrução e reforma respondem por 64,1% da demanda** | o setor vende quase tudo pelo balcão: atacado, varejo de materiais, encanador | slide 4 [fato/estimativa setorial] |
| Cadeia: petroquímica (resina) → transformador (extrusão e injeção) → distribuição | a resina é o maior custo e o transformador vive de **repassar preço** a ~150 mil lojas | slide 4 |
| Tigre lidera, **por pouco**, à frente da Amanco (Orbia); a Krona salta em 2023 com uma aquisição | liderança existe, mas não é folgada | slide 4 [estimativa de share] |

**Implicação para a tese.** Em um mercado que não cresce, valor vem de **ganhar participação, cortar desperdício ou realocar capital**,
não de surfar demanda. As três teses fazem exatamente isso.

---

## 4. A Tigre: forte no balcão, fraca onde se compra por preço

<p align="center"><img src="docs/img/slides/slide_05.jpg" width="88%" alt="Slide 5 — Tigre at a glance"></p>

### 4.1 O retrato (slide 5)

- Fundada em 1941 em Joinville (SC), pioneira em tubos e conexões de PVC no Brasil nos anos 1950. Mais de 5 mil produtos;
  tubos e conexões são mais de 90% da receita. **20 fábricas (11 no Brasil e 9 no exterior)**, presença em cerca de 30 países.
- Receita líquida de **R$ 2.910 mi (2019) para R$ 4.928 mi (2025)**, com volume de 2025 **abaixo do de 2019**: o crescimento veio de
  preço, aquisições e câmbio. [fato · cálculo]
- Margem bruta recorde de **41,8% em 2025**; margem EBITDA ainda abaixo do pico porque a despesa cresceu junto. [fato]
- LTM 1S26: EBITDA de R$ 897 mi, lucro líquido de R$ 373 mi, dívida líquida/EBITDA de 0,95x. [fato]
- Acionistas: família Hansen 75%, Advent 25%.

### 4.2 A vantagem: preço mais alto sem perder o cliente (slides 6 e 7)

<p align="center"><img src="docs/img/slides/slide_06.jpg" width="88%" alt="Slide 6 — Pricing power"></p>

Três evidências independentes, que só juntas sustentam o argumento:

| Evidência | Número | Tipo |
|---|---|---|
| **Margem bruta acima dos rivais**, inclusive na alta da resina de 2021 | 2025: Tigre 41,8% · Krona 37,8% · Orbia 21,3% | [fato] demonstrações publicadas |
| **Preço maior no mesmo mix** de produtos | a Tigre cobra acima de Amanco e Krona com cesta equivalente | [cálculo] price survey próprio |
| **Preferência declarada** no ponto de venda | 9 em cada 10 entrevistados escolheriam Tigre; mais de 80% pagariam 10% a mais pela marca preferida | [fato] formulário com 30 clientes e profissionais de obra numa loja de materiais, set/2026 |

**A rede é a outra metade da vantagem.** São 90 mil pontos de venda (Amanco 65 mil, Fortlev 55 mil, Krona 15 mil) e cerca de um terço
da prateleira. Como tubo é barato e volumoso, o frete pesa: no Sudeste, maior mercado do país, o frete médio da Tigre é **3,2% do
valor da carga, contra 5,2% da Amanco e 8,1% da Krona**. [estimativa própria, slide 7]

**Lente crítica.** O survey é pequeno e declarado: trinta respostas não sustentam um deck sozinhas. O que o sustenta é a soma com a
margem reportada e o preço no mesmo mix. E o slide 6 diz o limite da vantagem: **ela se restringe à autoconstrução**.

### 4.3 Onde o modelo falha

- **No B2B brasileiro.** Saneamento e incorporadoras compram por cotação e licitação, e o prêmio de marca não compra nada ali
  (seção 8).
- **Fora do Brasil.** A operação andina dá retorno negativo e a dos EUA vem encolhendo mesmo depois da compra da Dura Plastic
  (slide 8; seções 6 e 7).

---

## 5. Das fraquezas às teses: o raciocínio

<p align="center"><img src="docs/img/slides/slide_09.jpg" width="88%" alt="Slide 9 — As três teses"></p>

A escolha das teses seguiu uma regra simples: **cada tese ataca uma fraqueza diagnosticada com dado, usa um ativo que a Tigre já
tem e tem a sua própria conta**, separável das outras.

| Fraqueza (diagnóstico) | Ativo que a Tigre já tem | Tese | Alavanca de valor |
|---|---|---|---|
| Região andina não remunera o capital | caixa preso no Peru, know-how de gestão do Centro-Sul | **I · América do Sul** | realocação de capital + arbitragem de múltiplo |
| Tigre USA perdeu clientes por execução | três fábricas com ociosidade, duas marcas e bases de clientes | **II · EUA** | eficiência operacional, sem capex |
| Prêmio de preço tira a Tigre do B2B | capacidade ociosa no Brasil, liderança e rede | **III · Brasil** | ganho de share por preço onde a marca não decide |

**O que ficou fora, e por quê.** Ao longo do projeto foram modelados quatro vetores de demanda no Brasil, cada um com mercado,
share e retorno próprios (autoconstrução, incorporadoras, saneamento e irrigação; os scripts estão em [`codigo/`](codigo/)). A tese
final concentrou o corte de preço em **saneamento e incorporadoras**: no balcão de autoconstrução o prêmio funciona (seção 4.2), e
cortar preço ali destruiria a vantagem que justifica a marca.

---

## 6. Tese I · América do Sul: trocar o Peru por três fábricas no Centro-Sul

<p align="center"><img src="docs/img/slides/slide_11.jpg" width="88%" alt="Slide 11 — Duas regiões com economias opostas"></p>

### 6.1 Diagnóstico: duas regiões com economias opostas (slide 11)

| | Região Andina | Centro-Sul |
|---|---|---|
| Margem EBITDA (2019–2020) | **3%** | **19%** |
| Situação | 3 de 4 fábricas fechadas desde 2023; ROIC de **(79%)** em 2024 | lucro todo ano em 3 de 4 países (2022–2025) |
| Peru | prejuízo em 7 de 8 anos | Paraguai quadruplicou o lucro desde 2018 |

Com custo de transformação por quilo quase igual nas duas regiões, a andina gera **95% menos EBITDA por kg**: falta preço de venda,
não eficiência fabril. O problema é **estrutural da região**, não de um país; o Peru é a última fábrica que sobrou dela. [fato · cálculo]

### 6.2 Passo 1 · Sair do Peru (slide 12)

O Peru gerou **R$ 6,7 mi de EBITDA em 2025**. Para remunerar o capital investido precisaria de **R$ 72,9 mi por ano, 10,9x o atual**;
mesmo crescendo 5,7% a.a., chega a R$ 11,7 mi em 2035. [cálculo]

A saída ordenada segue o que a própria Tigre fez no Chile e na Colômbia, onde vendeu ativos acima do valor contábil:

| Componente | R$ mi | Premissa |
|---|---|---|
| Venda da fábrica a um operador local | 169,4 | 1,7x o valor contábil (média de Chile e Colômbia) |
| Demais ativos | 135,1 | 100% do caixa, 90% dos recebíveis, estoque a 60%, 25% dos outros ativos |
| (−) Passivos do Peru | (55,6) | quitados antes de repatriar |
| (−) Custo de fechar | (29,7) | rescisões e encerramento |
| **Caixa líquido devolvido ao grupo** | **219,1** | `LATAM Contas!H30` |

### 6.3 Passo 2 · Comprar três fábricas no Centro-Sul (slides 14 e 15)

<p align="center"><img src="docs/img/slides/slide_15.jpg" width="88%" alt="Slide 15 — A tese cria R$ 647 mi de valor"></p>

| Alvo | País | Ano | Receita (R$ mi) | EBITDA (R$ mi) | Preço (R$ mi) |
|---|---|---|---|---|---|
| Plastiferro | Argentina | 2027 | 189,0 | 30,1 | 102,1 |
| Tuboforte | Argentina | 2028 | 113,4 | 18,1 | 61,2 |
| Grupo Titán | Paraguai | 2029 | 120,4 | 19,2 | 74,7 |
| **Total** | | | **422,8** | **67,3** | **238,0 (3,5x)** |

Como os alvos são privados, receita e EBITDA são **estimativas**: volume a partir de funcionários × produtividade da Tigre Paraguai
(ou produção diária publicada), preço da Tigre no país com desconto de segunda marca de 12,3%, e margem da Tigre no país menos
3,6 p.p. [estimativa]

**Três racionais de valor.**
1. **Spread de múltiplo.** Os alvos custam 3,5x EBITDA; a Tigre sai a 8,4x. Cada R$ 1 de EBITDA comprado passa a valer 2,4 vezes
   dentro do grupo. [cálculo]
2. **Ganho de margem.** Escala de compra de resina e centralização de administrativo e tesouraria: +4,4 p.p. de margem, o ganho
   observado quando a Mexichem integrou a Amanco (2007), o que dá R$ 18,6 mi de sinergia anual. [premissa por caso comparável]
3. **Pricing power.** Fábrica perto do cliente reduz frete e prazo e abre espaço na prateleira, como no Brasil. [qualitativo]

**A equação de valor.** EBITDA adicionado = 67,3 (alvos) + 18,6 (sinergia) − 6,7 (Peru) = **R$ 79,2 mi**. A 8,4x, vale
**R$ 666,1 mi**. O caixa do Peru paga 92% das compras; o grupo põe só **R$ 18,9 mi**. **Valor criado: R$ 647,2 mi.** [cálculo,
conferido em Python por [`04_contas_das_teses.py`](analise_reproduzivel/04_contas_das_teses.py)]

**Lente crítica.** O ganho de 4,4 p.p. vem de um caso comparável, não de diligência nos alvos; a Argentina tem risco macro e
cambial relevante; e todo o valor criado depende de a Tigre ser vendida a 8,4x **com as fábricas já consolidadas**. A tese também
assume que a venda da fábrica peruana sai a 1,7x o contábil: se sair pelo contábil, o caixa da saída cai e o grupo precisa pôr mais
caixa próprio (sensibilidade que o deck não mostra).

---

## 7. Tese II · EUA: corrigir a execução, sem construir fábrica

<p align="center"><img src="docs/img/slides/slide_18.jpg" width="88%" alt="Slide 18 — A queda dos EUA"></p>

### 7.1 Diagnóstico: a queda começou fora da fábrica e continuou dentro dela (slides 17 e 18)

- Em 2021 a Tigre comprou a **Dura Plastic por R$ 435 mi** e dobrou a escala nos EUA. A receita da Tigre USA bateu **R$ 795 mi em
  2022** e caiu todo ano até **R$ 574 mi em 2025**; a operação entrou no prejuízo, recebeu **aporte de R$ 358 mi** e teve a dívida
  alongada. As três fábricas (Janesville, Beaumont e Celina) seguem abertas, com cerca de metade do volume previsto no plano da
  compra. [fato]
- **Mercado explica parte:** as obras iniciadas nos EUA estão 12% abaixo de 2022 e o juro de 30 anos passou de 6%. [fato: Census,
  Freddie Mac]
- **Execução explica o resto:** no mesmo mercado e canal, a Westlake perdeu 3% do EBITDA e a ADS 14%; a Tigre USA perdeu todo o
  seu. Uma ex-executiva da companhia, em entrevista ao grupo, atribuiu a queda à mudança de portfólio sem recalibrar fábrica e
  logística, que levou a atrasos de entrega; para distribuidor, atraso é perda de cliente. [fato · testemunho]

A tese se apoia na **soma de proxy de mercado, comparação com pares e testemunho**, não em um deles sozinho.

### 7.2 As alavancas (slide 19)

<p align="center"><img src="docs/img/slides/slide_19.jpg" width="88%" alt="Slide 19 — Alavancas operacionais"></p>

| Alavanca | Mecânica | Base da premissa | EBITDA (R$ mi) |
|---|---|---|---|
| **Portfólio enxuto** | cortar os ~20% de itens que somam 2,2% da receita; 34% dessa receita migra para itens mantidos | caso McKinsey de redução de portfólio | +15,0 |
| **Produção no prazo** | recuperar 65% dos pedidos perdidos por atraso (23,3% da receita) | benchmarks externos listados no slide 19 | +34,7 |
| **Venda cruzada** | vender a linha de cada marca na base de clientes da outra | benchmarks externos listados no slide 19 | +25,6 |
| **Menos estoque** | dias de estoque na média de ADS e Westlake (78 dias); libera ~R$ 27 mi de caixa | demonstrações de ADS e Westlake | caixa |
| **EBITDA** | de **R$ (6,1) mi em 2025** para **R$ 69,2 mi** | | [projeção] |

Fontes do slide 19: Tigre, Westlake e ADS, McKinsey, Porsche Consulting, Gruen et al., Marketing Metrics. Como a fábrica já existe,
quase toda tonelada a mais vira EBITDA: o volume volta a 16,0 mil t, em vez de cair para 10,2 mil t
no caso sem a tese.

**Lente crítica.** Cada alavanca vem de benchmark externo, não de dado interno da Tigre USA; a diligência precisa confirmar a taxa
de pedidos perdidos e a ociosidade por linha. E um mercado imobiliário americano fraco por mais tempo é exatamente o bear do deck.

---

## 8. Tese III · Brasil: ceder preço só onde a marca não vende

<p align="center"><img src="docs/img/slides/slide_21.jpg" width="88%" alt="Slide 21 — O prêmio da Tigre custa o crescimento do B2B"></p>

### 8.1 Diagnóstico: o prêmio custa o crescimento do B2B (slide 21)

- **Entre 2021 e 2025, saneamento cresceu 46% e incorporadoras 35%; o volume da Tigre caiu 19%**, colado na autoconstrução, que
  caiu 13%. A Tigre ficou de fora dos dois canais que mais cresceram. [fato · cálculo: CBIC, SNIS/SINISA, Tigre]
- **Nesses canais se compra preço, não marca.** A Sabesp, maior comprador de saneamento do país, atribuiu, na teleconferência
  pública de resultados do 2T25, a redução de 54% nas despesas com materiais à padronização e ao maior poder de negociação com fornecedores.
  [fato]
- **Nos pregões públicos,** a Tigre vence 6,8% das disputas cobrando cerca de 12% acima da Corr Plastik, que vence 20,1%.
  [cálculo sobre compras públicas do Governo Federal, slide 21; a coleta automatizada por API está em
  [`codigo/analises_saneamento/p3_licitacoes_saneamento.py`](codigo/analises_saneamento/p3_licitacoes_saneamento.py)]

### 8.2 O análogo: a Supreme Industries, na Índia (slide 22)

<p align="center"><img src="docs/img/slides/slide_22.jpg" width="88%" alt="Slide 22 — O caso Supreme"></p>

A Supreme, líder em tubos plásticos na Índia, tem o perfil da Tigre (resina, canal, liderança) e trocou preço por volume:
**cortou 5% do preço e ganhou 18,5% de volume**. A proposta replica a lógica com **corte de 6% só em saneamento e incorporadoras**:
a Tigre sai do topo do ranking de preço nos pregões e fica entre "Outros" e a Corr Plastik; a fatia nas disputas vai de **6,8% para
10,2%**. [premissa]

### 8.3 A economia do corte

<p align="center"><img src="docs/img/g09_corte_preco.png" width="88%" alt="Breakeven do corte de preço"></p>

O corte se paga quando o volume ganho compensa o preço cedido. Com margem de contribuição $m$ e corte $c$, o lucro bruto fica
igual se o volume crescer $c/(m-c)$:

$$\text{volume necessário} = \frac{c}{m - c} = \frac{6\%}{52{,}8\% - 6\%} = 12{,}8\%$$

| | Ganho de volume | Tipo |
|---|---|---|
| Necessário para o corte de 6% se pagar | **+12,8%** | [cálculo] `Ganho de Share Brasil!E55` |
| Supreme escalada para um corte de 6% (18,5% ÷ 5 × 6) | +22,2% | [cálculo] |
| **Premissa do caso base** (saneamento e incorporadoras) | **+50%** | [premissa] `Ganho de Share Brasil!F73` |

Como saneamento e incorporadoras são 29,2% da receita Brasil da Tigre, +50% nesses canais equivalem a **+14,6% no volume Brasil**.
A captura fecha em um ano nas incorporadoras e em dois no saneamento, porque licitação renova mais devagar; no pico, a fábrica
chega a ~90% de uso e ainda tem folga (slide 23). [projeção]

**Lente crítica (a mais importante do deck).** O mecanismo é sólido: o corte se paga com folga de quase 4x sobre o breakeven. **A
premissa de volume é o ponto fraco**: +50% é mais que o dobro do que a Supreme obteve proporcionalmente. A Tigre também opera com
margem maior que a Supreme, então cada ponto de preço cedido custa mais lucro. E a capacidade instalada que sustenta a utilização
de 83% a 94% não está provada no Excel (seção 13). O risco central de execução é **contágio**: cortar preço no B2B sem contaminar
o preço do balcão exige separar canal e SKU com disciplina.

---

## 9. O deal: preço, estrutura, retorno e saída

### 9.1 Valuation: pagamos pelas teses (slide 24)

<p align="center"><img src="docs/img/g04_football_field.png" width="88%" alt="Football field"></p>

| Método (standalone, sem as teses) | Equity value de 100% (R$ bi) | Premissas |
|---|---|---|
| DCF FCFF | 3,33 – 4,22 | WACC 15,8% ± 1 p.p.; g de 4,6% |
| DCF FCFE | 3,79 – 4,48 (central 4,11) | Ke 17,1% ± 1 p.p.; g de 4,6% |
| Comparáveis EV/EBITDA 2026E | 4,07 – 4,59 | mediana de 6,1x, tropicalizada pelo risco Brasil |
| Comparáveis EV/EBITDA 2025 | 3,76 – 4,25 | mediana de 5,9x, tropicalizada |
| Transações precedentes | 4,35 – 4,90 | mediana de 6,2x EV/EBITDA |
| **Preço de entrada** | **6,40** | **8,4x EV/EBITDA 2026E** |

**Pagamos 55,8% acima do valor justo standalone (FCFE).** O deck diz isso no título do slide 24: o retorno depende da execução das
teses. Por isso a TIR standalone (16,4%) aparece separada da TIR com as teses.

**Por que pagar acima de todas as barras?** Porque o standalone não inclui as teses, e porque o preço precisa fechar a saída da
Advent (abaixo).

### 9.2 Estrutura: por que a Advent aceita (slides 25 e 26)

<p align="center"><img src="docs/img/g07_advent.png" width="88%" alt="TIR da Advent se recusar"></p>

- **Aceitando**, a Advent fecha **TIR de 19,9% a.a. (14,3% real) e MOIC de 1,76x** desde 2022: aporte de R$ 1,35 bi, R$ 774 mi de
  dividendos e R$ 1,6 bi do fundo. [cálculo]
- **Recusando** e vendendo sozinha depois, sem as teses, ela só supera os 19,9% em **10 das 49 combinações** de ano e múltiplo, e
  todas exigem vender a **9,4x ou mais**, acima do preço do próprio fundo. No valor justo, perderia de 5 a 8 p.p. esperando. [cálculo]
- **Mecânica:** o fundo substitui a Advent nos mesmos 25% e nos mesmos 2 assentos; proposta não vinculante de R$ 1.600 mi, 100%
  equity; diligência e revisão do acordo de acionistas e dos direitos das PN; fechamento previsto para janeiro de 2027.
- **Term sheet:** 8,4x EV/EBITDA 2026E; R$ 1,6 bi; assento no conselho, tag-along e opção de venda com preço por fórmula.

**A tensão que o deck assume.** O preço alto que garante a aceitação da Advent é o mesmo que deixa o fundo 56% acima do valor
justo. É uma escolha consciente: o fundo paga pelo controle do calendário das teses, não por um ativo barato.

### 9.3 Retorno do fundo (slides 27 e 28)

<p align="center"><img src="docs/img/g02_ponte_valor.png" width="88%" alt="Ponte do valor do fundo"></p>

| Alavanca | R$ mi | Leitura |
|---|---|---|
| Equity de entrada | 1.600,0 | 25% × (8,4x × EBITDA 2026E de R$ 872 mi − dívida líquida de R$ 934 mi) |
| (+) Crescimento do EBITDA | +1.498,7 | EBITDA de R$ 872 mi (2026E) para R$ 1.585 mi (2030E), 1,8x |
| (−) Aumento da dívida líquida | (362,0) | a dívida líquida sobe para R$ 2,38 bi para sustentar o payout |
| (+) Expansão de múltiplo | 0,0 | **saída ao mesmo múltiplo da entrada** |
| (+) Dividendos recebidos | +858,6 | 25% de R$ 3,4 bi distribuídos entre 2027 e 2030 |
| **Total recebido** | **3.595,3** | **MOIC de 2,25x · TIR de 25,4% (20,5% real)** |

- A Tigre distribui **R$ 5,1 bi em dividendos de 2027 a 2032** e termina 2030 com caixa acima do de entrada. A alavancagem
  sobe a **1,5x DL/EBITDA**, metade do covenant de 3,0x. [projeção]
- O retorno vem de **EBITDA, não de múltiplo**. Isso é a parte conservadora da tese.
- **TIR por ano de saída:** 30,4% em 2027 (MOIC 1,30x) até 21,5% em 2033 (MOIC 3,06x). 2030 equilibra TIR e MOIC; a escolha do ano
  é do comitê, não do modelo.

<p align="center"><img src="docs/img/g08_ebitda_teses.png" width="88%" alt="EBITDA standalone e incremental por tese"></p>

### 9.4 Saída (slide 28)

| Rota | Lógica | Caso |
|---|---|---|
| **Recompra pela família** | com 75%, é a compradora natural; garante o piso | base: 8,4x → 25,4% |
| **Venda a estratégico** | Georg Fischer e Aliaxis; tag-along e drag-along no acordo de acionistas capturam o prêmio | bull: 9,5x → 29,1% |
| **IPO** | com desconto | bear: 7,5x → 21,9% |

**Lente crítica.** O bear e o bull do slide 28 **mudam só o múltiplo de saída**: nos três casos as três teses são executadas por
inteiro e no prazo (conferido em Python, [`01_reconcilia_retornos.py`](analise_reproduzivel/01_reconcilia_retornos.py)). É por isso
que o bear "ainda passa de 20%". A seção seguinte faz o teste que faltou.

---

## 10. Estresse das teses: o teste que o deck não fez

> Análise feita **depois da banca**, com o modelo reduzido de [`tigre_pe/retornos.py`](analise_reproduzivel/tigre_pe/retornos.py):
> o EBITDA, a dívida e o dividendo de cada ano são os do caso standalone mais uma fração do incremental de cada tese. Por
> construção, execução de 0% reproduz exatamente o standalone (16,36%) e de 100% reproduz exatamente o caso base (25,38%); os
> testes conferem os dois extremos contra o Excel. Dividendo e dívida incrementais não vêm abertos por tese no modelo e foram
> rateados pela participação de cada tese no EBITDA incremental do ano. **Premissas e resultados desta seção são desta análise,
> não do deck.**

<p align="center"><img src="docs/img/g05_estresse.png" width="92%" alt="Estresse de execução e atraso"></p>

**10.1 Cada tese pesa parecido.** Zerando uma de cada vez, a TIR cai para 23,1% (sem LATAM), 22,4% (sem EUA) e 22,1% (sem Brasil).
Nenhuma tese sozinha carrega o caso: o risco está em **várias falharem juntas**.

**10.2 Execução parcial.** TIR por fração uniforme do plano executada:

| Execução das três teses | Bear (7,49x) | Base (8,41x) | Bull (9,50x) |
|---|---|---|---|
| 0% (standalone) | 13,1% | 16,4% | 19,9% |
| 25% | 15,5% | 18,8% | 22,4% |
| 50% | 17,7% | 21,1% | 24,8% |
| 75% | 19,9% | 23,3% | 27,0% |
| 100% (deck) | 21,9% | 25,4% | 29,1% |

**10.3 Atraso.** Com as teses 100% executadas, mas atrasadas e a saída mantida em 2030: **um ano de atraso custa ~1,8 p.p. e dois
anos ~4,5 p.p.** (base: 25,4% → 23,5% → 20,9%; bear: 21,9% → 20,1% → 17,6%).

**10.4 Quanto precisa dar certo.** Execução uniforme mínima para TIR ≥ 20% (referência ilustrativa de retorno-alvo):

| | Bear | Base | Bull |
|---|---|---|---|
| No prazo | 77% | 38% | ~0% |
| Com 1 ano de atraso | 98% | 48% | ~0% |

**10.5 Monte Carlo.** 20.000 cenários com execução de cada tese ~ Beta(4, 2) (média de 67%: a hipótese é que um minoritário com 2
de 6 assentos entrega, em média, dois terços do plano), atraso de 0, 1 ou 2 anos (50% / 35% / 15%) e múltiplo de saída triangular
entre o bear e o bull do próprio modelo.

<p align="center"><img src="docs/img/g06_monte_carlo.png" width="88%" alt="Monte Carlo da TIR"></p>

| Estatística | Valor |
|---|---|
| TIR P5 · P25 · **P50** · P75 · P95 | 18,5% · 20,4% · **21,8%** · 23,2% · 25,1% |
| P(TIR < 20%) | 18,8% |
| P(TIR < 16,4%, o standalone) | 0,1% |
| P(TIR ≥ 25,4%, o caso base do deck) | 3,4% |
| P(MOIC < 2,0x) · MOIC mediano | 40,3% · 2,03x |
| Fonte de incerteza que mais pesa (Spearman) | múltiplo de saída +0,72 · atraso −0,53 · execução de cada tese +0,18 a +0,24 |

**10.6 O que isso muda na recomendação.** Nada no sinal, muito na calibragem.
- O caso base de 25,4% é um **cenário de execução perfeita**, e não o centro da distribuição: com premissas moderadas, o centro fica
  perto de **22%**, ainda acima do standalone em praticamente todos os cenários.
- O **prazo** pesa quase tanto quanto o múltiplo: o plano de 100 dias e a governança (2 assentos, comitês, metas atreladas) importam
  mais que um ponto de margem a mais em qualquer tese.
- Se o comitê exige 20% com confiança, o deal precisa de **proteção de preço** (earn-out para a Advent ou preço menor com
  componente contingente) ou de uma **opção de saída antecipada** que capture as TIR mais altas dos primeiros anos.

Reproduzir: `python analise_reproduzivel/03_estresse_das_teses.py` (premissas no dicionário `PREMISSAS` do script).

---

## 11. Riscos e o que mataria a tese

| Risco | Tese | Por que importa | KPI para monitorar | Mitigação |
|---|---|---|---|---|
| Concorrência reage rápido ao corte de preço | Brasil | o ganho de share some e o corte vira só perda de margem | share nos pregões (Compras.gov.br), preço relativo à Corr Plastik | corte restrito a canal e SKU; taxa de reação já modelada (5,1% a.a. no base, 9,1% no bear) |
| Corte de preço contamina o balcão | Brasil | destrói a vantagem que paga a marca | preço médio no varejo, margem bruta do canal de revenda | marcas/SKUs e políticas comerciais separadas por canal |
| Ganho de volume abaixo do assumido | Brasil | premissa de +50% é mais que o dobro do caso Supreme | volume em saneamento e incorporadoras, utilização fabril | breakeven é +12,8%: a tese se paga mesmo com ganho bem menor |
| Mercado imobiliário dos EUA fraco por mais tempo | EUA | atrasa o volume que enche as fábricas | housing starts, pedidos em carteira, OTIF | alavancas atacam execução, que depende menos do ciclo |
| Benchmarks externos não se confirmam na Tigre USA | EUA | as alavancas são de consultorias e literatura | pedidos perdidos por atraso, giro de estoque | diligência operacional antes do fechamento |
| Macro e câmbio na Argentina | LATAM | o valor criado depende de consolidar e precificar a 8,4x | inflação/câmbio oficial vs paralelo, margem dos alvos | sequência de compras (2027–2029) permite parar |
| Peru vendido abaixo de 1,7x o contábil | LATAM | reduz o caixa que paga 92% das compras | ofertas recebidas pela planta | Chile e Colômbia como referência de preço |
| Saída abaixo de 8,4x | todas | o múltiplo é a maior fonte de incerteza (seção 10.5) | múltiplos de pares, apetite de estratégicos | recompra pela família como piso; tag/drag para estratégico |
| Payout quase integral com dívida nova | deal | dividendo de R$ 970 mi contra caixa operacional de R$ 855 mi em 2030; R$ 1,5 bi de dívida nova no período | DL/EBITDA contra o covenant de 3,0x | alavancagem projetada para em 1,5x |
| Minoritário sem controle | deal | 2 de 6 assentos podem não bastar para impor o plano | entregas do plano de 100 dias | direitos de veto e metas no acordo de acionistas |

**O que mataria a tese:** (1) a família recusar o plano das teses ou a recompra na saída; (2) evidência, na diligência, de que a
Tigre USA perde clientes por produto e não por execução; (3) reação de preço dos concorrentes no B2B mais rápida que a captura de
volume, com contágio para o varejo.

---

## 12. Como executamos

**Fontes e hierarquia.** Quando duas fontes divergem, vale, nesta ordem: demonstração auditada (DFP) → ITR → Formulário de
Referência → release e materiais da companhia → associações setoriais e bases públicas (ABRAMAT, IBPVC, CBIC, IBGE, SINISA,
Compras.gov.br, SEC) → imprensa e agregadores. Toda planilha e todo texto carregam fonte e período.

**Trabalho de campo.** Price survey de mesmo mix em lojas de materiais, formulário de preferência de marca com 30 clientes e
profissionais de obra, e conversas com ex-executivos e profissionais do setor. **Nenhuma informação não pública** entra nos números;
os depoimentos servem para formular hipóteses, que depois são testadas com dado.

**Separação epistemológica.** Cada afirmação é rotulada como fato, cálculo, premissa, estimativa ou projeção; número sem fonte vira
lacuna declarada, nunca chute. O roteiro de cada slide trazia a célula do modelo que sustenta cada número, o contraponto e a
pergunta difícil esperada da banca.

**Ferramentas próprias.** O projeto foi construído com código: extração de demonstrações em PDF da CVM, puxada de dados de pares
da SEC por XBRL, raspagem de compras públicas por API, cadastro de CNPJ com cálculo de dígito verificador, mapas de demanda por
município, motores de retorno por tese em Python conferidos contra o Excel, e validadores automáticos do roteiro do deck. A
inteligência artificial (Claude Code) foi usada como par de programação e revisor, sempre sob a regra de que **número só entra se
um script ou uma fonte o reproduz**. O mapa completo está no [README](README.md#código).

**Reprodutibilidade.** Todos os retornos, sensibilidades e contas das teses do deck são recalculados em Python a partir do Excel
publicado: 207 conferências célula a célula (TIR, MOIC, cascata, 147 células de sensibilidade, contas das teses) e 27 testes
automatizados (`pytest`).

---

## 13. Limitações, divergências e errata

Transparência sobre o que não fecha é parte da tese. Pontos registrados no roteiro final e confirmados nesta revisão:

| Ponto | Onde | Situação |
|---|---|---|
| **Base do EBITDA 2025.** O modelo usa R$ 840,9 mi (`Deal e Retornos!E26`); o divulgado é R$ 818,4 mi (margem de 16,6%) | slides 5 e 24 | divergência sem ponte no modelo; todo múltiplo e margem herdam essa base |
| **Bear e bull só mudam o múltiplo** | slide 28 | confirmado em Python; estresse de execução e prazo feito na seção 10 |
| **Capacidade instalada** que sustenta a utilização de 83% a 94% não está no Excel | slide 23 | lacuna: pedir capacidade por planta e linha na diligência |
| **Abertura da contribuição das teses no slide 27** (8,3 / 1,3 / −0,6 p.p. no deck contra 7,95 / 2,24 / −1,16 no modelo) | slide 27 | o total de 9,0 p.p. confere; a abertura diverge |
| **Dois prêmios no modelo**: 55,8% sobre o FCFE standalone (`Football Field!E17`) e 53,8% (`Deal e Retornos!E11`) | slides 24 e 25 | bases diferentes; o deck usa 56% |
| **Rótulo "+22%"** perto do volume da Supreme, contra 29,7 / 19,8 = +50% | slide 22 | rótulo a corrigir |
| **Incremental da Tese Brasil é residual** (`Deal e Retornos!C224`): EBITDA total com teses − LATAM − EUA | cascata da TIR | efeitos de interação entre teses ficam no Brasil |
| **Nomes na tabela de comparáveis** aparecem como `#VALUE!` em `Football Field!C119:C128`; os tickers da coluna E estão corretos | Excel | erro de exibição, sem efeito nos múltiplos |
| Alvos da LATAM são privados: receita, EBITDA e preço são estimativas por proxy | slide 14 | declarado no deck |

**Limitações de método.** Empresa fechada, sem consenso de mercado; parte das premissas operacionais vem de benchmarks externos e
de casos comparáveis (Supreme, Amanco/Mexichem, McKinsey, Porsche Consulting); taxa de desconto e prêmio de risco são estimativas
(WACC de 15,8% e Ke de 17,1%).

---

## 14. Aviso legal

Trabalho acadêmico, feito no âmbito de um programa de formação em Private Equity. **Não é recomendação de investimento**, não
representa a visão da Tigre, da família Hansen, da Advent International ou de qualquer instituição citada, e não usa informação
não pública. Projeções são resultado de premissas do grupo e podem não se realizar. Marcas e nomes de empresas pertencem aos seus
titulares.
