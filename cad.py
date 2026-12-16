"""Преобразование DWG и чтение семантических слоёв DXF."""
import os
import shutil
import subprocess
from pathlib import Path
import ezdxf
from ezdxf.lldxf.encoding import decode_dxf_unicode
import numpy as np
from .geometry import area, contains

MAX_BYTES = 20 * 1024 * 1024
MAX_ENTITIES = 100_000
UNIT_SCALE = {1:.0254, 2:.3048, 4:.001, 5:.01, 6:1., 7:1000., 10:.9144}
ALIASES = {'wall': {'WALL','WALLS','СТЕНЫ','СТЕНА','A-WALL'}, 'room':{'ROOM','ROOMS','КОМНАТЫ','ПОМЕЩЕНИЯ','A-ROOM'}, 'door':{'DOOR','DOORS','ДВЕРИ','ДВЕРЬ','A-DOOR'},'entry':{'ENTRY','ВХОД','A-ENTRY'},'label':{'ROOM_LABEL','ROOM_LABELS','НАЗВАНИЯ','A-ROOM-TEXT'}}

class PlanError(Exception):
    pass


def convert_dwg(source, target):
    executable = os.environ.get('DWG2DXF_PATH') or shutil.which('dwg2dxf')
    if not executable:
        raise PlanError('Для DWG установите LibreDWG и укажите DWG2DXF_PATH. DXF можно загрузить без конвертера.')
    try:
        result = subprocess.run([executable,'-o',str(target),str(source)],cwd=source.parent,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30,check=False)
    except subprocess.TimeoutExpired as e:
        raise PlanError('Конвертация DWG превысила 30 секунд.') from e
    except OSError as e:
        raise PlanError('Не удалось запустить dwg2dxf. Проверьте путь к программе.') from e
    if result.returncode or not target.is_file() or not target.stat().st_size:
        raise PlanError('LibreDWG не смог конвертировать этот DWG. Попробуйте сохранить его в DXF в CAD-программе.')
    if target.stat().st_size > 100*1024*1024:
        raise PlanError('Полученный DXF слишком большой.')
    return target


def entities(layout, inherited='0', depth=0):
    for e in layout:
        layer=e.dxf.get('layer','0'); layer=inherited if layer=='0' else layer
        if e.dxftype()=='INSERT' and depth<8:
            name=e.dxf.name.upper()
            if layer=='0':
                if name.startswith(('DOOR','ДВЕРЬ','ДВЕРИ','A-DOOR')): layer='DOOR'
                elif name.startswith(('ENTRY','ВХОД','A-ENTRY')): layer='ENTRY'
            yield from entities(e.virtual_entities(),layer,depth+1)
        else:
            yield e,layer.upper()


def read_plan(path, unit='auto'):
    try:
        doc=ezdxf.readfile(path)
    except (OSError,ValueError,ezdxf.DXFError) as e:
        raise PlanError('Файл не является читаемым DXF-чертежом.') from e
    warnings=[]
    if unit=='auto':
        scale=UNIT_SCALE.get(doc.units)
        if scale is None:
            raise PlanError('В чертеже не указаны поддерживаемые единицы. Выберите мм, см или м вручную.')
    else:
        scale={'mm':.001,'cm':.01,'m':1.}.get(unit)
        if scale is None: raise PlanError('Неизвестная единица измерения.')
    rooms=[]; walls=[]; doors=[]; labels=[]; unsupported=0; ignored=0; invalid=0
    def xy(p):
        return [float(p[0])*scale,float(p[1])*scale]
    def xyz(p):
        return [float(p[0])*scale,float(p[1])*scale,float(p[2])*scale]
    def poly(e):
        if e.dxftype()=='LWPOLYLINE':
            if e.has_arc: return None,False
            return np.array([xy(v) for v in e.vertices_in_wcs()]),e.closed
        if e.dxftype()=='POLYLINE' and e.is_2d_polyline:
            if any(v.dxf.get('bulge',0) for v in e.vertices): return None,False
            return np.array([xy(v) for v in e.points_in_wcs()]),e.is_closed
        return None,False
    for n,(e,layer) in enumerate(entities(doc.modelspace())):
        if n>=MAX_ENTITIES: raise PlanError('Превышен лимит 100 000 объектов.')
        kind=next((key for key, names in ALIASES.items() if layer in names),None)
        typ=e.dxftype()
        if kind in ('label','room') and typ in ('TEXT','MTEXT'):
            name=e.plain_text() if typ=='MTEXT' else e.dxf.text
            labels.append((xy(e.dxf.insert),decode_dxf_unicode(name).strip()[:100])); continue
        if kind is None:
            ignored+=1; continue
        if typ=='LINE' and kind in ('wall','door','entry'):
            pts=np.array([xy(e.dxf.start),xy(e.dxf.end)]); closed=False
        elif typ in ('LWPOLYLINE','POLYLINE'):
            pts,closed=poly(e)
        else:
            unsupported+=1; continue
        if pts is None or len(pts)<2 or not np.isfinite(pts).all() or np.max(np.abs(pts))>1e8:
            invalid+=1; continue
        if kind=='room':
            if closed and len(pts)>=3 and area(pts)>1e-8:
                vertices=list(e.vertices_in_wcs()) if typ=='LWPOLYLINE' else list(e.points_in_wcs())
                xyz_points=np.array([xyz(v) for v in vertices])
                if not np.isfinite(xyz_points).all(): invalid+=1; continue
                rooms.append({'id':len(rooms)+1,'name':'','points':pts.tolist(),'vertices':xyz_points.tolist()})
            else: invalid+=1
        elif kind=='wall':
            end=np.roll(pts,-1,axis=0) if closed else pts[1:]
            start=pts if closed else pts[:-1]
            valid=np.linalg.norm(end-start,axis=1)>1e-8
            invalid+=int(np.sum(~valid))
            walls.extend(np.stack([start[valid],end[valid]],axis=1).tolist())
        elif kind in ('door','entry'):
            if len(pts)==2 and np.linalg.norm(pts[1]-pts[0])>1e-8:
                doors.append({'id':len(doors)+1,'segment':pts.tolist(),'entry':kind=='entry'})
            else: invalid+=1
        if len(walls)>MAX_ENTITIES or len(rooms)>2000 or len(doors)>5000:
            raise PlanError('Слишком много объектов для учебной версии.')
    for r in rooms:
        r['name']=next((name for p,name in labels if name and contains(r['points'],p)),f"Помещение {r['id']}")
    if not rooms: warnings.append('Не найдены замкнутые контуры на слое ROOM. Габариты и связность не проверены.')
    if not walls: warnings.append('Не найдены отрезки на слое WALL. Углы и дубликаты не проверены.')
    if unsupported or invalid: warnings.append(f'Пропущено объектов на рабочих слоях: {unsupported+invalid} (неподдерживаемая или некорректная геометрия).')
    if ignored: warnings.append(f'Объектов на других слоях не учитывалось: {ignored}.')
    if not rooms and not walls: raise PlanError('Нет распознанных комнат или стен. Проверьте названия слоёв в инструкции.')
    return rooms,np.asarray(walls,dtype=float).reshape(-1,2,2),doors,warnings
