import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import ezdxf
from backend.checker.geometry import area, dimensions, duplicate_segments, wall_angles, connectivity, overlapping_segments, metrics
from backend.checker.service import analyze
from backend.checker.cad import PlanError, convert_dwg
ROOT=Path(__file__).resolve().parents[1]

class GeometryTests(unittest.TestCase):
    def test_area_and_rotated_dimensions(self):
        p=np.array([[0,0],[4,0],[4,2],[0,2]])
        theta=.43; rot=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
        self.assertAlmostEqual(area(p@rot),8)
        np.testing.assert_allclose(dimensions(p@rot),[2,4])
    def test_duplicate_reversed(self):
        w=np.array([[[0,0],[2,0]],[[2,0],[0,0]],[[0,1],[2,1]]],float)
        self.assertEqual(duplicate_segments(w)[0],[[0,1]])
    def test_angle_87(self):
        t=np.deg2rad(87); w=np.array([[[0,0],[1,0]],[[0,0],[np.cos(t),np.sin(t)]]])
        errors,_=wall_angles(w,np.arange(2)); self.assertEqual(errors[0]['angle'],87)
    def test_non_touching_walls(self):
        w=np.array([[[0,0],[1,0]],[[2,0],[3,1]]],float)
        self.assertEqual(wall_angles(w,np.arange(2))[0],[])
    def test_no_entry_is_partial(self):
        rooms=[{'id':1,'points':[[0,0],[1,0],[1,1],[0,1]]}]
        g=connectivity(rooms,[]); self.assertFalse(g['verified']); self.assertEqual(g['no_door'],[1])
    def test_demo(self):
        r=analyze(ROOT/'examples/demo.dxf'); self.assertEqual(r['counts'],{'size':1,'angle':3,'connection':1,'duplicate':1})
        self.assertEqual([x['name'] for x in r['rooms'] if x['isolated']],['Кладовая'])
        self.assertTrue(r['graph']['verified']); self.assertEqual(len(r['rooms']),5)
    def test_clean(self):
        r=analyze(ROOT/'examples/clean.dxf'); self.assertEqual(sum(r['counts'].values()),0); self.assertTrue(r['graph']['verified'])
    def test_threshold(self):
        r=analyze(ROOT/'examples/demo.dxf',min_width=.75); self.assertEqual(r['counts']['size'],0)
    def test_unit_override(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'units.dxf'; doc=ezdxf.new(); doc.units=0; doc.layers.new('ROOM'); doc.modelspace().add_lwpolyline([(0,0),(2000,0),(2000,3000),(0,3000)],close=True,dxfattribs={'layer':'ROOM'}); doc.saveas(p)
            with self.assertRaises(PlanError): analyze(p)
            self.assertEqual(analyze(p,'mm')['rooms'][0]['area'],6)
    def test_insert_and_complex(self):
        path=ROOT/'examples/complex_errors.dxf'
        self.assertGreater(len(ezdxf.readfile(path).modelspace().query('INSERT')),0)
        r=analyze(path)
        self.assertEqual(r['counts'],{'size':0,'angle':0,'connection':1,'duplicate':1})
        self.assertTrue(r['graph']['verified']); self.assertEqual(len(r['graph']['adjacency']),6)
        self.assertEqual(sum(analyze(ROOT/'examples/complex_clean.dxf')['counts'].values()),0)
    def test_partial_overlap(self):
        w=np.array([[[0,0],[4,0]],[[1,0],[3,0]],[[4,0],[5,0]],[[1,.2],[3,.2]]],float)
        self.assertEqual(overlapping_segments(w,np.arange(len(w))),[[0,1]])
    def test_metrics_nx3(self):
        p=np.array([[0,0,0],[4,0,0],[4,2,0],[0,2,0]])
        a,c,b=metrics(p); self.assertEqual(a,8); self.assertEqual(c,[2,1]); self.assertEqual(b,[[0,0,0],[4,2,0]])
    def test_stress(self):
        r=analyze(ROOT/'examples/stress_12000.dxf'); self.assertGreaterEqual(r['point_count'],10000); self.assertFalse(r['issues'])
    def test_bad_file(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'bad.dxf'; p.write_text('broken');
            with self.assertRaises(PlanError): analyze(p)
    def test_missing_converter(self):
        with patch.dict('os.environ',{'DWG2DXF_PATH':''}),patch('shutil.which',return_value=None):
            with self.assertRaises(PlanError): convert_dwg(Path('a.dwg'),Path('a.dxf'))
    def test_converter_command_contract(self):
        # Проверяем передачу аргументов, но это не тест настоящего LibreDWG.
        with TemporaryDirectory() as d:
            p=Path(d)/'input.dwg'; target=p.with_suffix('.dxf'); target.write_text('test')
            with patch.dict('os.environ',{'DWG2DXF_PATH':'dwg2dxf'}),patch('subprocess.run') as run:
                run.return_value.returncode=0; self.assertEqual(convert_dwg(p,target),target)
                self.assertEqual(run.call_args.args[0],['dwg2dxf','-o',str(target),str(p)])

if __name__=='__main__': unittest.main()
