"""Cuenca del Plata: Niño semanal, lluvia en cabeceras, caudales y normales (fuentes simuladas)."""
import os, sys
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scripts'))
import cuenca as cc
import research_connectors as c

CPC = """ Weekly SST data starts week centered on 3Jan1990

                Nino1+2      Nino3        Nino34        Nino4
 Week          SST SSTA     SST SSTA     SST SSTA     SST SSTA
 03JAN1990     23.4-0.4     25.1-0.3     26.6 0.0     28.6 0.3
 09SEP2026     22.0 2.1     26.0 1.5     28.0 1.4     29.4 0.8
 16SEP2026     22.3 2.3     26.1 1.6     28.1 1.5     29.5 0.9
 23SEP2026     22.4 2.4     26.2 1.7     28.2 1.6     29.5 0.9
 30SEP2026     22.6 2.6     26.4 1.8     28.3 1.7     29.6 1.0
 07OCT2026     22.9 2.8     26.6 2.0     28.5 1.9     29.6 1.0
"""


def test_parse_cpc_y_fases():
    w = cc.parse_cpc_weekly(CPC)
    assert w[0]['nino12'] == {'sst': 23.4, 'anom': -0.4} and w[-1]['week'] == '2026-10-07'
    assert w[-1]['nino34']['anom'] == 1.9 and len(w) == 6
    assert [cc.phase(v) for v in (2.1, 1.6, 1.2, 0.6, 0.0, -0.7, -1.2, -2)] == \
        ['Niño muy fuerte', 'Niño fuerte', 'Niño moderado', 'Niño débil', 'neutral', 'Niña débil', 'Niña moderada', 'Niña fuerte']


def test_nino_semanal(monkeypatch):
    class R: text = CPC
    monkeypatch.setattr(c, '_get', lambda *a, **k: R())
    out = cc.nino_weekly()
    by = {r['id']: r for r in out['regions']}
    assert out['phase'] == 'Niño fuerte' and out['coastal'] == 'Niño muy fuerte'
    assert by['nino34']['change_4w'] == 0.5 and out['series']['nino12'][-1] == 2.8


def _ens(per_member):
    """Respuesta de un punto con 3 miembros: lluvia diaria constante por miembro."""
    return {'daily': {'time': [f'd{i}' for i in range(16)],
                      **{('precipitation_sum' if j == 0 else f'precipitation_sum_member{j:02d}'): [v] * 16 for j, v in enumerate(per_member)}}}


def test_lluvia_en_cabeceras_promedia_puntos_y_miembros():
    basin = [{'id': 'b', 'name': 'B', 'where': 'w', 'travel': 't', 'points': [(0, 0), (1, 1)]}]
    resp = [_ens([2, 5, 10]), _ens([4, 5, 10])]            # 15 días: miembros 45, 75, 150 mm
    out = cc.basin_rain(resp, basin, normals={'b': {'rain15_by_month': {str(date.today().month): 50}}})[0]
    assert out['members'] == 3 and out['median_mm'] == 75 and out['p_ge50'] == 67 and out['p_ge100'] == 33
    assert out['normal_mm'] == 50 and out['ratio'] == 1.5


def test_percentil_y_nivel_del_rio():
    q = {'min': 500, 'p10': 800, 'p25': 1000, 'p50': 1500, 'p75': 2200, 'p90': 3500, 'p97': 6000, 'max': 20000}
    assert cc.percentile_in(1500, q) == 50 and cc.percentile_in(300, q) == 0 and cc.percentile_in(30000, q) == 99
    assert 90 < cc.percentile_in(4500, q) < 97
    assert [cc.river_level(p) for p in (5, 20, 50, 80, 95, 99)] == ['muy bajo', 'bajo', 'normal', 'alto', 'muy alto', 'extraordinario']


def test_resumen_de_rios_con_normales():
    today = date(2026, 10, 13)
    t = [(today + timedelta(days=i - 7)).isoformat() for i in range(37)]
    q = [1500.0] * 7 + [4500.0] + [5000.0 + 100 * i for i in range(29)]
    ix = [x['id'] for x in cc.STATIONS].index('iguazu-cataratas')
    resp = [{}] * len(cc.STATIONS); resp[ix] = {'daily': {'time': t, 'river_discharge': q, 'river_discharge_median': q}}
    clim = {'min': 500, 'p10': 800, 'p25': 1000, 'p50': 1500, 'p75': 2200, 'p90': 3500, 'p97': 6000, 'max': 20000}
    normals = {'iguazu-cataratas': {'doy': {'10-10': clim, '11-10': clim}}}
    out = cc.rivers_summary(resp, normals, today)
    ig = out[ix]
    assert ig['discharge'] == 4500 and ig['ratio'] == 3.0 and ig['level'] == 'muy alto'
    assert ig['change_7d_pct'] == 200 and ig['peak'] == 7800 and ig['peak_date'] == t[-1] and ig['peak_level'] == 'muy alto'
    assert out[0]['status'] == 'sin dato'


