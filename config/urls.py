from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from core.views import PersonaViewSet, TerrenoViewSet, ViviendaViewSet, PuntoAccesoViewSet
router = DefaultRouter()
router.register('personas', PersonaViewSet)
router.register('terrenos', TerrenoViewSet)
router.register('viviendas', ViviendaViewSet)
router.register('accesos', PuntoAccesoViewSet)
urlpatterns = [path('admin/', admin.site.urls), path('api/token/', TokenObtainPairView.as_view()),
               path('api/token/refresh/', TokenRefreshView.as_view()), path('api/', include(router.urls))]
