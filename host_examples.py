"""Generate downloadable real DWG samples on the server image.
A failed sample must not prevent DXF service deployment; report it explicitly.
"""
from pathlib import Path
import subprocess

folder = Path(__file__).resolve().parents[1] / 'examples'
for src in sorted(folder.glob('*.dxf')):
    dst = src.with_suffix('.dwg')
    try:
        subprocess.run(['dxf2dwg', '-y', '--as', 'r2000', '-o', str(dst), str(src)], check=True, timeout=90)
        with dst.open('rb') as f:
            if f.read(4) != b'AC10':
                raise ValueError('invalid DWG signature')
        print('DWG generated:', dst.name)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        dst.unlink(missing_ok=True)
        print('WARNING: sample DWG not generated:', src.name, str(e))