def test_normales_por_ventana():
    import normales_cuenca as nc
    t, v = [], []
    for y in range(2001, 2021):
        d = date(y, 1, 1)
        while d.year == y:
            t.append(d.isoformat()); v.append(1000.0 + (y - 2001) * 10); d += timedelta(days=1)
    out = nc.doy_percentiles(t, v)
    assert '10-10' in out and out['10-10']['min'] == 1000 and out['10-10']['max'] == 1190
    assert out['10-10']['p50'] == 1095 and len(out) >= 72


def test_ruta_cuenca_tolera_fallas(monkeypatch):
    from api.index import app
    cc._CACHE.clear()
    monkeypatch.setattr(cc, 'nino_weekly', lambda: {'phase': 'Niño fuerte'})
    monkeypatch.setattr(cc, 'headwaters', lambda: (_ for _ in ()).throw(TimeoutError()))
    monkeypatch.setattr(cc, 'rivers', lambda: {'stations': []})
    monkeypatch.setattr(cc, 'dams', lambda: {'dams': []})
    monkeypatch.setattr(cc.temporales, 'temporales', lambda st: {'stations': {}, 'sudestada': None, 'counts': {}})
    j = app.test_client().get('/api/fuentes/cuenca').get_json()
    assert j['status'] == 'recibido' and j['data']['nino']['phase'] == 'Niño fuerte'
    assert j['data']['errors'] == {'headwaters': 'TimeoutError'}
    cc._CACHE.clear()


