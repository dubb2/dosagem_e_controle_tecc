import pytest
from controle import psi6, exemplar, avaliar_lote


def test_exemplar_vale_o_maior():              # slide 11: 43 e 44 -> 44
    assert exemplar(43, 44) == 44

def test_psi6_tabela():
    assert psi6(3, "A") == 0.86
    assert psi6(3, "B") == 0.80
    assert psi6(30, "C") == 1.02

def test_psi6_interpolado():
    assert psi6(9, "A") == pytest.approx(0.96)

def test_excepcional_3_exemplares_A():          # slide 11: 0,86 x menor
    r = avaliar_lote([30, 32, 34], fck=25, condicao="A", tipo="excepcional")
    assert r.fck_est == pytest.approx(0.86 * 30)
    assert r.aprovado

def test_parcial_n6():
    r = avaliar_lote([30, 32, 33, 35, 36, 38], fck=25, condicao="A")
    assert r.fck_est == pytest.approx(29.0)         # 2(30+32)/2 - 33
    assert r.aprovado

def test_parcial_n7_despreza_maior():
    r = avaliar_lote([30, 32, 33, 35, 36, 38, 99], fck=25)
    assert r.detalhes["m"] == 3
    assert r.fck_est == pytest.approx(29.0)

def test_parcial_piso_psi6():
    # formula: 30 + 30 - 50 = 10 (< piso); vale psi6*f1 = 0,92*30
    r = avaliar_lote([30, 30, 50, 50, 50, 50], fck=28, condicao="A")
    assert r.detalhes["pela_formula"] == pytest.approx(10.0)
    assert r.fck_est == pytest.approx(0.92 * 30)
    assert not r.aprovado

def test_parcial_n20_estatistico():
    r = avaliar_lote([30.0] * 10 + [34.0] * 10, fck=25)
    assert r.fck_est == pytest.approx(r.detalhes["fcm"] - 1.65 * r.detalhes["sd"])

def test_total_julga_cada_betonada():
    r = avaliar_lote([30, 24, 31], fck=25, tipo="total")
    assert not r.aprovado
    assert [p[2] for p in r.por_betonada] == [True, False, True]

def test_parcial_com_poucas_amostras_erro():
    with pytest.raises(ValueError):
        avaliar_lote([30, 31, 32], fck=25, tipo="parcial")

def test_grupo_II_exige_12():
    with pytest.raises(ValueError):
        avaliar_lote([60] * 8, fck=55, tipo="parcial")

def test_aviso_volume():
    r = avaliar_lote([30] * 6, fck=25, volume_m3=60)
    assert r.avisos
