from django.http import JsonResponse

class UploadLimitMiddleware:
    """Reject oversized multipart requests before parsing them."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == 'POST' and request.path == '/api/check/':
            try:
                size = int(request.META.get('CONTENT_LENGTH') or 0)
            except ValueError:
                return JsonResponse({'error': 'Некорректный размер запроса.'}, status=400)
            if size > 21 * 1024 * 1024:
                return JsonResponse({'error': 'Файл превышает лимит 20 МБ.'}, status=413)
        return self.get_response(request)
