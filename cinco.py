"""Las cinco variables de cada localidad y qué contingencia preparar con cada una:
el río, la demora, la lluvia en el norte, la lluvia en la zona y El Niño.

Reglas fijas y a la vista (UMBRAL). Son de DOTS y orientativas: las alertas oficiales son del INA, el SMN y la DMH.
"""
import cuenca as cc

UMBRAL = {'zona_5d': 50, 'zona_dia': 30, 'norte_ratio': 1.3, 'poco_margen': 3}   # mm, mm, veces lo normal, días
DESDE = {'Paraná': ['iguazu-cataratas', 'parana-corrientes'], 'Iguazú': ['iguazu-andresito'], 'Paraguay': ['paraguay-asuncion'],
         'Uruguay': ['uruguay-soberbio', 'uruguay-santotome'], 'Bermejo': []}
GRUPO = {'Iguazú': 'afluentes del Iguazú', 'Paraná': 'Alto Paraná', 'Paraguay': 'río Paraguay', 'Bermejo y Pilcomayo': 'Bermejo y Pilcomayo', 'Uruguay': 'Alto Uruguay'}


def cinco(d, sid):
    from cuenca_report import _days_txt, _graph, downstream_days, dm, m2, num
    st = {s['id']: s for s in (d.get('rivers') or {}).get('stations') or []}
    s = st[sid]; i = s.get('ina') or {}; lvl = i.get('level'); out = []
    alto = lvl in ('Alerta', 'Evacuación')

    # 1 · el río
    if i.get('height') is not None:
        t = i.get('trend_m_day')
        mov = '' if t is None else ', estable' if abs(t) <= 0.005 else f", {'sube' if t > 0 else 'baja'} {num(abs(t) * 100)} cm por día"
        hoy = f"{m2(i['height'])} el {dm(i['date'])}{mov}. " + (f"Alerta: {m2(i['alert'])}. Evacuación: {m2(i['evac'])}." if i.get('alert') and i.get('evac') else 'Sin niveles oficiales en esta escala.')
        fc = i.get('forecast') or []
        if fc:
            top = max(fc, key=lambda x: x['central'])
            hoy += f" El INA pronostica {m2(top['central'])} para el {dm(top['date'])}."
    else:
        hoy = 'DOTS no tiene una altura medida acá. Usar la del organismo local.'
    hacer = {'Evacuación': 'Completar la evacuación de la zona baja, según la orden de Defensa Civil.', 'Alerta': 'Abrir los centros de evacuados y sacar primero a quienes necesitan ayuda.',
             'Atención': 'Reunir al comité de emergencia y mirar la altura todos los días.', 'Normal': 'Revisar defensas, bombas y el listado de familias en zona baja.'}.get(lvl, 'Prepararse como en atención hasta confirmar la altura.')
    out.append({'id': 'rio', 'titulo': 'Cómo está el río', 'hoy': hoy, 'hacer': hacer, 'tono': {'Evacuación': 'risk', 'Alerta': 'alert', 'Atención': 'warn', 'Normal': 'ok'}.get(lvl, 'idle')})

    # 2 · la demora
    times = cc.travel_now(cc.load_normals().get('travel_times'), st.values())
    rs = [(u, t) for u in DESDE.get(s['river'], []) if u != sid and (times.get(f'{u}>{sid}') or f'{u}>parana-corrientes' in times)
          and (t := cc.travel_range(u, sid, times))]
    if rs:
        lo = min(t['lo'] for _, t in rs)
        names = {x['id']: x['place'] for x in cc.STATIONS}
        hoy = ' '.join(f"Desde {names[u]}, {_days_txt(t)}." for u, t in rs)
        hacer = ('Hay poco margen: tener todo listo antes de que llegue el aviso.' if lo <= UMBRAL['poco_margen']
                 else f"Planificar con el plazo más corto, {num(lo)} días, y no con el promedio.")
        if any(t.get('estado') == 'alta' for _, t in rs):
            hoy += ' El río está sobre el alerta: se derrama en el valle y la crecida va más lento.'
            hacer = 'Ese plazo es para el punto más alto. El agua empieza a subir antes: no esperar esa fecha para actuar.'
        tono = 'alert' if lo <= UMBRAL['poco_margen'] else 'warn'
    else:
        hoy, hacer, tono = 'No hay crecidas medidas suficientes para dar un plazo confiable.', 'No esperar una fecha: seguir la altura de las ciudades de río arriba todos los días.', 'idle'
    out.append({'id': 'demora', 'titulo': 'Cuánto demora el agua', 'hoy': hoy, 'hacer': hacer, 'tono': tono})

    # 3 · lluvia en el norte: la zona más cargada de cada río que baja hasta acá
    edges, _t = _graph(); cfg = {b['id']: b for b in cc.BASINS}; por = {}
    for b in (d.get('headwaters') or {}).get('basins') or []:
        if b.get('status') == 'recibido' and b.get('median_mm') is not None and sid in downstream_days(cfg[b['id']]['outlet'], edges, {}):
            g = cfg[b['id']]['group']
            if g not in por or b['median_mm'] > por[g]['median_mm']:
                por[g] = b
    if por:
        xs = sorted(por.items(), key=lambda kv: -kv[1]['median_mm'])
        hoy = 'Próximos 15 días, en la zona más cargada de cada río. ' + '. '.join(
            f"{GRUPO[g][0].upper() + GRUPO[g][1:]}: {num(b['median_mm'])} mm en {b['name']}" + (f" ({num(b['ratio'], 1)} veces lo normal)" if b.get('ratio') is not None else '') for g, b in xs) + '.'
        mucho = any((b.get('ratio') or 0) >= UMBRAL['norte_ratio'] or (b.get('p_ge100') or 0) >= 60 for b in por.values())
        hacer = ('Puede venir otra onda: no cerrar los centros de evacuados aunque el río baje unos días.' if mucho else 'No se ve lluvia fuera de lo común: volver a mirar cada tres días.')
        tono = 'alert' if mucho else 'ok'
    else:
        hoy, hacer, tono = 'El pronóstico no respondió en este momento.', 'Mirar el pronóstico oficial antes de decidir.', 'idle'
    out.append({'id': 'norte', 'titulo': 'Lluvia en el norte', 'hoy': hoy, 'hacer': hacer, 'tono': tono})

    # 4 · lluvia en la zona
    ll = (((d.get('weather') or {}).get('stations') or {}).get(sid) or {}).get('lluvia')
    if ll:
        hoy = f"{num(ll['mm'])} mm en los próximos {ll['dias']} días." + (f" El día más fuerte, {dm(ll['max_dia'])}: {num(ll['max_mm'])} mm." if ll['max_mm'] >= 5 else '')
        fuerte = ll['mm'] >= UMBRAL['zona_5d'] or ll['max_mm'] >= UMBRAL['zona_dia']
        hacer = (('Con el río alto los desagües no descargan: cerrar compuertas, poner bombas y avisar a los barrios bajos.' if alto else 'Limpiar desagües y tener bombas listas.') if fuerte
                 else 'Aprovechar los días secos para reforzar defensas y mover lo que falte.' if alto else 'Sin lluvia fuerte a la vista.')
        tono = ('risk' if alto else 'warn') if fuerte else 'ok'
    else:
        hoy, hacer, tono = 'El pronóstico no respondió en este momento.', 'Mirar el pronóstico y los alertas del servicio meteorológico.', 'idle'
    out.append({'id': 'zona', 'titulo': 'Lluvia en la zona', 'hoy': hoy, 'hacer': hacer, 'tono': tono})

    # 5 · El Niño
    n = d.get('nino') or {}; ph = n.get('phase') or ''
    n34 = next((r.get('anom') for r in n.get('regions') or [] if r['id'] == 'nino34'), None)
    if ph and n34 is not None:
        hoy = f"{ph}. El Pacífico está {num(abs(n34), 1)} °C {'más caliente' if n34 >= 0 else 'más frío'} que lo normal (semana del {dm(n.get('week'))})."
        if 'niño' in ph.lower():
            hoy += ' Suele traer más lluvia al sur de Brasil, el Litoral y el nordeste.'
            hacer, tono = 'Planificar para meses y no para días: lugares, presupuesto, agua, vacunas y remedios.', 'alert'
        else:
            hacer, tono = 'No hay una señal que empuje más lluvia: planificar con lo habitual de la época.', 'ok'
    else:
        hoy, hacer, tono = 'La NOAA no respondió en este momento.', 'Consultar el último informe de la NOAA o del SMN.', 'idle'
    out.append({'id': 'nino', 'titulo': 'Cómo viene El Niño', 'hoy': hoy, 'hacer': hacer, 'tono': tono})
    return out


def agregar(d):
    """Suma a cada localidad sus cinco variables y a cada cabecera su punto en el mapa."""
    pts = {b['id']: b['points'] for b in cc.BASINS}
    for b in (d.get('headwaters') or {}).get('basins') or []:
        p = pts.get(b['id'])
        if p:
            b['lat'], b['lon'] = round(sum(x[0] for x in p) / len(p), 2), round(sum(x[1] for x in p) / len(p), 2)
    d['cinco'] = {s['id']: cinco(d, s['id']) for s in (d.get('rivers') or {}).get('stations') or []}
