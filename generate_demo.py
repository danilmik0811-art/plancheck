"""Создаёт воспроизводимый план квартиры с четырьмя видами дефектов."""
import argparse, os, shutil, subprocess
from pathlib import Path
import ezdxf
from ezdxf import units

ROOT=Path(__file__).resolve().parents[1]

def generate(path, clean=False):
    doc=ezdxf.new('R2000'); doc.units=units.MM
    for name,color in [('ROOM',4),('WALL',7),('DOOR',3),('ENTRY',3),('ROOM_LABEL',7)]:
        doc.layers.new(name,dxfattribs={'color':color})
    m=doc.modelspace()
    for block_name in ('DOOR_MARKER','ENTRY_MARKER'):
        doc.blocks.new(block_name).add_line((0,0),(1,0))
    # Две верхние комнаты, коридор между ними и нижними помещениями.
    corridor_top=3200 if not clean else 3500
    right_top=7843 if not clean else 8000
    rooms=[('Кухня',[(0,0),(3600,0),(3600,2400),(0,2400)]),('Гостиная',[(3600,0),(8000,0),(8000,2400),(3600,2400)]),('Коридор',[(0,2400),(8000,2400),(8000,corridor_top),(0,corridor_top)]),('Спальня',[(0,corridor_top),(4600,corridor_top),(4600,6200),(0,6200)]),('Кладовая',[(4600,corridor_top),(8000,corridor_top),(right_top,6200),(4600,6200)])]
    for name,points in rooms:
        m.add_lwpolyline(points,close=True,dxfattribs={'layer':'ROOM'})
        center=(sum(x for x,y in points)/4,sum(y for x,y in points)/4)
        m.add_text(name,dxfattribs={'layer':'ROOM_LABEL','insert':center,'height':170})
    # Стены с реальными разрывами в местах дверей, без наложения соседних контуров.
    def line(a,b,layer='WALL'):
        if layer in ('DOOR','ENTRY'):
            import math
            dx,dy=b[0]-a[0],b[1]-a[1]
            m.add_blockref(layer+'_MARKER',a,dxfattribs={'layer':layer,'xscale':math.hypot(dx,dy),'yscale':1,'rotation':math.degrees(math.atan2(dy,dx))})
        else: m.add_line(a,b,dxfattribs={'layer':layer})
    def split(y, gaps):
        end=0
        for a,b in gaps:
            line((end,y),(a,y)); line((a,y),(b,y),'DOOR'); end=b
        line((end,y),(8000,y))
    line((0,0),(3600,0)); line((3600,0),(8000,0)); line((8000,0),(8000,2400)); line((8000,2400),(8000,corridor_top)); line((8000,corridor_top),(right_top,6200)); line((right_top,6200),(4600,6200)); line((4600,6200),(0,6200)); line((0,6200),(0,corridor_top)); line((0,2400),(0,0)); line((0,2400),(0,corridor_top),'ENTRY')
    line((3600,0),(3600,2400)); line((4600,corridor_top),(4600,6200))
    split(2400,[(1400,2200),(5300,6100)])
    split(corridor_top,[(1800,2600)]+([(6100,6900)] if clean else []))
    if not clean:
        line((3600,0),(0,0))  # дубликат, обратное направление
    doc.saveas(path)

