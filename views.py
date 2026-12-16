import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from django.conf import settings
from django.http import JsonResponse, FileResponse, Http404
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST
from .cad import PlanError, MAX_BYTES
from .service import analyze, load_criteria

log = logging.getLogger(__name__)

@require_GET
def home(request):
    return render(request,'index.html', {'hosted': not settings.DEBUG})

@require_GET
def health(request):
    return JsonResponse({'status': 'ok'})

@require_POST
def check(request):
    upload=request.FILES.get('drawing')
    if not upload: return JsonResponse({'error':'Выберите файл чертежа.'},status=400)
    ext=Path(upload.name).suffix.lower()
    if ext not in ('.dwg','.dxf'): return JsonResponse({'error':'Поддерживаются только DWG и DXF.'},status=400)
    if not 0<upload.size<=MAX_BYTES: return JsonResponse({'error':'Размер файла должен быть от 1 байта до 20 МБ.'},status=400)
    unit=request.POST.get('unit','auto')
    try:
        width=float(request.POST.get('min_width',str(load_criteria()['min_width_m'])))
        if not .1<=width<=10: raise ValueError()
        if unit not in ('auto','mm','cm','m'): raise ValueError()
    except ValueError:
        return JsonResponse({'error':'Проверьте единицы и минимальную ширину (0,1–10 м).'},status=400)
    try:
        with TemporaryDirectory(prefix='plancheck_') as folder:
            path=Path(folder)/('drawing'+ext)
            with path.open('wb') as out:
                for chunk in upload.chunks(): out.write(chunk)
            result=analyze(path,unit,width)
        result['filename']=upload.name
        return JsonResponse(result,json_dumps_params={'ensure_ascii':False})
    except PlanError as exc:
        return JsonResponse({'error':str(exc)},status=422)
    except Exception:
        log.exception('Drawing processing failed')
        return JsonResponse({'error':'Не удалось обработать геометрию. Проверьте формат и структуру файла.'},status=422)

EXAMPLES = {'demo','clean','complex_clean','complex_errors','stress_12000'}

@require_GET
def demo(request):
    name=request.GET.get('name','demo')
    if name not in EXAMPLES: return JsonResponse({'error':'Неизвестный пример.'},status=404)
    result=analyze(settings.BASE_DIR/'examples'/f'{name}.dxf')
    result['filename']=f'{name}.dxf'; return JsonResponse(result,json_dumps_params={'ensure_ascii':False})

@require_GET
def example(request,kind):
    name=request.GET.get('name','demo')
    if kind not in ('dxf','dwg') or name not in EXAMPLES: raise Http404
    path=settings.BASE_DIR/'examples'/f'{name}.{kind}'
    if not path.is_file(): raise Http404('Сначала создайте DWG командой scripts/generate_demo.py --dwg')
    return FileResponse(path.open('rb'),as_attachment=True,filename=path.name)
