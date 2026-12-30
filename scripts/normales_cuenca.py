"""Cifras de referencia de la Cuenca del Plata (corre en GitHub Actions, gratis y por partes).

Para cada localidad ribereña:
  - Caudal (GloFAS, Copernicus, 20 años): normal por fecha, crecidas de 2, 5 y 20 años (Gumbel) y máximo con su fecha.
  - Altura (INA, escalas de Prefectura, 20 años): máximo registrado con su fecha.
  - Días que tarda el pico de una crecida entre escalas, con alturas medidas del INA y crecida por crecida.
Para el río de salida de cada cuenca, con 20 años de lluvia diaria (NASA POWER) en sus subcuencas:
  - cuántos m³/s y cuántos centímetros sube por cada 10 mm de lluvia acumulada en 10 días;
  - cuánta lluvia hizo falta, en la mediana de los casos, para pasar el nivel de alerta y el de evacuación.
Represas de Brasil (ONS): caudal normal por fecha.

Open-Meteo gratis permite 5.000 consultas por hora y 10.000 por día: el script baja hasta MAX_POR_CORRIDA
localidades por corrida y guarda lo bajado en scripts/cache/ (comprimido). La tarea corre todos los días
hasta completar; después, una vez por año.

Uso: python scripts/normales_cuenca.py [salida.json]
"""
import gzip, json, math, os, sys, time
from datetime import date, timedelta

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import cuenca  # noqa: E402

FLOOD = cuenca.FLOOD
POWER_DAILY = 'https://power.larc.nasa.gov/api/temporal/daily/point'
POWER_CLIM = 'https://power.larc.nasa.gov/api/temporal/climatology/point'
Y0, Y1 = 2005, 2024
STEP = 0.05
PAUSE = int(os.environ.get('NORMALES_PAUSA', '380'))
MAX_POR_CORRIDA = int(os.environ.get('NORMALES_MAX', '16'))
CACHE = os.path.join(HERE, 'cache', 'cuenca_series.json.gz')
UA = {'User-Agent': 'DOTS-Campo normales (GitHub Actions)'}


def get(url, params=None, tries=4, timeout=180):
    for i in range(tries):
        r = requests.get(url, params=params, headers=UA, timeout=timeout)
        if r.status_code == 429 and i < tries - 1:
            time.sleep(PAUSE * (i + 1)); continue
        r.raise_for_status()
        return r.json()


def key(d):
    return f'{d.month:02d}-{(d.day // 5) * 5:02d}'


def quant(xs, q):
    xs = sorted(xs); pos = (len(xs) - 1) * q; lo = int(pos); hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def dates(start, n):
    d0 = date.fromisoformat(start)
    return [(d0 + timedelta(days=i)).isoformat() for i in range(n)]


# ───────────────────────────── caché ─────────────────────────────
def load_cache(path=CACHE):
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    for k in ('q', 'cells', 'rain', 'h'):
        c.setdefault(k, {})
    c.setdefault('start', f'{Y0}-01-01')
    return c


def save_cache(c, path=CACHE):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, 'wt', encoding='utf-8') as f:
        json.dump(c, f, separators=(',', ':'))


# ───────────────────────────── cálculos ─────────────────────────────
def doy_percentiles(times, values):
    """{'MM-DD': {min, p10, p25, p50, p75, p90, p97, max}} con ventana de ±7 días alrededor de cada clave."""
    by_day = {}
    for t, v in zip(times, values):
        if v is not None:
            by_day.setdefault(t[5:], []).append(v)
    out = {}
    ref = date(2001, 1, 1)
    for n in range(365):
        d = ref + timedelta(days=n)
        k = key(d)
        if k in out:
            continue
        mid = date(2001, d.month, min(d.day + 2, 28))
        vals = []
        for off in range(-7, 8):
            vals += by_day.get((mid + timedelta(days=off)).strftime('%m-%d'), [])
        if len(vals) >= 30:
            out[k] = {'min': round(min(vals)), **{f'p{p}': round(quant(vals, p / 100)) for p in (10, 25, 50, 75, 90, 97)},
                      'max': round(max(vals))}
    return out


