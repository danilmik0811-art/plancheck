"""Restore the original Django source tree from a folder-free upload."""
from pathlib import Path
import shutil
import sys

SOURCE = Path(__file__).resolve().parent
FILES = {'GITHUB.md': 'docs/GITHUB.md', 'HOSTING.md': 'docs/HOSTING.md', 'PROJECT_README.md': 'README.md', 'QA.md': 'docs/QA.md', 'TEAM.md': 'docs/TEAM.md', 'TEST_RESULTS.md': 'docs/TEST_RESULTS.md', 'app.js': 'frontend/static/app.js', 'benchmark.py': 'scripts/benchmark.py', 'cad.py': 'backend/checker/cad.py', 'clean.dxf': 'examples/clean.dxf', 'complex_clean.dxf': 'examples/complex_clean.dxf', 'complex_errors.dxf': 'examples/complex_errors.dxf', 'criteria.json': 'backend/checker/criteria.json', 'demo.dxf': 'examples/demo.dxf', 'dockerignore.txt': '.dockerignore', 'generate_demo.py': 'scripts/generate_demo.py', 'geometry.py': 'backend/checker/geometry.py', 'github_tests.yml': '.github/workflows/tests.yml', 'gitignore.txt': '.gitignore', 'host_examples.py': 'scripts/host_examples.py', 'index.html': 'frontend/templates/index.html', 'manage.py': 'manage.py', 'middleware.py': 'backend/checker/middleware.py', 'render.yaml': 'render.yaml', 'requirements.txt': 'requirements.txt', 'service.py': 'backend/checker/service.py', 'settings.py': 'backend/config/settings.py', 'stress_12000.dxf': 'examples/stress_12000.dxf', 'style.css': 'frontend/static/style.css', 'test_geometry.py': 'tests/test_geometry.py', 'test_web.py': 'tests/test_web.py', 'urls.py': 'backend/config/urls.py', 'views.py': 'backend/checker/views.py', 'wsgi.py': 'backend/config/wsgi.py', '╨ù╨É╨ƒ╨ú╨í╨Ü.txt': '╨ù╨É╨ƒ╨ú╨í╨Ü.txt'}
EMPTY_FILES = ['backend/__init__.py', 'backend/checker/__init__.py', 'backend/config/__init__.py', 'tests/__init__.py']

def restore(target):
    target = Path(target).resolve()
    if target == SOURCE:
        raise SystemExit("Choose a separate output directory")
    missing = [name for name in FILES if not (SOURCE / name).is_file()]
    if missing:
        raise SystemExit("Missing upload files: " + ", ".join(missing))
    for name, relative in FILES.items():
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE / name, dest)
    for relative in EMPTY_FILES:
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.touch(exist_ok=True)
    print("Restored Django project:", target)

if __name__ == "__main__":
    restore(sys.argv[1] if len(sys.argv) > 1 else SOURCE / "PlanCheck")
