"""Полная обработка DXF: чтение, геометрия, формирование данных отчёта."""
import sys
from pathlib import Path
from statistics import median
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.checker.service import analyze
results=[analyze(ROOT/'examples/stress_12000.dxf') for _ in range(5)]
assert all(r['point_count']>=10000 and not r['issues'] for r in results)
for key in ('analysis','total'):
    times=[r['timing'][key] for r in results]
    print(f'{key}: median={median(times):.4f} s, min={min(times):.4f} s, max={max(times):.4f} s')
print('Points:',results[0]['point_count'])
print('Criterion for this DXF (all five runs < 1s):',all(r['timing']['total']<1 for r in results))
