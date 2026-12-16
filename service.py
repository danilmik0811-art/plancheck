from pathlib import Path
import json
from time import perf_counter
from .cad import read_plan, convert_dwg
from .geometry import metrics, dimensions, duplicate_segments, overlapping_segments, wall_angles, connectivity


def load_criteria():
    return json.loads(Path(__file__).with_name('criteria.json').read_text(encoding='utf-8'))

def analyze(path, unit='auto', min_width=None):
    criteria=load_criteria()
    if min_width is None: min_width=criteria['min_width_m']
    path=Path(path); start=perf_counter(); conversion=0.
    if path.suffix.lower()=='.dwg':
        target=path.with_suffix('.dxf'); convert_dwg(path,target); conversion=perf_counter()-start; path=target
    rooms,walls,doors,warnings=read_plan(path,unit)
    math_start=perf_counter()
    issues=[]
    for r in rooms:
        width,length=dimensions(r['points']); square,center,bbox=metrics(r.get('vertices',r['points']))
        threshold=criteria['room_min_width_m'].get(r['name'],min_width)
        elongated=length/max(width,1e-9)>criteria['max_aspect_ratio']
        r.update(centroid=center,bbox=bbox,width=round(width,3),length=round(length,3),area=round(square,3),narrow=width<threshold-1e-9,elongated=elongated)
        if r['narrow']:
            issues.append({'type':'size','title':'Узкое помещение','detail':f"{r['name']}: {width:.2f} м, минимум {threshold:.2f} м",'rooms':[r['id']]})
        if elongated and not r['narrow']:
            issues.append({'type':'size','title':'Вытянутое помещение','detail':f"{r['name']}: отношение сторон {length/width:.2f}, максимум {criteria['max_aspect_ratio']:.2f}",'rooms':[r['id']]})
    duplicates,unique=duplicate_segments(walls)
    for group in duplicates:
        issues.append({'type':'duplicate','title':'Дублирующиеся стены','detail':'Отрезки '+', '.join(str(i+1) for i in group),'walls':[i+1 for i in group]})
    overlaps=overlapping_segments(walls,unique)
    for a,b in overlaps:
        issues.append({'type':'duplicate','title':'Частичное наложение стен','detail':f"Отрезки {a+1} и {b+1} перекрываются",'walls':[a+1,b+1]})
    angles,truncated=wall_angles(walls,unique,criteria['angle_tolerance_deg'])
    for a in angles:
        issues.append({'type':'angle','title':'Непрямой стык','detail':f"Стены {a['walls'][0]} и {a['walls'][1]}: {a['angle']:.2f}°",'walls':a['walls'],'point':a['point']})
    if truncated: warnings.append('Узлы с более чем 64 отрезками пропущены при проверке углов.')
    graph=connectivity(rooms,doors)
    if rooms and not graph['verified']: warnings.append('Вход не определён однозначно: достижимость от входа не проверена. Проверяются только комнаты без проёмов.')
    if graph['unmatched_doors']: warnings.append('Не удалось сопоставить маркеры дверей: '+', '.join(map(str,graph['unmatched_doors'])))
    for r in rooms:
        if r['id'] in set(graph['isolated'])|set(graph['no_door']):
            r['isolated']=True
            issues.append({'type':'connection','title':'Изолированное помещение','detail':r['name']+(': нет распознанного проёма' if r['id'] in graph['no_door'] else ': нет пути от входа'),'rooms':[r['id']]})
        else: r['isolated']=False
    elapsed=perf_counter()-math_start
    return {'rooms':rooms,'walls':walls.tolist(),'doors':doors,'issues':issues,'warnings':warnings,'graph':graph,'angles':angles,'duplicates':[[i+1 for i in g] for g in duplicates], 'overlaps':[[i+1 for i in g] for g in overlaps], 'counts':{k:sum(i['type']==k for i in issues) for k in ('size','angle','connection','duplicate')},'available':{'size':bool(rooms),'angle':bool(len(walls)),'connection':bool(rooms),'duplicate':bool(len(walls))},'min_width':min_width,'wall_count':len(walls),'point_count':len(walls)*2+sum(len(r['points']) for r in rooms)+len(doors)*2,'timing':{'analysis':round(elapsed,6),'conversion':round(conversion,6),'total':round(perf_counter()-start,6)}}