def gumbel(times, values):
    """Crecidas de 2, 5 y 20 años (Gumbel por momentos sobre máximos anuales) y el máximo con su fecha."""
    peaks, when = {}, {}
    for t, v in zip(times, values):
        if v is not None and v > peaks.get(t[:4], -1):
            peaks[t[:4]] = v; when[t[:4]] = t
    xs = list(peaks.values())
    if len(xs) < 10:
        return None
    m = sum(xs) / len(xs); sd = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** .5
    beta = sd * math.sqrt(6) / math.pi; mu = m - 0.5772 * beta
    q = lambda T: mu - beta * math.log(-math.log(1 - 1 / T))
    top = max(peaks, key=peaks.get)
    return {'q2': round(q(2)), 'q5': round(q(5)), 'q20': round(q(20)), 'years': len(xs), 'method': 'Gumbel, máximos anuales',
            'max': round(peaks[top]), 'max_date': when[top]}


def record(times, values):
    best = None
    for t, v in zip(times, values):
        if v is not None and (best is None or v > best[1]):
            best = (t, v)
    return {'value': round(best[1], 2), 'date': best[0]} if best else None


def clean_heights(series, top=45.0, low=-3.0, jump=2.5):
    """Alturas en metros sin lecturas imposibles: fuera de rango (el INA trae rellenos como 1e12) o pico de UN solo día que
    sube y vuelve al mismo lugar. Un salto grande que se sostiene es una crecida real (Iguazú, junio de 2014: +26 m) y queda."""
    xs = [None if v is None or not low <= v <= top else v for v in series]
    out = list(xs)
    for i in range(1, len(xs) - 1):
        p, v, n = xs[i - 1:i + 2]
        if None in (p, v, n):
            continue
        if (v - p) * (v - n) > 0 and min(abs(v - p), abs(v - n)) > jump and abs(p - n) < 0.3 * min(abs(v - p), abs(v - n)):
            out[i] = None
    return out


def peak_travel(up, down, max_days=15, min_cases=10, pct=75, sep=20, prom=0.8):
    """Días que tarda el pico de una crecida entre dos escalas, con alturas MEDIDAS (m) y crecida por crecida.
    Pico río arriba: máximo de ±20 días, sobre el percentil 75 y con al menos 0,8 m de subida y de bajada. Se busca el máximo
    río abajo entre 3 días antes y `max_days` después, y se acepta si las dos crecidas tienen la misma forma (r ≥ 0,7).
    Devuelve mediana, 1 de cada 10 (lo), 9 de cada 10 (hi) y casos. Con menos de `min_cases` crecidas, None."""
    import numpy as np
    def arr(x):
        h = np.array([np.nan if v is None else v for v in x], float); ok = np.isfinite(h)
        if ok.sum() < 365:
            return None
        idx = np.arange(len(h)); f = np.interp(idx, idx[ok], h[ok]); i = 0
        while i < len(h):                                   # huecos de más de 3 días: siguen sin dato
            if ok[i]:
                i += 1; continue
            j = i
            while j < len(h) and not ok[j]:
                j += 1
            if j - i > 3:
                f[i:j] = np.nan
            i = j
        return f
    n = min(len(up), len(down)); a, b = arr(up[:n]), arr(down[:n])
    if a is None or b is None:
        return None
    th = np.nanpercentile(a, pct); days = []
    for i in range(sep, n - 60):
        w = a[i - sep:i + sep + 1]
        if not np.isfinite(a[i]) or a[i] < th or not np.isfinite(w).any() or int(np.nanargmax(w)) != sep:
            continue
        if a[i] - np.nanmin(a[max(0, i - 45):i + 1]) < prom or a[i] - np.nanmin(a[i:i + 46]) < prom:
            continue
        w = b[i - 3:i + max_days + 1]
        if np.isnan(w).any() or int(w.argmax()) in (0, len(w) - 1):
            continue
        d = float(np.where(w >= w.max() - 0.02)[0].mean()) - 3      # centro de la meseta del pico
        k = int(round(d)); x, y = a[i - 15:i + 16], b[max(0, i - 15 + k):i + 16 + k]
        if len(y) != len(x) or np.isnan(x).any() or np.isnan(y).any() or np.corrcoef(x, y)[0, 1] < 0.7:
            continue
        days.append(d)
    if len(days) < min_cases:
        return None
    lo, med, hi = (max(0.0, float(v)) for v in np.percentile(days, (10, 50, 90)))
    return {'days': round(med, 1), 'lo': math.floor(lo), 'hi': math.ceil(hi), 'cases': len(days)}


