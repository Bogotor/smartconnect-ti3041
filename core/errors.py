from django.http import JsonResponse


def not_found(request, exception=None):
    return JsonResponse({'detail': 'Ruta no encontrada.'}, status=404)


def server_error(request):
    return JsonResponse({'detail': 'Error interno del servidor.'}, status=500)
