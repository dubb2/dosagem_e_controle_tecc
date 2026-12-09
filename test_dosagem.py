import math
import pytest
from dosagem import (TracoLab, resistencia_dosagem, ajustar_leis, dosar,
                     DENS_PADRAO, SD)

ALPHA = 0.50
K1, K2, K3, K4 = 95.0, 13.0, -1.0, 12.0     # leis "verdadeiras" (fictícias)


def lab_sintetico():
    out = []
    for m in (3.5, 5.0, 6.5):
        ac = (m - K3) / K4
        out.append(TracoLab(m, ac, K1 / K2 ** ac))
    return out


def test_fcj():
    assert resistencia_dosagem(30, "A") == pytest.approx(30 + 1.65 * SD["A"])
    with pytest.raises(ValueError):
        resistencia_dosagem(30, "X")

def test_regressao_recupera_leis():
    L = ajustar_leis(lab_sintetico(), ALPHA)
    assert (L.k1, L.k2, L.k3, L.k4) == pytest.approx((K1, K2, K3, K4), rel=1e-6)
    assert min(L.r2_abrams, L.r2_lyse, L.r2_molinari) > 0.9999

def test_dosagem_atinge_fcj():
    L = ajustar_leis(lab_sintetico(), ALPHA)
    d = dosar(L, 30, "A", ALPHA)
    assert d.fc_previsto == pytest.approx(d.fcj, rel=1e-6)
    assert not d.limitado_por_caa

def test_balanco_de_volume_1m3():
    L = ajustar_leis(lab_sintetico(), ALPHA)
    d = dosar(L, 30, "A", ALPHA)
    g = DENS_PADRAO
    vol = d.cimento/g["cimento"] + d.areia/g["areia"] + d.brita/g["brita"] + d.agua/g["agua"]
    assert vol == pytest.approx(1.0, rel=1e-6)

def test_traco_coerente():
    L = ajustar_leis(lab_sintetico(), ALPHA)
    d = dosar(L, 30, "A", ALPHA)
    _, a, p, x = d.traco
    assert a + p == pytest.approx(d.m)
    assert (1 + a) / (1 + d.m) == pytest.approx(ALPHA)
    assert d.agua == pytest.approx(x * d.cimento)

def test_caa_limita_ac():
    L = ajustar_leis(lab_sintetico(), ALPHA)
    d = dosar(L, 20, "A", ALPHA, caa="IV")       # a/c máx 0,45
    assert d.limitado_por_caa and d.ac == 0.45
    assert d.fc_previsto > d.fcj
    assert any("fck" in a for a in d.avisos)     # 20 < 40

def test_extrapolacao_gera_aviso():
    L = ajustar_leis(lab_sintetico(), ALPHA)
    d = dosar(L, 10, "A", ALPHA)                 # a/c alto, fora da faixa
    assert any("extrapolação" in a for a in d.avisos)

def test_fcj_inatingivel():
    L = ajustar_leis(lab_sintetico(), ALPHA)
    with pytest.raises(ValueError):
        dosar(L, 95, "A", ALPHA)

def test_dados_incoerentes():
    ruim = [TracoLab(3.5, 0.4, 30), TracoLab(5.0, 0.5, 35), TracoLab(6.5, 0.6, 40)]
    with pytest.raises(ValueError):
        ajustar_leis(ruim, ALPHA)

def test_poucos_tracos():
    with pytest.raises(ValueError):
        ajustar_leis(lab_sintetico()[:2], ALPHA)

def test_rho_fresco_substitui_calculo():
    t = TracoLab(5.0, 0.5, 30, rho_fresco=2400)
    from dosagem import consumo_lab
    assert consumo_lab(t, ALPHA, DENS_PADRAO) == pytest.approx(2400 / 6.5)