def wave_travel(up, down, cut, max_days=50, half=25, pct=75, min_low=10, min_high=5):
    """La demora según la altura del río. Con el río encauzado la crecida va rápido; cuando supera el nivel de alerta (`cut`, m)
    se derrama en el valle, que guarda agua y la frena. Para cada crecida se busca el corrimiento (0 a `max_days` días) que mejor
    superpone 51 días de río arriba con los de río abajo (r ≥ 0,8): usa la onda entera, no sólo el día del pico, y sirve con picos chatos.
    Devuelve {'corte', 'baja', 'alta', 'todas'}, cada una con days/lo/hi/cases (o None si hay pocas crecidas)."""
    import numpy as np
    def arr(x):
        h = np.array([np.nan if v is None else v for v in x], float); ok = np.isfinite(h)
        if ok.sum() < 365:
            return None
        idx = np.arange(len(h)); f = np.interp(idx, idx[ok], h[ok]); f[~ok] = np.nan
        for i in np.flatnonzero(~ok):                       # huecos de hasta 3 días: se unen
            a, b = i, i
            while a > 0 and not ok[a]: a -= 1
            while b < len(h) - 1 and not ok[b]: b += 1
            if ok[a] and ok[b] and b - a <= 4:
                f[i] = h[a] + (h[b] - h[a]) * (i - a) / (b - a)
        return f
    n = min(len(up), len(down)); a, b = arr(up[:n]), arr(down[:n])
    if a is None or b is None:
        return None
    th = np.nanpercentile(a, pct); ev = []
    for i in range(45, n - max_days - half - 1):
        w = a[i - 20:i + 21]
        if np.isnan(w).any() or a[i] < th or int(w.argmax()) != 20:
            continue
        if a[i] - np.nanmin(a[i - 45:i + 1]) < 0.8 or a[i] - np.nanmin(a[i:i + 46]) < 0.8:
            continue
        x, y = a[i - half:i + half + 1], b[i - half:i + max_days + half + 1]
        if np.isnan(x).any() or np.isnan(y).any():
            continue
        rs = [np.corrcoef(x, y[s:s + len(x)])[0, 1] for s in range(max_days + 1)]
        s = int(np.nanargmax(rs))
        if rs[s] >= 0.8 and s < max_days:
            ev.append((float(a[i]), s))
    def res(v, least):
        if len(v) < least:
            return None
        lo, med, hi = np.percentile(v, (10, 50, 90))
        return {'days': round(float(med), 1), 'lo': math.floor(lo), 'hi': math.ceil(hi), 'cases': len(v)}
    return {'corte': cut, 'baja': res([s for h, s in ev if h < cut], min_low), 'alta': res([s for h, s in ev if h >= cut], min_high),
            'todas': res([s for _, s in ev], min_low)}


def rain_rise(rain, series, response, thresholds=None, window=10, min_rain=20, scale=1.0):
    """Relación lluvia → crecida, como se usa con un pronóstico: "si en los próximos 10 días llueven X mm…".
    rain y series: listas diarias alineadas (mm de la cuenca; m³/s o metros en el río de salida).
    Eventos: el día en que empieza a llover después de 3 días secos, si en los 10 días siguientes caen ≥ `min_rain` mm.
    Subida = máximo de la serie entre `desde` y `10 + hasta` días después, menos el valor del día de inicio.
    Devuelve la subida por cada 10 mm (mediana de cocientes, robusta), el ajuste lineal r, los casos y la
    lluvia mediana de los eventos en que el río cruzó cada umbral."""
    import numpy as np
    P = np.nan_to_num(np.asarray([np.nan if v is None else v for v in rain], float))
    S = np.asarray([np.nan if v is None else v for v in series], float)
    n = min(len(P), len(S)); P, S = P[:n], S[:n]
    lo, hi = int(response[0]), int(response[1])
    F = np.array([P[t:t + window].sum() for t in range(n)])      # lluvia de los próximos 10 días
    xs, ys = [], []
    before = {k: [] for k in (thresholds or {})}
    t = 1
    while t < n - window - hi - 1:
        start = P[t] >= 1 and P[max(0, t - 3):t].sum() < 5      # empieza a llover después de días secos
        if start and F[t] >= min_rain and not np.isnan(S[t]):
            fut = S[t + lo:t + window + hi + 1]
            if not np.isnan(fut).all():
                top = float(np.nanmax(fut))
                xs.append(float(F[t])); ys.append(top - float(S[t]))
                for k, th in (thresholds or {}).items():
                    if th is not None and S[t] < th <= top:
                        before[k].append(float(F[t]))
            t += window                                            # un evento por vez
        else:
            t += 1
    if len(xs) < 15:
        return None
    x, y = np.asarray(xs), np.asarray(ys)
    big = x >= 40
    xb, yb = (x[big], y[big]) if big.sum() >= 8 else (x, y)
    ratio = float(np.median(yb / xb))
    r = float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else 0.0
    med = lambda v: round(float(np.median(v))) if len(v) >= 3 else None
    return {'per10mm': round(10 * ratio * scale, 2), 'r': round(r, 2), 'cases': len(xs), 'window_days': window,
            **{f'rain_{k}_mm': med(v) for k, v in before.items()}, **{f'{k}_cases': len(v) for k, v in before.items()}}


