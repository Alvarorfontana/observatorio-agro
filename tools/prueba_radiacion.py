import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import radiacion_goes as rg
for n, (la, lo) in {'Corrientes': (-27.47, -58.83), 'Pergamino': (-33.89, -60.57), 'Mato Grosso': (-13.0, -55.9)}.items():
    try:
        o = rg.consultar(la, lo)
        print('RAD', n, o['periodo'], 'prom', o['promedio_mj_m2'], 'nublados', o['dias_nublados'], json.dumps(o['dias'][-3:]))
    except Exception as e:
        print('RAD', n, 'ERROR', e)
