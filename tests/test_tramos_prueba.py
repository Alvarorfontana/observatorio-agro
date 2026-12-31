import os, sys
import pytest
np = pytest.importorskip('numpy')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import tramos_prueba as tp

C = tp.coef(); R = C['ciudades']['parana-rosario']


def test_no_pierde_agua_y_frena_al_desbordar():
    q, _ = tp.correr(np.full(400, 15000.0), np.zeros(400), R)
    assert abs(q[-1] - 15000) < 20                                            # caudal parejo: sale lo que entra
    def demora(base):
        x = base + 1500 * np.exp(-((np.arange(260) - 60) / 6) ** 2); y, _ = tp.correr(x, np.zeros(260), R)
        return (y - y[-1]).argmax() + 1 - 60
    assert 6 <= demora(12000) <= 13 and demora(30000) >= 2 * demora(12000)


def test_pronostico_y_puntaje():
    hr = np.full(140, 6.0); h = np.full(140, 4.3)
    a, b = tp.pronostico(hr, h, np.full(140, 700.0), C, R)
    assert len(a) == len(b) == 20 and all(3.3 < v < 5.5 for v in a + b)
    s = tp.puntaje([{'emitido': '2026-12-30', 'ciudades': {'x': {'hoy': 5.0, 'tramos': [5.1] * 20, 'estad': [5.2] * 20, 'ina': [{'date': '2027-01-05', 'central': 5.6}]}}}],
                   {'x': {'2027-01-05': 5.5}})
    assert s['x|fechas del INA|ina'] == {'error_m': 0.1, 'sesgo_m': 0.1, 'casos': 1} and s['x|6-10|tramos']['sesgo_m'] == -0.4


def test_serie_con_huecos():
    t = [f'2026-12-{i:02d}' for i in range(1, 31)]
    assert tp.diaria([(d, 1.0) for d in t[:-5]], t) is None                    # sin lectura reciente no se pronostica
    assert tp.diaria([(d, float(i)) for i, d in enumerate(t) if i != 10], t)[10] == 10