# ───────────────────────────── descargas ─────────────────────────────
def pick_cells(stations, done=None):
    """Celda GloFAS del cauce principal: la de mayor caudal medio (últimos 30 días) en un 5x5 de ~10 km.
    De a una localidad por pedido, con reintentos: un corte de la API no tumba al resto."""
    out = dict(done or {})
    for st in stations:
        if st['id'] in out:
            continue
        cand = [(round(st['lat'] + dy * STEP, 3), round(st['lon'] + dx * STEP, 3)) for dy in range(-2, 3) for dx in range(-2, 3)]
        try:
            data = get(FLOOD, {'latitude': ','.join(str(c[0]) for c in cand), 'longitude': ','.join(str(c[1]) for c in cand),
                               'daily': 'river_discharge', 'past_days': 31, 'forecast_days': 1}, timeout=240)
        except Exception as e:
            print(f'[normales] celda {st["id"]}: {type(e).__name__}', flush=True)
            continue
        best = None
        for (la, lo), resp in zip(cand, data if isinstance(data, list) else [data]):
            qv = [v for v in (resp.get('daily') or {}).get('river_discharge') or [] if v is not None]
            m = sum(qv) / len(qv) if qv else -1
            if best is None or m > best[2]:
                best = (la, lo, m)
        if best and best[2] > 0:
            out[st['id']] = {'lat': best[0], 'lon': best[1], 'mean30': round(best[2])}
        time.sleep(4)
    return out


def fetch_station(cell):
    d = get(FLOOD, {'latitude': cell['lat'], 'longitude': cell['lon'], 'daily': 'river_discharge',
                    'start_date': f'{Y0}-01-01', 'end_date': f'{Y1}-12-31'})
    return [None if v is None else round(v) for v in d['daily']['river_discharge']]


def fetch_ina_heights(site):
    """Alturas diarias del INA 2005-2024 (por años, para no pedir de más). Lista alineada con la caché, en cm."""
    t = dates(f'{Y0}-01-01', (date(Y1, 12, 31) - date(Y0, 1, 1)).days + 1)
    idx = {d: i for i, d in enumerate(t)}
    out = [None] * len(t)
    for y in range(Y0, Y1 + 1):
        j = get(cuenca.ina_url('datos', timeStart=f'{y}-01-01', timeEnd=f'{y + 1}-01-01', siteCode=site, varId=2, format='json'), timeout=120)
        for r in j.get('data') or []:
            i = idx.get(str(r.get('timestart', ''))[:10])
            if i is not None and r.get('valor') is not None:
                out[i] = round(100 * float(r['valor']))
        time.sleep(1)
    return out


def fetch_basin_rain(basin):
    series = []
    for la, lo in basin['points']:
        d = get(POWER_DAILY, {'parameters': 'PRECTOTCORR', 'community': 'AG', 'latitude': la, 'longitude': lo,
                              'start': f'{Y0}0101', 'end': f'{Y1}1231', 'format': 'JSON'})
        p = d['properties']['parameter']['PRECTOTCORR']
        series.append([None if (v is None or v < -900) else v for _, v in sorted(p.items())])
        time.sleep(2)
    n = min(len(s) for s in series)
    out = []
    for i in range(n):
        vs = [s[i] for s in series if s[i] is not None]
        out.append(round(10 * sum(vs) / len(vs)) if vs else None)
    return out


