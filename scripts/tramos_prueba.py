"""Prueba silenciosa del cálculo de crecida por tramos (Corrientes → Goya … Rosario). NO se muestra en el sitio.

Todos los días guarda en la rama `datos` (data/tramos_prueba.json) qué altura daban a 1-20 días dos cálculos de DOTS y el pronóstico
oficial del INA, y después lo que midió el río, para saber quién acierta. Mientras no le gane al INA, el sitio muestra sólo el del INA.

· tramos: el río se parte en celdas; la crecida baja a `v_cauce` km/día y, cuando el caudal pasa `q_desborde`, frena hasta `v_valle`
  porque el valle guarda agua. Entra el caudal de Corrientes (altura del INA y su curva) y el aporte del camino (GloFAS).
· estad: regresión con la altura de la ciudad y la de Corrientes de los últimos 25 días.
Supuesto: Corrientes queda en la altura de hoy. Coeficientes 2005-2024 en tramos_coef.json; por encima de 7,47 m en Corrientes extrapolan.
"""
import json, os, sys
from datetime import date, timedelta

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SALIDA = 'data/tramos_prueba.json'
DIAS, PLAZO, SUB, REF = 150, 20, 4, 'parana-corrientes'
G = np.linspace(2000, 70000, 681)


def coef():
    with open(os.path.join(HERE, 'tramos_coef.json'), encoding='utf-8') as f:
        return json.load(f)


def tabla(c):
    """Agua guardada en cada celda según el caudal que sale (m³/s · día)."""
    v = c['v_cauce'] + (c['v_valle'] - c['v_cauce']) * np.clip((G - c['q_desborde']) / c['q_ancho'], 0, 1)
    k = c['km'] / c['celdas'] / v
    return np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(G))]) + G[0] * k[0]


def correr(entrada, aporte, c, S=None):
    """Pasa el caudal por las celdas. Devuelve (caudal de salida por día, estado final)."""
    T = tabla(c); nc = c['celdas']; S = np.full(nc, np.interp(entrada[0], G, T)) if S is None else S.copy(); out = []
    for t in range(1, len(entrada)):
        for s in range(SUB):
            q = entrada[t - 1] + (entrada[t] - entrada[t - 1]) * (s + 1) / SUB
            for i in range(nc):
                o = float(np.interp(S[i], T, G)); S[i] = max(S[i] + (q + aporte[t] / nc - o) / SUB, 0); q = o
        out.append(q)
    return np.array(out), S


def altura(q, c):
    q = np.asarray(q, float); top = c['q_tope']
    return np.polyval(c['altura'], np.minimum(q, top) / 1e4) + np.maximum(q - top, 0) * c['pend_tope']


def pronostico(hr, h, lat, C, c):
    """hr y h: alturas diarias de Corrientes y de la ciudad (mismo largo); lat: aporte GloFAS. Devuelve (tramos, estad) a 1..20 días."""
    q = np.maximum(np.polyval(C['curva_corrientes'], hr), 4000); a = c['aporte'] * np.maximum(lat, -3000)
    y, S = correr(q, a, c)
    f, _ = correr(np.full(PLAZO + 1, q[-1]), np.full(PLAZO + 1, a[-1]), c, S)
    L = np.arange(1, PLAZO + 1); tr = altura(f, c) + (h[-1] - altura(y[-1], c)) * .97 ** L
    x = np.array([1, h[-1], h[-1] - h[-4], h[-1] - h[-8], hr[-1], hr[-1] - hr[-4], hr[-6], hr[-11], hr[-16], hr[-21], hr[-26], h[-1] ** 2, hr[-1] ** 2, hr[-1] * h[-1]])
    return [round(float(v), 2) for v in tr], [round(float(v), 2) for v in np.array(c['estad']) @ x]


