import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import vegetation as veg, research_connectors as c
from riesgo_hidrico import _f, _k, GEM15
proj, tok = veg.gee_token()
url = f'{veg.GEE}/projects/{proj}/value:compute'
pt = _f('GeometryConstructors.Point', coordinates=_k([-58.25, -28.10]))
def probar(nombre, img):
    ex = {'expression': {'result': 'o', 'values': {'o': _f('Image.reduceRegion', image=img, reducer=_f('Reducer.first'), geometry=pt, scale=_k(15))}}}
    r = c.SESSION.post(url, json=ex, headers={'Authorization': f'Bearer {tok}'}, timeout=55)
    print(nombre, r.status_code, r.text[:300].replace('\n', ' '))
col = _f('ImageCollection.load', id=_k(GEM15))
probar('A GEM15 mosaic', _f('ImageCollection.mosaic', collection=col))
probar('B GEM15 dtm', _f('Image.select', input=_f('ImageCollection.mosaic', collection=col), bandSelectors=_k(['dtm'])))
probar('C GEM15 first', _f('Collection.first', collection=_f('Collection.filter', collection=col, filter=_f('Filter.intersects', leftField=_k('.geo'), rightValue=pt))))
probar('D GLO30', _f('ImageCollection.mosaic', collection=_f('ImageCollection.load', id=_k('COPERNICUS/DEM/GLO30'))))
