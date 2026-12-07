"""Reconciliação Python × Excel: cada número do deck recalculado a partir das séries e comparado com a célula.

Roda contra o workbook publicado na raiz do repositório. Se o arquivo não estiver lá, os testes são pulados.
"""
import numpy as np
import pytest

from tigre_pe import retornos as R
from tigre_pe import teses as T
from tigre_pe.modelo import TESES, XLSX_PADRAO, carrega

pytestmark = pytest.mark.skipif(not XLSX_PADRAO.exists(), reason="modelo .xlsx não está na raiz do repositório")
TODAS = {t: 1.0 for t in TESES}


@pytest.fixture(scope="module")
def m():
    return carrega()


def test_equity_de_entrada_fecha_com_o_cheque(m):
    # 25% × (8,4076 × EBITDA 2026E − dívida líquida 2025) = R$ 1.600.000 mil
    assert m.participacao * (m.multiplo_entrada * m.ebitda_2026 - m.divida_liquida_2025) == pytest.approx(m.cheque)


def test_tir_e_moic_do_caso_base(m):
    t, mo = R.retorno(R.fluxos_fundo(m))
    assert t == pytest.approx(m.referencias["tir"], abs=1e-9)
    assert mo == pytest.approx(m.referencias["moic"], rel=1e-12)


def test_cascata_por_tese(m):
    calc, xl = R.cascata_por_tese(m), m.referencias["tir_cascata"]
    for k in xl:
        assert calc[k] == pytest.approx(xl[k], abs=1e-9), k


def test_tir_por_alavanca(m):
    calc, xl = R.tir_por_alavanca(m), m.referencias["tir_alavancas"]
    nomes = {"Geração de EBITDA": "Geração de EBITDA", "Alavancagem": "Alavancagem",
             "Expansão de múltiplo": "Múltiplo", "Dividendos": "Dividendos"}
    for k, v in calc.items():
        assert v == pytest.approx(xl[nomes[k]], abs=1e-9), k


def test_ponte_soma_o_total_recebido(m):
    fluxos = R.fluxos_fundo(m)
    assert sum(R.ponte_por_alavanca(m).values()) == pytest.approx(sum(fluxos[1:]))


def test_grades_ano_x_multiplo(m):
    ref = m.referencias
    t, mo = R.grade_saida(m, ref["grade_anos"], ref["grade_multiplos"])
    np.testing.assert_allclose(t, ref["grade_tir"], atol=1e-9)
    np.testing.assert_allclose(mo, ref["grade_moic"], atol=1e-9)


def test_advent_aceita(m):
    r = R.retorno_advent(m, R.fluxos_advent_aceita(m))
    assert r["tir"] == pytest.approx(m.referencias["advent_tir"], abs=1e-9)
    assert r["tir_real"] == pytest.approx(m.referencias["advent_tir_real"], abs=1e-9)
    assert r["moic"] == pytest.approx(m.referencias["advent_moic"], rel=1e-12)


def test_grade_advent_recusa(m):
    ref = m.referencias
    g = [[R.retorno_advent(m, R.fluxos_advent_recusa(m, a, x))["tir"] for x in ref["grade_advent_multiplos"]]
         for a in ref["grade_advent_anos"]]
    np.testing.assert_allclose(g, ref["grade_advent"], atol=1e-9)


def test_modelo_reduzido_reproduz_os_extremos(m):
    assert R.tir_cenario(m, {})[0] == pytest.approx(m.referencias["tir_cascata"]["Standalone"], abs=1e-9)
    assert R.tir_cenario(m, TODAS)[0] == pytest.approx(m.referencias["tir"], abs=1e-9)


def test_bear_e_bull_do_deck_mudam_so_o_multiplo(m):
    assert round(R.tir_cenario(m, TODAS, multiplo=m.multiplos_cenario["Bear"])[0], 3) == 0.219
    assert round(R.tir_cenario(m, TODAS, multiplo=m.multiplos_cenario["Bull"])[0], 3) == 0.291


def test_tir_cresce_com_a_execucao_e_cai_com_o_atraso(m):
    tirs = [R.tir_cenario(m, {t: x for t in TESES})[0] for x in (0, 0.5, 1)]
    assert tirs == sorted(tirs)
    atrasos = [R.tir_cenario(m, TODAS, atraso=d)[0] for d in (0, 1, 2)]
    assert atrasos == sorted(atrasos, reverse=True)


def test_saida_antes_da_entrada_levanta_erro(m):
    with pytest.raises(ValueError):
        R.fluxos_fundo(m, ano_saida=m.ano_entrada)


@pytest.mark.parametrize("funcao", [T.tese_latam, T.tese_eua, T.tese_brasil])
def test_contas_das_teses(m, funcao):
    for rotulo, calc, xl, _ in funcao(m.planilha):
        if xl is not None:
            assert calc == pytest.approx(xl, rel=1e-9), rotulo


def test_grade_breakeven(m):
    _, _, calc, xl = T.grade_breakeven(m.planilha)
    np.testing.assert_allclose(calc, xl, atol=1e-12)