def puntaje(pron, medido):
    """Error medio (m) y sesgo por método y plazo, sólo con días ya medidos. El INA se compara en sus mismas fechas."""
    err = {}
    for p in pron:
        d0 = date.fromisoformat(p['emitido'])
        for k, x in p['ciudades'].items():
            real = medido.get(k) or {}
            ina = {f['date']: f['central'] for f in x.get('ina') or []}
            for L in range(1, PLAZO + 1):
                d = (d0 + timedelta(days=L)).isoformat()
                if d not in real:
                    continue
                r = '1-5' if L <= 5 else '6-10' if L <= 10 else '11-20'
                for m, v in (('tramos', x['tramos'][L - 1]), ('estad', x['estad'][L - 1]), ('quieto', x['hoy'])):
                    err.setdefault(f'{k}|{r}|{m}', []).append(v - real[d])
                if d in ina:
                    for m, v in (('ina', ina[d]), ('tramos', x['tramos'][L - 1]), ('estad', x['estad'][L - 1])):
                        err.setdefault(f'{k}|fechas del INA|{m}', []).append(v - real[d])
    return {k: {'error_m': round(float(np.sqrt(np.mean(np.square(v)))), 2), 'sesgo_m': round(float(np.mean(v)), 2), 'casos': len(v)} for k, v in sorted(err.items())}


def diaria(pares, t):
    """Serie diaria sin huecos entre las fechas t (interpola). None si no hay lectura de los últimos 2 días o faltan más de 15."""
    by = dict(pares); ok = [i for i, d in enumerate(t) if d in by]
    if len(ok) < len(t) - 15 or ok[-1] < len(t) - 3:
        return None
    return np.interp(np.arange(len(t)), ok, [by[t[i]] for i in ok])


def main():
    import cuenca as cc
    import research_connectors as rc
    C = coef(); hoy = rc._now().date(); ids = list(C['ciudades'])
    hs = {k: cc.ina_heights(k, hoy, DIAS) for k in [REF] + ids}
    fin = min(hs[REF][-1][0], hoy.isoformat()); t = [(date.fromisoformat(fin) - timedelta(days=i)).isoformat() for i in range(DIAS - 5, -1, -1)]
    celdas = (cc.load_normals().get('stations') or {}); st = {s['id']: s for s in cc.STATIONS}
    pt = [celdas.get(k) or st[k] for k in [REF] + ids]
    r = rc.SESSION.get(cc.FLOOD, params={'latitude': ','.join(str(p['lat']) for p in pt), 'longitude': ','.join(str(p['lon']) for p in pt),
                                         'daily': 'river_discharge', 'start_date': t[0], 'end_date': t[-1]}, timeout=60)
    r.raise_for_status(); Q = {k: np.array(x['daily']['river_discharge'], float) for k, x in zip([REF] + ids, r.json())}
    hr = diaria(hs[REF], t)
    if hr is None:
        raise SystemExit('Corrientes sin alturas suficientes del INA')
    fc = cc.ina_forecast(hoy); ciudades = {}
    for k in ids:
        h = diaria(hs[k], t)
        if h is None or np.isnan(Q[k] - Q[REF]).any():
            print('sin datos:', k); continue
        a, b = pronostico(hr, h, Q[k] - Q[REF], C, C['ciudades'][k])
        ciudades[k] = {'hoy': round(float(h[-1]), 2), 'tramos': a, 'estad': b, 'ina': fc['by_site'].get(k) or [], 'ina_emitido': fc['issued']}
    if not ciudades:
        raise SystemExit('Ninguna ciudad con datos')
    try:
        with open(SALIDA, encoding='utf-8') as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    pron = [p for p in old.get('pronosticos') or [] if p['emitido'] != t[-1]] + [{'emitido': t[-1], 'corrientes_m': round(float(hr[-1]), 2),
            'corrientes_q': round(float(np.polyval(C['curva_corrientes'], hr[-1]))), 'ciudades': ciudades}]
    pron = sorted(pron, key=lambda p: p['emitido'])[-180:]
    med = {k: {**(old.get('medido') or {}).get(k, {}), **{d: v for d, v in hs[k] if d >= pron[0]['emitido']}} for k in ids}
    out = {'nota': 'Prueba interna, no usar como pronóstico. El oficial es el del INA.', 'actualizado': rc._now().isoformat(timespec='minutes'),
           'supuesto': 'Corrientes queda en la altura del día de emisión', 'puntaje': puntaje(pron, med), 'pronosticos': pron, 'medido': med}
    os.makedirs('data', exist_ok=True)
    with open(SALIDA, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    for k, x in ciudades.items():
        print(t[-1], k, 'hoy', x['hoy'], '| tramos 6/13 d', x['tramos'][5], x['tramos'][12], '| estad', x['estad'][5], x['estad'][12], '| INA', [(f['date'], f['central']) for f in x['ina']])


if __name__ == '__main__':
    main()
