"""Carta de recomendaciones por localidad: qué hacer según el río, el lugar y el nivel de hoy, y dónde ver cada dato en DOTS.

Reglas fijas, escritas a mano y a la vista: no usa inteligencia artificial. Acompaña a los organismos oficiales, no los reemplaza.
Base de los consejos: SINAGIR (Argentina), Ministerio de Salud de la Nación, Ministerio de Salud de Entre Ríos y MSPBS (Paraguay).
"""
import cuenca as cc

# Qué hacer según el nivel de hoy, para quien gobierna y para quien vive en la zona
NIVELES = {
    'Normal': {
        'municipio': ['Tener al día el listado de familias en zona baja, con adultos mayores, personas con discapacidad, embarazadas y quienes dependen de un equipo eléctrico.',
                      'Revisar defensas, compuertas, bombas y desagües, y definir los centros de evacuados con agua, baños y acceso seco.',
                      'Acordar quién da la orden, quién avisa y por qué canal.'],
        'vecinos': ['Averiguar si la casa está en zona baja y cuál es el centro de evacuados más cercano.',
                    'Guardar documentos y remedios en una bolsa que no deje pasar el agua.']},
    'Atención': {
        'municipio': ['Mirar la altura y el pronóstico oficial todos los días y reunir al comité de emergencia.',
                      'Probar bombas y compuertas, limpiar desagües y revisar los puntos débiles de las defensas.',
                      'Confirmar lugares, camiones, lanchas y colchones, y avisar a las familias de la zona más baja.'],
        'vecinos': ['Subir a un lugar alto documentos, remedios y aparatos eléctricos.',
                    'Acordar con la familia adónde ir y quién ayuda a los mayores y a los chicos.']},
    'Alerta': {
        'municipio': ['Abrir los centros de evacuados y ofrecer ya el traslado a quienes necesitan ayuda para moverse.',
                      'Recorrer las defensas de día y de noche, y cortar los caminos que se estén cubriendo de agua.',
                      'Asegurar agua segura, baños químicos, vacunas y remedios, y dar un parte por día a la misma hora.'],
        'vecinos': ['Preparar la salida: documentos, remedios, agua, abrigo y cargador.',
                    'Si vive en zona baja o de islas, salir antes de que se corte el camino.',
                    'No cruzar calles ni caminos con agua, ni a pie ni en auto.']},
    'Evacuación': {
        'municipio': ['Completar la evacuación de la zona baja casa por casa, según la orden de Defensa Civil.',
                      'Llevar un registro único de personas evacuadas, autoevacuadas y aisladas, y publicarlo todos los días.',
                      'Pedir a la distribuidora el corte de luz en las manzanas con agua y sostener agua segura, atención médica y seguridad en los centros.'],
        'vecinos': ['Seguir la orden de Defensa Civil y no volver a la casa hasta que lo autorice.',
                    'Antes de salir, cortar la luz y el gas, si se puede hacer sin pisar agua.',
                    'No tocar el agua de la inundación con heridas ni dejar que jueguen los chicos.']},
}
AGUA = {
    'Argentina': 'Agua segura: hervirla 3 minutos, o ponerle 2 gotas de lavandina común (55 g de cloro por litro, sin perfume) por litro y esperar 30 minutos. Si el agua está turbia, filtrarla antes con una tela limpia.',
    'Paraguay': 'Agua segura: hervirla 3 minutos, o ponerle lavandina sin perfume y esperar 30 minutos: 4 gotas por litro si es al 2 o 2,5 %, 2 gotas por litro si es al 4 %. Mirar la concentración en el envase.',
}
AGUA['Uruguay'] = AGUA['Argentina']
SALUD = 'Fiebre, dolor muscular o diarrea en las semanas siguientes al contacto con el agua: consultar enseguida y contar que estuvo en la inundación. Puede ser leptospirosis.'

