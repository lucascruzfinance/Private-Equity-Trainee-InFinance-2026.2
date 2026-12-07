"""Testes da matemática financeira com números que dá para conferir de cabeça, e os casos de borda."""
import numpy as np
import pytest

from tigre_pe.financas import moic, tir, tir_real, tir_vetorizada, vpl
from tigre_pe.teses import breakeven_corte_preco


def test_tir_um_periodo():
    # paga 100, recebe 110 um ano depois: 10%
    assert tir([-100, 110]) == pytest.approx(0.10, abs=1e-10)


def test_tir_dois_periodos_dobra_o_capital():
    # 100 vira 121 em dois anos: (121/100)^(1/2) − 1 = 10%
    assert tir([-100, 0, 121]) == pytest.approx(0.10, abs=1e-10)


def test_tir_zera_o_vpl():
    fluxos = [-1600, 194, 198, 225, 2979]
    assert vpl(tir(fluxos), fluxos) == pytest.approx(0.0, abs=1e-6)


def test_tir_negativa():
    # perde metade em um ano
    assert tir([-100, 50]) == pytest.approx(-0.5, abs=1e-10)


def test_tir_sem_troca_de_sinal_levanta_erro():
    with pytest.raises(ValueError):
        tir([100, 50, 20])


def test_tir_vetorizada_igual_a_escalar():
    fluxos = np.array([[-100, 110, 0], [-100, 0, 121], [-1600, 194, 2979]], dtype=float)
    esperado = [tir(list(l)) for l in fluxos]
    assert tir_vetorizada(fluxos) == pytest.approx(esperado, abs=1e-10)


def test_moic():
    assert moic([-100, 20, 30, 175]) == pytest.approx(2.25)


def test_moic_sem_aporte_levanta_erro():
    with pytest.raises(ValueError):
        moic([10, 20])


def test_tir_real_fisher():
    # 10,25% nominal com 5% de inflação = 5% real
    assert tir_real(0.1025, 0.05) == pytest.approx(0.05)


def test_breakeven_corte_preco():
    # margem de 50%, corte de 10%: precisa de 0,10 / 0,40 = 25% a mais de volume
    assert breakeven_corte_preco(0.10, 0.50) == pytest.approx(0.25)


def test_breakeven_corte_que_consome_a_margem():
    with pytest.raises(ValueError):
        breakeven_corte_preco(0.30, 0.30)