def complex_plan(path, defective=False):
    """Ступенчатый обмерный план, самостоятельный пример по мотивам референса."""
    import math
    doc=ezdxf.new('R2000'); doc.units=units.MM
    for name,color in [('ROOM',4),('WALL',7),('DOOR',3),('ENTRY',3),('ROOM_LABEL',7),('DIMENSIONS',8)]:
        doc.layers.new(name,dxfattribs={'color':color})
    for name in ('DOOR_MARKER','ENTRY_MARKER'):
        doc.blocks.new(name).add_line((0,0),(1,0))
    m=doc.modelspace()
    rooms=[('Гостиная',[(0,2800),(4200,2800),(4200,7000),(0,7000)]),
           ('Кухня',[(0,0),(4200,0),(4200,2800),(0,2800)]),
           ('Прихожая',[(4200,0),(5700,0),(5700,5100),(4200,5100)]),
           ('Спальня',[(4200,5100),(9000,5100),(9000,8500),(5700,8500),(5700,7000),(4200,7000)]),
           ('Ванная',[(5700,3200),(9000,3200),(9000,5100),(5700,5100)]),
           ('Кладовая',[(5700,1800),(7900,1800),(7900,3200),(5700,3200)])]
    for name,pts in rooms:
        m.add_lwpolyline(pts,close=True,dxfattribs={'layer':'ROOM'})
        label={'Спальня':(7300,6600)}.get(name,(sum(x for x,y in pts)/len(pts),sum(y for x,y in pts)/len(pts)))
        m.add_text(name,dxfattribs={'layer':'ROOM_LABEL','insert':label,'height':170})
    # Единая сеть стен; соседние помещения не удваивают общую стену.
    def wall(a,b):
        if a!=b: m.add_line(a,b,dxfattribs={'layer':'WALL'})
    def opening(a,b,entry=False):
        dx,dy=b[0]-a[0],b[1]-a[1]; layer='ENTRY' if entry else 'DOOR'
        m.add_blockref(layer+'_MARKER',a,dxfattribs={'layer':layer,'xscale':math.hypot(dx,dy),'yscale':1,'rotation':math.degrees(math.atan2(dy,dx))})
    def vertical(x,lo,hi,gaps=()):
        for a,b in gaps:
            wall((x,lo),(x,a)); opening((x,a),(x,b)); lo=b
        wall((x,lo),(x,hi))
    for a,b in [((0,0),(4200,0)),((0,0),(0,2800)),((0,2800),(0,7000)),((0,7000),(4200,7000)),((0,2800),(4200,2800)),((4200,7000),(5700,7000)),((5700,7000),(5700,8500)),((5700,8500),(9000,8500)),((9000,8500),(9000,5100)),((9000,5100),(9000,3200)),((9000,3200),(7900,3200)),((7900,3200),(7900,1800)),((7900,1800),(5700,1800)),((5700,3200),(7900,3200)),((5700,5100),(9000,5100)),((5700,0),(5700,1800)),((4200,0),(4500,0)),((5400,0),(5700,0))]: wall(a,b)
    vertical(4200,0,2800,[(1000,1900)]); vertical(4200,2800,5100,[(3600,4500)]); vertical(4200,5100,7000)
    vertical(5700,1800,3200,[] if defective else [(2100,2900)]); vertical(5700,3200,5100,[(3800,4600)])
    wall((4200,5100),(4500,5100)); opening((4500,5100),(5400,5100)); wall((5400,5100),(5700,5100)); opening((4500,0),(5400,0),True)
    if defective: wall((300,0),(1800,0)) # частичное наложение
    doc.saveas(path)


def load_plan(path):
    """Нагрузочный DXF: 6000 независимых отрезков + контуры и блок входа."""
    doc=ezdxf.new('R2000'); doc.units=units.MM
    for name in ('ROOM','WALL','ENTRY','ROOM_LABEL'): doc.layers.new(name)
    m=doc.modelspace(); m.add_lwpolyline([(0,0),(4000,0),(4000,3000),(0,3000)],close=True,dxfattribs={'layer':'ROOM'})
    m.add_line((0,1000),(0,2000),dxfattribs={'layer':'ENTRY'})
    for i in range(6000):
        x=(i%100)*3000; y=(i//100)*3000
        m.add_line((x,y),(x+1000,y),dxfattribs={'layer':'WALL'})
    doc.saveas(path)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--dwg',action='store_true'); args=p.parse_args()
    folder=ROOT/'examples'; folder.mkdir(exist_ok=True)
    generate(folder/'demo.dxf'); generate(folder/'clean.dxf',True)
    complex_plan(folder/'complex_clean.dxf'); complex_plan(folder/'complex_errors.dxf',True)
    load_plan(folder/'stress_12000.dxf')
    if args.dwg:
        exe=os.environ.get('DXF2DWG_PATH') or shutil.which('dxf2dwg')
        if not exe: raise SystemExit('DXF созданы. Для DWG установите dxf2dwg или задайте DXF2DWG_PATH.')
        for src in sorted(folder.glob('*.dxf')):
            dst=src.with_suffix('.dwg')
            subprocess.run([exe,'-y','--as','r2000','-o',str(dst),str(src)],check=True,timeout=60)
            if not dst.is_file() or dst.read_bytes()[:4]!=b'AC10': raise SystemExit(f'Не получен настоящий DWG: {dst}')
            print('Создан:',dst)
    print('DXF примеры готовы.')