def power_rain15(basin):
    months = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
    per = {m: [] for m in range(1, 13)}
    for la, lo in basin['points']:
        d = get(POWER_CLIM, {'parameters': 'PRECTOTCORR', 'community': 'AG', 'latitude': la, 'longitude': lo, 'format': 'JSON'})
        p = d['properties']['parameter']['PRECTOTCORR']
        for i, m in enumerate(months, 1):
            if p.get(m) is not None and p[m] > -900:
                per[i].append(p[m])
        time.sleep(2)
    return {str(m): round(15 * sum(v) / len(v)) for m, v in per.items() if v}


def dams():
    series = {}
    for y in range(Y0, Y1 + 1):
        r = requests.get(cuenca.ONS_CSV.format(year=y), headers=UA, timeout=180, stream=True)
        if r.status_code != 200:
            continue
        r.encoding = r.encoding or 'utf-8'
        for k, rows in cuenca.parse_ons(r.iter_lines(decode_unicode=True)).items():
            series.setdefault(k, []).extend(rows)
    return {k: {'period': f'{Y0}-{Y1}', 'doy': doy_percentiles([r[0] for r in rows], [r[2] for r in rows])} for k, rows in series.items()}


# ───────────────────────────── armado (sin red) ─────────────────────────────
def basin_rain_mean(cache, basins, n):
    out = []
    for i in range(n):
        vs = [cache['rain'][b['id']][i] for b in basins if i < len(cache['rain'][b['id']]) and cache['rain'][b['id']][i] is not None]
        out.append(sum(vs) / len(vs) / 10 if vs else None)
    return out


def compute(cache):
    n_all = max([len(v) for v in list(cache['q'].values()) + list(cache['h'].values())] or [0])
    t = dates(cache['start'], n_all)
    heights = {k: clean_heights([None if v is None else v / 100 for v in h]) for k, h in cache['h'].items()}
    stations = {}
    for st in cuenca.STATIONS:
        q = cache['q'].get(st['id']); h = cache['h'].get(st['id'])
        if not q and not h:
            continue
        e = {**cache['cells'].get(st['id'], {'lat': st['lat'], 'lon': st['lon']}), 'period': f'{Y0}-{Y1}'}
        if q:
            e['doy'] = doy_percentiles(t[:len(q)], q); e['return_periods'] = gumbel(t[:len(q)], q)
        if h:
            rec = record(t[:len(h)], heights[st['id']])
            if rec:
                e['height_record'] = rec
        stations[st['id']] = e
    # tiempos de llegada: todos los pares río abajo con escala medida (no se suman tramos cortos, que redondean a cero)
    travel = {}
    for ch in cuenca.CHAINS:
        ids = [x for x in ch['stations'] if x in heights and x not in cuenca.TRAVEL_SKIP]
        for i, u in enumerate(ids):
            for d in ids[i + 1:]:
                if f'{u}>{d}' not in travel:
                    r = peak_travel(heights[u], heights[d], cuenca.travel_window(u, d))
                    cut = cuenca.TRAVEL_CUT.get(u)
                    w = wave_travel(heights[u], heights[d], cut) if cut else None
                    if w and w['alta'] and w['todas']:      # hay crecidas grandes medidas: la demora se da según el nivel
                        r = {**w['todas'], 'corte': cut, 'alta': w['alta'], **({'baja': w['baja']} if w['baja'] else {})}
                    if r:
                        travel[f'{u}>{d}'] = r
    rise = {}
    for outlet in sorted({b['outlet'] for b in cuenca.BASINS}):
        bs = [b for b in cuenca.BASINS if b['outlet'] == outlet]
        if not all(b['id'] in cache['rain'] for b in bs):
            continue
        resp = (min(b['response'][0] for b in bs), max(b['response'][1] for b in bs))
        entry = {'basins': [b['id'] for b in bs], 'response': list(resp)}
        if outlet in cache['q']:
            n = len(cache['q'][outlet])
            rp = (stations.get(outlet) or {}).get('return_periods') or {}
            r = rain_rise(basin_rain_mean(cache, bs, n), cache['q'][outlet], resp, {'q5': rp.get('q5'), 'q20': rp.get('q20')})
            if r:
                entry['discharge'] = r
        if outlet in cache['h']:
            n = len(cache['h'][outlet])
            sc, alert, evac, _low = cuenca.INA_SITES.get(outlet, (None, None, None, None))
            r = rain_rise(basin_rain_mean(cache, bs, n), heights[outlet], resp,
                          {'alert': alert, 'evac': evac})
            if r:
                entry['height'] = r
        if 'discharge' in entry or 'height' in entry:
            rise[outlet] = entry
    return {'stations': stations, 'travel_times': travel, 'travel_period': f'{Y0}-{Y1}', 'rain_rise': rise}


