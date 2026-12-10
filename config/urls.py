from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from core.views import PersonaViewSet, TerrenoViewSet, ViviendaViewSet, PuntoAccesoViewSet
from core.history import IntentoAccesoViewSet
from core.final_api import (info, UIDView, MovilView, CanjeView, InvitacionViewSet, CambioDuracionViewSet,
                            CredencialViewSet, AutorizacionViewSet, DispositivoViewSet)
from core.errors import not_found, server_error
handler404 = not_found
handler500 = server_error
router = DefaultRouter()
router.register('personas', PersonaViewSet)
router.register('terrenos', TerrenoViewSet)
router.register('viviendas', ViviendaViewSet)
router.register('accesos', PuntoAccesoViewSet)
router.register('intentos-acceso', IntentoAccesoViewSet, basename='intento-acceso')
router.register('invitaciones', InvitacionViewSet)
router.register('cambios-duracion', CambioDuracionViewSet)
router.register('credenciales', CredencialViewSet)
router.register('autorizaciones', AutorizacionViewSet)
router.register('dispositivos', DispositivoViewSet)
urlpatterns = [path('api/info/', info), path('api/accesos/uid/', UIDView.as_view()),
               path('api/accesos/movil/', MovilView.as_view()), path('api/accesos/invitacion/', CanjeView.as_view()), path('admin/', admin.site.urls), path('api/token/', TokenObtainPairView.as_view()),
               path('api/token/refresh/', TokenRefreshView.as_view()), path('api/', include(router.urls))]
