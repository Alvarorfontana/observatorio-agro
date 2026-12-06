import radiacion_goes as rg

def test_resumir():
    d = {'daily': {'time': ['2026-12-01', '2026-12-02'], 'shortwave_radiation_sum': [28.4, 6.2], 'sunshine_duration': [39600, 3600]}}
    o = rg.resumir(d)
    assert o['promedio_mj_m2'] == 17.3 and o['dias_nublados'] == 1 and o['dias'][0]['horas_sol'] == 11.0
    assert '2026-12-01 a 2026-12-02' == o['periodo']

def test_fuera_de_sudamerica():
    import pytest
    with pytest.raises(ValueError):
        rg.consultar(40.4, -3.7)

def test_diarios():
    h = {'hourly': {'time': [f'2026-12-01T{i:02d}:00' for i in range(24)], 'shortwave_radiation': [0]*6 + [500]*12 + [0]*6,
                    'direct_radiation': [0]*6 + [300]*12 + [0]*6}}
    o = rg.diarios(h)['daily']
    assert o['time'] == ['2026-12-01'] and round(o['shortwave_radiation_sum'][0], 1) == 21.6 and o['sunshine_duration'][0] == 12 * 3600
