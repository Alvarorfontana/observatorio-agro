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
