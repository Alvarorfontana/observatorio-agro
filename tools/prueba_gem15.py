"""Prueba de GEM-15 en lotes de toda Sudamérica (corre en GitHub Actions con los secretos de Earth Engine)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import riesgo_hidrico as rh

def cuadro(lat, lon, d=0.006):
    return [[lat - d, lon - d], [lat - d, lon + d], [lat + d, lon + d], [lat + d, lon - d]]

LOTES = {
    'Corrientes (esteros, NEA)': (-28.10, -58.25),
    'Pampa húmeda (Pergamino)': (-33.90, -60.57),
    'Chaco salteño (monte)': (-24.50, -63.20),
    'Mato Grosso (Brasil)': (-13.00, -55.90),
    'Paraguay (Chaco)': (-22.30, -60.00),
    'Patagonia (Valle de Río Negro)': (-39.03, -67.60),
}
res = {}
for nombre, (la, lo) in LOTES.items():
    try:
        r = rh.analyze(cuadro(la, lo))
        d = r.get('data') if isinstance(r, dict) else None
        res[nombre] = {'error': json.dumps(r, ensure_ascii=False)[:600]} if not d else {
            'fuente': d['relieve_fuente'], 'desnivel_m': d['relief_m'], 'sobre_suelo_m': d['sobre_suelo_m'],
            'puntos': len(d['grid']['cells']), 'paso_m': d['grid']['step_m'], 'lectura': d['reading']}
    except Exception as e:
        res[nombre] = {'error': f'{type(e).__name__}: {e}'[:300]}
    print(nombre, json.dumps(res[nombre], ensure_ascii=False))
os.makedirs('data', exist_ok=True)
json.dump(res, open('data/prueba_gem15.json', 'w'), ensure_ascii=False, indent=1)