def test_crecidas_de_retorno():
    import pytest
    pytest.importorskip("numpy")
    import math, random
    import normales_cuenca as nc
    random.seed(1)
    t = [f'{2001 + i // 365}-01-01' for i in range(20 * 365)]
    v = [1000 + 100 * (i // 365) for i in range(20 * 365)]
    rp = nc.gumbel(t, v)
    assert rp['q2'] < rp['q5'] < rp['q20'] and rp['years'] == 20
    assert cc.danger(rp['q5'] + 1, rp) == 'Alerta' and cc.danger(0, rp) == 'Normal' and cc.danger(None, rp) is None


def test_tiempo_de_traslado_y_llegada():
    st = [{'id': 'iguazu-andresito', 'place': 'Andresito', 'river': 'Iguazú', 'peak_date': '2026-10-20', 'peak_danger': 'Alerta'},
          {'id': 'iguazu-cataratas', 'place': 'Cataratas', 'river': 'Iguazú'},
          {'id': 'parana-eldorado', 'place': 'Eldorado', 'river': 'Paraná', 'danger': 'Atención'}]
    st += [{'id': 'parana-corrientes', 'place': 'Corrientes', 'river': 'Paraná', 'peak_date': '2026-12-31'}]
    st[1]['peak_date'] = '2026-12-20'
    t = {'iguazu-cataratas>parana-corrientes': {'days': 5, 'lo': 3, 'hi': 7, 'cases': 39},
         'parana-corrientes>parana-rosario': {'days': 15, 'lo': 10, 'hi': 26, 'cases': 26}}
    ch = cc.travel(st, {'travel_times': t})[0]
    rows = {r['id']: r for r in ch['rows']}
    assert rows['parana-corrientes']['window'] == ['2026-12-23', '2026-12-27'] and rows['parana-corrientes']['from'] == 'Cataratas'
    assert rows['parana-rosario']['from'] == 'Corrientes' and rows['parana-rosario']['lo'] == 10       # nunca más 0 días
    assert rows['parana-goya']['lo'] is None and rows['parana-goya']['window'] is None                 # sin medición: no se inventa
    assert cc.travel_range('iguazu-cataratas', 'parana-rosario', t)['hi'] == 33
    b = cc.travel_range('parana-posadas', 'parana-rosario', t)
    assert (b['kind'], b['lo'], b['hi']) == ('cota', 10, 33)
    assert cc.travel_range('paraguay-formosa', 'parana-corrientes', t) is None


def test_limpieza_de_alturas_conserva_crecidas_reales():
    import pytest
    pytest.importorskip('numpy')
    import normales_cuenca as nc
    assert nc.clean_heights([3.6, 6.59, 3.5]) == [3.6, None, 3.5]                    # error de un día (Goya, 2017)
    assert nc.clean_heights([12.5, 28.5, 38.6, 36.1, 29.0]) == [12.5, 28.5, 38.6, 36.1, 29.0]   # Iguazú, junio de 2014
    assert nc.clean_heights([4.0, 1e12, 4.1]) == [4.0, None, 4.1]


def test_tiempo_entre_picos_medidos():
    import math, pytest
    pytest.importorskip('numpy')
    import normales_cuenca as nc
    up = [3 + sum(3 * math.exp(-((t - c) / 8) ** 2) for c in range(100, 3600, 150)) for t in range(3650)]
    r = nc.peak_travel(up, [3.0] * 12 + up[:-12], 30)
    assert r['cases'] >= 20 and r['days'] == 12 and r['lo'] <= 12 <= r['hi']
    assert nc.peak_travel(up[:400], up[:400], 30) is None                             # pocas crecidas: sin dato


def test_localidades_paraguayas_llevan_telefonos_de_paraguay():
    import cuenca_report as ccr
    for sid in ('paraguay-asuncion', 'paraguay-pilar', 'paraguay-humaita', 'paraguay-concepcion', 'paraguay-bahianegra'):
        assert ccr._country(sid) == 'Paraguay'
    assert ccr._country('paraguay-formosa') == 'Argentina'


def test_represas_ons():
    csv = ["id_subsistema;nom_reservatorio;din_instante;val_nivelmontante;val_vazaoafluente;val_vazaodefluente",
           "S;SALTO CAXIAS;2026-10-01;325,1;3000,5;2900",
           "S;SALTO CAXIAS;2026-10-08;325,4;9000;8800",
           "S;ITA;2026-10-08;370;4000;3900",
           "S;ITAPEBI;2026-10-08;100;10;10",
           "S;ITAIPU;2026-10-08;219;20000;19500"]
    s = cc.parse_ons(csv)
    assert set(s) == {'salto-caxias', 'ita', 'itaipu'} and s['salto-caxias'][-1] == ('2026-10-08', 9000.0, 8800.0)
    clim = {'min': 300, 'p10': 500, 'p25': 800, 'p50': 1200, 'p75': 2000, 'p90': 3500, 'p97': 7000, 'max': 20000}
    out = {d['id']: d for d in cc.dams_summary(s, {'salto-caxias': {'doy': {'10-05': clim}}})}
    sc = out['salto-caxias']
    assert sc['outflow'] == 8800 and sc['change_7d_pct'] == 203 and sc['ratio'] == 7.33 and sc['level'] == 'muy alto'
    assert out['foz-chapeco']['status'] == 'sin dato' and out['ita']['normal'] is None


def test_alerta_temprana_por_lluvia_en_cabeceras():
    basins = [{'id': 'alto-iguazu', 'name': 'Alto Iguazú', 'where': 'w', 'status': 'recibido', 'p_ge100': 75, 'p_ge200': 10, 'ratio': 1.6,
               'median_mm': 140, 'rain_center': '2026-10-17', 'rain_from': '2026-10-15', 'rain_to': '2026-10-19'},
              {'id': 'cuiaba', 'name': 'Cuiabá', 'where': 'w', 'status': 'recibido', 'p_ge100': 5, 'p_ge200': 0, 'ratio': 0.8}]
    stations = [{'id': 'iguazu-cataratas', 'place': 'Cataratas', 'river': 'Iguazú', 'level': 'alto'},
                {'id': 'parana-posadas', 'place': 'Posadas', 'river': 'Paraná'}, {'id': 'parana-corrientes', 'place': 'Corrientes', 'river': 'Paraná'}]
    dams = [{'name': 'Salto Caxias', 'river': 'Iguazú', 'level': 'normal'}]
    normals = {'travel_times': {'iguazu-cataratas>parana-corrientes': {'days': 6, 'lo': 6, 'hi': 6, 'cases': 20}}}
    al = cc.early_warning(basins, stations, dams, normals)
    ig = al[0]
    assert ig['basin'] == 'alto-iguazu' and ig['level'] == 'Peligro'           # Alerta por lluvia + río ya alto
    assert any('ya viene alto' in w for w in ig['why'])
    w = {a['place']: a['window'] for a in ig['arrivals']}
    assert w['Cataratas'] == ['2026-10-20', '2026-10-23'] and w['Corrientes'] == ['2026-10-26', '2026-10-29']
    assert al[-1]['level'] == 'Normal' and al[-1]['arrivals'] == []
    assert cc.rain_level({'status': 'recibido', 'p_ge100': 45, 'p_ge200': 0})[0] == 'Atención'


def test_lluvia_diaria_y_centro_de_la_lluvia():
    basin = [{'id': 'b', 'name': 'B', 'where': 'w', 'travel': 't', 'points': [(0, 0)]}]
    resp = {'daily': {'time': [f'2026-10-{13 + i:02d}' for i in range(16)],
                      'precipitation_sum': [0, 0, 30, 40, 0] + [0] * 11, 'precipitation_sum_member01': [0, 0, 30, 40, 0] + [0] * 11}}
    out = cc.basin_rain([resp], basin)[0]
    assert out['rain_from'] == '2026-10-15' and out['rain_to'] == '2026-10-16' and out['rain_center'] == '2026-10-16'
    assert out['daily_median'][3] == 40


def test_informe_pdf_de_la_cuenca(monkeypatch):
    import pytest
    pytest.importorskip("typst")
    import cuenca_report as cr
    from api.index import app
    cc._CACHE.clear()
    class R: text = CPC
    monkeypatch.setattr(c, '_get', lambda *a, **k: R())
    nino = cc.nino_weekly()
    fake = {'status': 'recibido', 'data': {'nino': nino, 'headwaters': None, 'rivers': None, 'dams': None,
            'alerts': [{'basin': 'alto-iguazu', 'group': 'Iguazú', 'name': 'Alto Iguazú', 'where': 'w', 'level': 'Alerta', 'why': ['x'],
                        'median_mm': 120, 'arrivals': [{'place': 'Cataratas', 'window': ['2026-10-20', '2026-10-23']}], 'actions': ['a']}],
            'maps': cc.maps(), 'errors': {},
            'weather': {'stations': {'parana-zarate': {'id': 'parana-zarate', 'place': 'Zárate', 'river': 'Paraná', 'nivel': 'Alerta', 'pmin': 999.0, 'pmin_cuando': '15/10 03:00',
                                                       'eventos': [{'nivel': 'Alerta', 'tipo': 'Sudestada', 'cuando': '14/10 a 15/10', 'texto': 't'}]}},
                        'sudestada': {'nivel': 'Alerta', 'texto': 'Viento del sudeste durante 16 horas.', 'horas': 16, 'desde': '14/10 08:00', 'hasta': '15/10 00:00'}}}}
    monkeypatch.setattr(cc, 'analyze', lambda: fake)
    r = app.test_client().get('/api/fuentes/cuenca-informe')
    assert r.status_code == 200 and r.data[:5] == b'%PDF-' and 'attachment' in r.headers['Content-Disposition']
    d = cr.build_data(fake['data'])
    assert d['worst'] == 'Alerta' and 'Alto Iguazú' in d['summary'][1] and d['pictures'] == []
    assert d['weather']['rows'][0]['place'] == 'Zárate' and any('sudestada' in x for x in d['summary'])


def test_niveles_por_altura_oficial_e_ina_merge():
    lv = {'alert': 6.5, 'evac': 7.0}
    assert [cc.height_level(h, lv, 'Paraná') for h in (4.0, 5.6, 6.6, 7.1)] == ['Normal', 'Atención', 'Alerta', 'Evacuación']
    assert cc.height_level(8.6, {'alert': 10.5, 'evac': 13.5}, 'Iguazú') == 'Atención'
    st = [{'id': 'parana-corrientes', 'river': 'Paraná', 'place': 'Corrientes', 'danger': 'Normal'}]
    ina = {'levels': {'parana-corrientes': {'alert': 6.5, 'evac': 7, 'low': 1.83}},
           'heights': {'parana-corrientes': [('2026-10-05', 4.6), ('2026-10-12', 4.99)]},
           'forecast': {'by_site': {'parana-corrientes': [{'date': '2026-10-20', 'min': 5.2, 'central': 5.67, 'max': 6.0}]}}}
    out = cc.merge_ina(st, ina)[0]
    assert out['ina']['height'] == 4.99 and out['ina']['change_7d'] == 0.39 and out['ina']['to_alert'] == 1.51
    assert out['ina']['level'] == 'Normal' and out['ina']['forecast_level'] == 'Atención' and out['peak_danger'] == 'Atención'
    assert cc.ina_url('datos', siteCode=19, varId=2).endswith('/datos&siteCode=19&varId=2')


def test_prediccion_lluvia_crecida_en_altura():
    basins = [{'id': 'alto-iguazu', 'name': 'Alto Iguazú', 'where': 'w', 'status': 'recibido', 'p_ge100': 45, 'p_ge200': 0, 'ratio': 1.2,
               'median_mm': 110, 'rain10_mm': 100, 'rain_center': '2026-10-17'}]
    stations = [{'id': 'iguazu-cataratas', 'place': 'Puerto Iguazú', 'river': 'Iguazú',
                 'ina': {'height': 18.0, 'alert': 25, 'evac': 28, 'level': 'Normal'}}]
    normals = {'rain_rise': {'iguazu-cataratas': {'height': {'per10mm': 0.8, 'r': 0.6, 'cases': 140, 'rain_alert_mm': 120, 'rain_evac_mm': 190}}}}
    a = cc.early_warning(basins, stations, [], normals)[0]
    p = a['prediction']
    assert p['kind'] == 'altura' and p['rise_m'] == 8.0 and p['to_m'] == 26.0 and p['level'] == 'Alerta'
    assert a['level'] == 'Alerta' and any('20 años' in w for w in a['why'])


def test_relacion_lluvia_crecida_sintetica():
    import pytest
    pytest.importorskip("numpy")
    import random
    import normales_cuenca as nc
    random.seed(2)
    n = 3000
    rain = [0.0] * n
    for t0 in range(40, n - 20, 45):                       # una tormenta de 3 días cada 45 días
        for k in range(3):
            rain[t0 + k] = random.uniform(15, 50)
    q = []
    for t in range(n):                                     # embalse lineal con 3 días de demora: 30 m³/s por mm
        q.append(1000 + sum(30 * rain[s] * 0.85 ** (t - 3 - s) for s in range(max(0, t - 60), t - 2)))
    r = nc.rain_rise(rain, q, (2, 8), {'q5': 4000})
    assert r and 100 < r['per10mm'] < 800 and r['r'] > 0.5 and r['cases'] >= 20


def test_compute_arma_cifras_de_referencia():
    import pytest
    pytest.importorskip("numpy")
    import random
    import normales_cuenca as nc
    random.seed(4)
    n = 20 * 365
    rain = [0.0] * n
    for t0 in range(30, n - 20, 40):
        for k in range(3):
            rain[t0 + k] = random.uniform(15, 50)
    q = [round(1500 + sum(40 * rain[s] * 0.85 ** (t - 3 - s) for s in range(max(0, t - 50), t - 2))) for t in range(n)]
    h = [round(100 * (5 + (v - 1500) / 1500)) for v in q]
    cache = {'start': '2005-01-01', 'cells': {}, 'q': {'iguazu-cataratas': q, 'parana-eldorado': [None, None] + q[:-2]},
             'h': {'iguazu-cataratas': h}, 'rain': {'alto-iguazu': [round(10 * r) for r in rain], 'medio-iguazu': [round(10 * r) for r in rain]}}
    d = nc.compute(cache)
    st = d['stations']['iguazu-cataratas']
    assert st['return_periods']['q2'] < st['return_periods']['q20'] and st['height_record']['value'] > 5
    assert 'lags' not in d and d['travel_times'] == {}          # sólo con alturas medidas en las dos escalas
    rr = d['rain_rise']['iguazu-cataratas']
    assert rr['discharge']['per10mm'] > 0 and rr['height']['per10mm'] > 0


def test_tendencia_y_dias_hasta_alerta():
    hs = [(f'2026-10-{d:02d}', 4.0 + 0.05 * (d - 5)) for d in range(5, 13)]
    sl = cc.trend(hs)
    assert abs(sl - 0.05) < 1e-6
    assert cc.days_to(6.5, 4.35, sl) == 43 and cc.days_to(6.5, 4.35, -0.02) is None and cc.days_to(4, 4.35, sl) is None
    st = cc.merge_ina([{'id': 'parana-corrientes', 'river': 'Paraná', 'place': 'Corrientes'}],
                      {'levels': {'parana-corrientes': {'alert': 6.5, 'evac': 7}}, 'heights': {'parana-corrientes': hs}, 'forecast': {}})[0]
    assert st['ina']['trend_m_day'] == 0.05 and st['ina']['days_to_alert'] == 43 and st['ina']['days_to_evac'] == 53


def test_resumen_portada(monkeypatch):
    from api.index import app
    cc._CACHE.clear()
    hs = [(f'2026-10-{d:02d}', 6.6 + 0.05 * (d - 5)) for d in range(5, 13)]
    monkeypatch.setattr(cc, 'ina_all', lambda today=None: {'levels': {'parana-corrientes': {'alert': 6.5, 'evac': 7.0}, 'parana-goya': {'alert': 5.2, 'evac': 5.7}},
                                                          'heights': {'parana-corrientes': hs, 'parana-goya': [('2026-10-12', 3.0)]}, 'forecast': {}})
    j = app.test_client().get('/api/fuentes/alertas-resumen').get_json()
    d = j['data']
    assert j['status'] == 'recibido' and d['total'] == 2 and d['counts']['Alerta'] == 1
    assert d['stations'][0]['place'] == 'Corrientes' and d['stations'][0]['pct_alert'] == 107 and d['rising'] == 1
    cc._CACHE.clear()


def test_informe_de_localidad(monkeypatch):
    import pytest
    pytest.importorskip("typst")
    from api.index import app
    st = cc.merge_ina([{'id': 'parana-goya', 'river': 'Paraná', 'place': 'Goya', 'lat': -29.1, 'lon': -59.3, 'status': 'sin dato'}],
                      {'levels': {'parana-goya': {'alert': 5.2, 'evac': 5.7, 'low': 2.23}},
                       'heights': {'parana-goya': [(f'2026-10-{d:02d}', 5.2 + 0.08 * (d - 5)) for d in range(5, 13)]},
                       'forecast': {'by_site': {'parana-goya': [{'date': '2026-10-20', 'min': 5.7, 'central': 6.0, 'max': 6.3}]}}})
    wx = {'stations': {'parana-goya': {'id': 'parana-goya', 'place': 'Goya', 'river': 'Paraná', 'nivel': 'Alerta', 'pmin': 998.4, 'pmin_cuando': '15/10 06:00',
                                       'caida3h': 5.2, 'caida24h': 9.0, 'frente': 13, 'rafaga': 85,
                                       'eventos': [{'nivel': 'Alerta', 'tipo': 'Frente frío', 'cuando': '15/10', 'texto': 'La máxima baja 13 °C.'}]}}}
    fake = {'status': 'recibido', 'data': {'rivers': {'stations': st, 'actions': cc.ACTIONS}, 'alerts': [], 'maps': {}, 'errors': {}, 'weather': wx}}
    monkeypatch.setattr(cc, 'analyze', lambda: fake)
    monkeypatch.setenv('DOTS_REPORT_IMAGERY', '0')
    c = app.test_client()
    r = c.get('/api/fuentes/localidad-informe?id=parana-goya')
    assert r.status_code == 200 and r.data[:5] == b'%PDF-' and 'Goya' in r.headers['Content-Disposition']
    assert c.get('/api/fuentes/localidad-informe?id=xx').status_code == 400
    import cuenca_report as cr
    d = cr.local_data(fake['data'], 'parana-goya')
    assert d['level'] == 'Evacuación' and d['to_alert'] == 'superado' and d['phones'][0][0] == '103'
    assert d['weather']['level'] == 'Alerta' and any('frente frío' in x for x in d['summary'])


def test_informe_de_localidad_ampliado():
    import cuenca_report as cr
    st = [{**cc._st(s), 'status': 'sin dato'} for s in cc.STATIONS]
    basins = [{'id': b['id'], 'name': b['name'], 'where': b['where'], 'status': 'recibido', 'median_mm': 120, 'p10_mm': 40, 'p90_mm': 200,
               'ratio': 2.1, 'p_ge100': 60, 'p_ge200': 10, 'rain_center': '2026-10-16', 'rain_from': '2026-10-15', 'rain_to': '2026-10-18'} for b in cc.BASINS]
    dams = [{'id': 'itaipu', 'name': 'Itaipú', 'river': 'Paraná', 'note': 'n', 'outlet': 'parana-posadas', 'status': 'recibido',
             'date': '2026-10-12', 'inflow': 1, 'outflow': 2, 'level': 'alto'}]
    d = cr.local_data({'rivers': {'stations': st}, 'headwaters': {'basins': basins}, 'dams': {'dams': dams}, 'alerts': [],
                       'nino': {'phase': 'Niño fuerte', 'week': '2026-10-07', 'regions': [{'id': 'nino34', 'anom': 1.9}]}}, 'parana-goya')
    names = {b['name'] for b in d['basins']}
    assert 'Alto Iguazú' in names and 'Cuiabá' in names and 'Ibicuí' not in names     # Paraná y Paraguay sí; Uruguay no
    assert [x['name'] for x in d['dams']] == ['Itaipú']
    assert any(u['place'] == 'Bella Vista' for u in d['upstream']) and d['downstream'][0]['place'] == 'Reconquista'
    assert d['nino']['phase'] == 'Niño fuerte' and any('cabeceras' in l for l in d['summary'])


def _jpeg(color):
    """Miniatura PNG de un solo color (nombre histórico)."""
    import pngmini
    return pngmini.encode_rgba(30, 20, [[tuple(color) + (255,)] * 30 for _ in range(20)]) + b''


def test_foto_satelital_obligatoria(monkeypatch):
    import cuenca_report as cr
    import vegetation as veg
    s = next(x for x in cc.STATIONS if x['id'] == 'parana-goya')
    today = date(2026, 10, 13)
    monkeypatch.setenv('DOTS_REPORT_IMAGERY', '1')
    assert cr.cloud_fraction(_jpeg((240, 240, 240))) > 0.9 and cr.cloud_fraction(_jpeg((40, 90, 60))) < 0.1
    # 1) óptico: la Sentinel-2 más nueva está nublada, la anterior despejada; Landsat no hay
    items = {'sentinel-2-l2a': [{'id': f'S2A_{k}', 'properties': {'datetime': f'2026-10-{10 - k:02d}T13:50:00Z'}, 'geometry': None} for k in range(2)],
             'landsat-c2-l2': [], 'sentinel-1-rtc': [{'id': 'S1A_x', 'properties': {'datetime': '2026-10-11T09:00:00Z'}, 'geometry': None}]}
    class J:
        def __init__(self, j): self._j = j
        def json(self): return self._j
    seen = []
    def post(url, body, timeout=30):
        seen.append(body['collections'][0]); assert body['datetime'] >= '2026-09-28'
        return J({'features': items[body['collections'][0]]})
    monkeypatch.setattr(veg.c, '_post', post)
    monkeypatch.setattr(veg, '_pc_stats', lambda iid, f, e: {'mean': 0.3 if iid.endswith('_0') else 0.95})
    class R: ok = True; content = b'\x89PNG\r\n\x1a\n' + b'0' * 6000
    monkeypatch.setattr(veg.c.SESSION, 'post', lambda *a, **k: R())
    p = cr.local_picture(s, today)
    assert p['sensor'].startswith('Sentinel-2') and p['date'] == '09/10/2026' and p['clear'] == 95 and p['age'] == 4
    # 2) sin óptico despejado: radar Sentinel-1, que ve a través de las nubes
    monkeypatch.setattr(veg, '_pc_stats', lambda *a: {'mean': 0.2})
    p = cr.local_picture(s, today)
    assert p['sensor'].startswith('Sentinel-1') and p['age'] == 2
    # 3) sin radar ni mosaico de referencia: VIIRS/MODIS del día menos nublado
    items['sentinel-1-rtc'] = []
    monkeypatch.setattr(cr, 'reference_picture', lambda *a, **k: None)
    clear_day = (today - timedelta(days=2)).isoformat()
    monkeypatch.setattr(cr, '_image', lambda urls, timeout=12: _jpeg((40, 90, 60)) if clear_day in urls[0] and 'Terra' in urls[0] else _jpeg((240, 240, 240)))
    p = cr.local_picture(s, today)
    assert p['sensor'].startswith('MODIS (Terra)') and p['age'] == 2 and p['clear'] > 90
    # 4) nada responde: el informe lo dice
    monkeypatch.setattr(cr, '_image', lambda *a, **k: None)
    p = cr.local_picture(s, today)
    assert p['image'] is None and 'Sentinel-2' in p['missing'] and 'radar' in p['missing'] and 'VIIRS/MODIS' in p['missing']


def test_carbono_soilgrids_en_t_ha(monkeypatch):
    import sustainability as sus
    raw = {'type': 'Feature', 'properties': {'layers': [{'name': 'ocs', 'unit_measure': {'d_factor': 10, 'mapped_units': 't/ha', 'target_units': 'kg/m²'},
           'depths': [{'label': '0-30cm', 'values': {'mean': 35, 'Q0.05': 20, 'Q0.95': 52}}]}]}}
    monkeypatch.setattr(sus.c, 'soilgrids', lambda *a, **k: {'data': raw, 'point_used': None, 'source_url': 'x'})
    d = sus.carbon(-29.2, -59.04, area_ha=100)['data']
    assert d['soc_t_ha'] == 35 and d['soc_t_ha_range'] == [20, 52] and d['soc_total_t'] == 3500


def test_maps_incluye_crecidas_gibs():
    m = cc.maps()
    f = m['flood']
    assert 'MODIS_Combined_Flood_3-Day' in f['layers'][0] and 'VIIRS_Combined_Flood_3-Day' in f['layers'][1]
    assert 'epsg4326' in f['layers'][0] and f['base'] and f['caption']


def test_carta_de_recomendaciones():
    import datetime, re, cuenca_report as cr, recomendaciones as rc
    st = [{**cc._st(s), 'status': 'sin dato'} for s in cc.STATIONS]
    by = {s['id']: s for s in st}
    by['paraguay-humaita']['ina'] = {'height': 8.78, 'date': '2026-12-30', 'level': 'Evacuación', 'alert': 6.5, 'evac': 7}
    D, hoy = {'rivers': {'stations': st, 'actions': cc.ACTIONS}}, datetime.date(2026, 12, 30)
    for s in cc.STATIONS:                                    # todas las localidades tienen carta, y ninguna sin medición dice «normal»
        x = cr.letter_data(D, s['id'], hoy)
        assert [v['id'] for v in x['cinco']] == ['rio', 'demora', 'norte', 'zona', 'nino'] and all(v['hoy'] and v['hacer'] for v in x['cinco'])
        assert x['rec']['municipio'] and x['rec']['vecinos'] and x['rec']['lugar']
        if s['id'] != 'paraguay-humaita':
            assert 'normal' not in x['level_text'] and 'Confirmar la altura' in x['now']
    assert 'como en evacuación' in cr.letter_data(D, 'paraguay-pilar', hoy)['level_text']
    assert cr.letter_data(D, 'paraguay-pilar', hoy)['country'] == 'Paraguay'
    tsx = open('src/site/CuencaPanel.tsx', encoding='utf8').read()
    for _, url in rc.GUIA:                                   # cada enlace de la carta tiene su lugar en la página
        if url.startswith('/alertas#'):
            assert f'id="{url.split("#")[1]}"' in tsx


def test_demora_segun_el_nivel_del_rio():
    t = {'iguazu-cataratas>parana-corrientes': {'days': 5, 'lo': 3, 'hi': 8, 'cases': 38},
         'iguazu-cataratas>parana-rosario': {'days': 14, 'lo': 10, 'hi': 20, 'cases': 12},
         'parana-corrientes>parana-rosario': {'days': 16.5, 'lo': 10, 'hi': 34, 'cases': 30, 'corte': 6.5,
                                              'baja': {'days': 14, 'lo': 10, 'hi': 19, 'cases': 22}, 'alta': {'days': 31.5, 'lo': 26, 'hi': 39, 'cases': 8}}}
    st = lambda h: [{'id': 'parana-corrientes', 'ina': {'height': h}}]
    k = 'parana-corrientes>parana-rosario'
    assert cc.travel_now(t, st(4.5))[k]['hi'] == 19 and cc.travel_now(t, st(6.5))[k]['lo'] == 26
    assert cc.travel_now(t, st(None))[k]['hi'] == 34 == cc.travel_now(t, [])[k]['hi']     # sin altura de hoy: todas las crecidas
    alto = cc.travel_range('iguazu-cataratas', 'parana-rosario', cc.travel_now(t, st(8.3)))
    assert (alto['lo'], alto['hi'], alto['estado']) == (29, 47, 'alta')                    # el valle lleno frena también lo del Iguazú
    assert cc.travel_range('iguazu-cataratas', 'parana-rosario', cc.travel_now(t, st(4)))['hi'] == 20


def test_onda_entera_distingue_crecidas_altas_y_bajas():
    import math, pytest
    pytest.importorskip('numpy')
    import normales_cuenca as nc
    ev = [(c, 3 if i % 2 else 6, 10 if i % 2 else 28) for i, c in enumerate(range(150, 7000, 200))]
    up = [2 + sum(a * math.exp(-((t - c) / 10) ** 2) for c, a, _ in ev) for t in range(7300)]
    dn = [2 + sum(a * math.exp(-((t - c - d) / 10) ** 2) for c, a, d in ev) for t in range(7300)]
    r = nc.wave_travel(up, dn, 6.5)
    assert r['baja']['days'] == 10 and r['alta']['days'] == 28 and r['alta']['cases'] >= 10