LUGAR = {
    'Iguazú': 'El Iguazú sube muy rápido: puede crecer varios metros en un día. Acá conviene actuar en Atención, sin esperar la Alerta, y mirar la altura más de una vez por día.',
    'Paraná': 'En este tramo el Paraná avisa: la crecida baja del norte y da días para prepararse. También baja despacio, así que los centros de evacuados tienen que estar pensados para semanas.',
    'Paraguay': 'El Paraguay crece de a poco y tarda mucho en bajar. Hay que preparar centros de evacuados para semanas o meses. Si el Paraná está alto, frena al Paraguay y el agua tarda más en irse.',
    'Bermejo': 'El Bermejo depende de la lluvia en Bolivia, Salta y Jujuy, y cambia de cauce. DOTS no tiene acá una altura medida: hay que guiarse por el organismo de agua de la provincia.',
    'Uruguay': 'El Uruguay sube rápido después de lluvias fuertes en el sur de Brasil: hay pocos días de aviso. Conviene actuar en Atención.',
}
APARTE = {
    'parana-posadas': 'La altura depende de la represa Yacyretá: además de esta carta, seguir los avisos de la Entidad Binacional Yacyretá.',
    'parana-ituzaingo': 'La altura depende de lo que suelta la represa Yacyretá: puede cambiar de un día para otro. Seguir los avisos de la Entidad Binacional Yacyretá.',
    'parana-corrientes': 'Acá se juntan el Paraná y el Paraguay: hay que mirar los dos ríos. Barranqueras y Resistencia, en Chaco, están enfrente, pero tienen su propia escala y sus propios niveles oficiales.',
    'parana-santafe': 'La altura es la del puerto de Paraná. La ciudad de Santa Fe tiene su propia escala, con otros niveles oficiales, y recibe además el agua del río Salado.',
    'parana-sanpedro': 'Con viento fuerte del sudeste (sudestada) el Río de la Plata frena al Paraná y el agua sube aunque no llegue crecida.',
    'parana-zarate': 'Con viento fuerte del sudeste (sudestada) el Río de la Plata frena al Paraná y el agua sube aunque no llegue crecida. La marea también mueve la altura durante el día.',
    'paraguay-asuncion': 'DOTS usa la escala argentina de Puerto Pilcomayo, frente a la ciudad: el número no es igual al del puerto de Asunción. Para decidir vale la altura oficial de la Dirección de Meteorología e Hidrología.',
    'paraguay-pilar': 'DOTS no tiene acá una altura medida: calcula el caudal con un modelo. Para decidir vale la altura oficial de la Dirección de Meteorología e Hidrología.',
    'paraguay-concepcion': 'DOTS no tiene acá una altura medida: calcula el caudal con un modelo. Para decidir vale la altura oficial de la Dirección de Meteorología e Hidrología.',
    'paraguay-bahianegra': 'DOTS no tiene acá una altura medida: calcula el caudal con un modelo. Para decidir vale la altura oficial de la Dirección de Meteorología e Hidrología.',
    'paraguay-humaita': 'DOTS usa la escala argentina de Puerto Bermejo, río arriba. Para decidir vale la altura oficial local.',
    'uruguay-concordia': 'La altura depende de la represa Salto Grande: seguir los avisos de la Comisión Técnica Mixta, que anuncia lo que va a soltar.',
    'uruguay-colon': 'La altura depende en parte de la represa Salto Grande: seguir los avisos de la Comisión Técnica Mixta.',
    'uruguay-cdeluruguay': 'La altura depende en parte de la represa Salto Grande y del viento en el Río de la Plata.',
}

# Dónde se mira cada variable (misma lista que src/site/GuiaVariables.tsx)
GUIA = [
    ('La altura del río en mi ciudad, si sube o baja y cuánto falta para la alerta', '/alertas#mi-ciudad'),
    ('Si viene agua del norte y en qué fechas llegaría', '/alertas#viene-agua'),
    ('El mapa de la crecida: río, demora, lluvia en el norte y en la zona', '/alertas#mapa'),
    ('Cuántos días tarda la crecida de una ciudad a otra', '/alertas#cuanto-tarda'),
    ('Cuánto va a llover río arriba y cuánta agua sueltan las represas', '/alertas#lluvia-arriba'),
    ('Tormentas, viento, sudestada y calor de los próximos días', '/alertas#tormentas'),
    ('Dónde hay agua que normalmente no está, vista por radar (Corrientes)', '/anegamientos'),
    ('El mapa de la zona baja de cada ciudad, sin contar las defensas', '/poblacion#crecidas'),
    ('Cómo viene El Niño y qué lluvia suele traer', '/el-nino'),
    ('Incendios, rayos y heladas', '/focos'),
    ('Barrios populares, dengue y olas de calor', '/poblacion#salud'),
]

FUENTES = [
    ('Ríos', 'Alturas medidas en las escalas de la Prefectura Naval y pronóstico oficial del Instituto Nacional del Agua (INA). Represas: operador eléctrico de Brasil (ONS).'),
    ('Satélites europeos', 'Sentinel-1 (radar: ve el agua de noche y a través de las nubes) y Sentinel-2 (fotos del terreno), del programa Copernicus.'),
    ('Satélites de la NASA y la NOAA', 'MODIS y VIIRS (agua, incendios), GPM (lluvia), SMAP (humedad del suelo), Landsat (con el USGS) y GOES-19 (rayos y heladas).'),
    ('El Niño', 'Temperatura del mar, boyas del Pacífico y pronósticos de la NOAA (Estados Unidos), y pronóstico de la Universidad de Columbia.'),
    ('Lluvia y tiempo', 'Modelos del centro europeo ECMWF y del estadounidense GFS. Caudales: modelo europeo GloFAS.'),
    ('Población', 'WorldPop y Registro Nacional de Barrios Populares (RENABAP).'),
]


def nivel_carta(lvl):
    return {'Peligro': 'Evacuación'}.get(lvl, lvl) if {'Peligro': 'Evacuación'}.get(lvl, lvl) in NIVELES else 'Normal'


def recomendaciones(sid, lvl, pais='Argentina'):
    """{'municipio', 'vecinos', 'lugar': [...], 'agua', 'salud'} para una localidad y su nivel de hoy."""
    st = next(x for x in cc.STATIONS if x['id'] == sid)
    n = NIVELES[nivel_carta(lvl)]
    lugar = [t for t in ([] if sid in ('parana-posadas', 'parana-ituzaingo', 'parana-zarate') else [LUGAR[st['river']]]) + [APARTE.get(sid)] if t]
    return {**n, 'lugar': lugar, 'agua': AGUA[pais], 'salud': SALUD}