def main(path):
    prev = {}
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding='utf-8'))
        except ValueError:
            prev = {}
    if prev.get('complete') and str(prev.get('updated', ''))[:4] == str(date.today().year) and os.environ.get('NORMALES_FORZAR') != '1':
        print('[normales] completas para este año: nada que hacer.', flush=True)
        return
    cache = load_cache()
    errors = []
    def note(what, e):
        msg = f'{what}: {type(e).__name__} {str(e)[:160]}'
        errors.append(msg); print(f'[normales] {msg}', flush=True)
    # celdas del cauce principal; si una cambia, el caudal bajado con la celda vieja se descarta
    before = dict(cache['cells'])
    try:
        cache['cells'] = pick_cells(cuenca.STATIONS, cache['cells'])
    except Exception as e:
        note('celdas GloFAS', e)
    for sid, cell in cache['cells'].items():
        used = cache.setdefault('q_cell', {}).get(sid)
        if sid in cache['q'] and used != [cell['lat'], cell['lon']]:
            del cache['q'][sid]
    missing = [s['id'] for s in cuenca.STATIONS if s['id'] not in cache['cells']]
    if missing:
        note('celdas pendientes', RuntimeError(', '.join(missing)))
    save_cache(cache)
    # alturas del INA (sin límite de consultas): todas las localidades que tienen escala
    for sid, (site, *_r) in cuenca.INA_SITES.items():
        if sid not in cache['h']:
            try:
                cache['h'][sid] = fetch_ina_heights(site); save_cache(cache)
                print(f'[normales] alturas INA {sid}: listas', flush=True)
            except Exception as e:
                note(f'alturas INA {sid}', e)
    # lluvia de las subcuencas (NASA POWER)
    for b in cuenca.BASINS:
        if b['id'] not in cache['rain']:
            try:
                cache['rain'][b['id']] = fetch_basin_rain(b); save_cache(cache)
                print(f'[normales] lluvia {b["name"]}: lista', flush=True)
            except Exception as e:
                note(f'lluvia {b["id"]}', e)
    # caudales GloFAS: hasta MAX_POR_CORRIDA por día (límites gratuitos de Open-Meteo)
    pending = [s for s in cuenca.STATIONS if s['id'] not in cache['q'] and s['id'] in cache['cells']]
    for st in pending[:MAX_POR_CORRIDA]:
        try:
            cell = cache['cells'][st['id']]
            cache['q'][st['id']] = fetch_station(cell); cache['q_cell'][st['id']] = [cell['lat'], cell['lon']]; save_cache(cache)
            print(f'[normales] caudal {st["river"]} · {st["place"]}: listo', flush=True)
        except Exception as e:
            note(f'caudal {st["id"]}', e)
        time.sleep(PAUSE)
    try:
        data = compute(cache)
    except Exception as e:
        note('cálculo', e); data = {'stations': {}, 'travel_times': {}, 'rain_rise': {}}
    basins = prev.get('basins') or {}
    for b in cuenca.BASINS:
        if b['id'] not in basins:
            try:
                basins[b['id']] = {'rain15_by_month': power_rain15(b), 'source': 'NASA POWER climatología (PRECTOTCORR, mm/día × 15)'}
            except Exception as e:
                note(f'normal de lluvia {b["id"]}', e)
    data['basins'] = basins
    data['dams'] = prev.get('dams') or {}
    if not data['dams']:
        try:
            data['dams'] = dams()
        except Exception as e:
            note('represas', e)
    data['errors'] = errors[:20] + (errors[-20:] if len(errors) > 20 else [])
    data['updated'] = date.today().isoformat()
    data['complete'] = len(cache['q']) == len(cuenca.STATIONS) and len(cache['cells']) == len(cuenca.STATIONS)
    data['progress'] = f"{len(cache['q'])} de {len(cuenca.STATIONS)} localidades con caudal"
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print(f"[normales] {data['progress']} · {len(data['travel_times'])} tramos · {len(data['rain_rise'])} relaciones lluvia-crecida", flush=True)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join('data', 'cuenca_normales.json'))
