"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from api.views import (
    CustomLoginView,
    EmisionView,
    EmisionDetalleView,
    EmisionCancelarView,
    TipoDocumentoListView,
    DirectorioSearchView,
    DirectorioDeleteView,
    TurnoView,
    TurnoDetalleView,
    TurnoCancelarView,
    PaqueteView,
    PaqueteDetalleView,
    PaqueteMarcarImpresosView,
    EstructuraOrganizacionalView,
    PerfilUsuarioView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/login/', CustomLoginView.as_view(), name='token_obtain_pair'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/tipos-documento/', TipoDocumentoListView.as_view(), name='tipos-documento'),
    path('api/emision/', EmisionView.as_view(), name='emision'),
    path('api/emision/<int:pk>/', EmisionDetalleView.as_view(), name='emision-detalle'),
    path('api/emision/<int:pk>/cancelar/', EmisionCancelarView.as_view(), name='emision-cancelar'),
    path('api/directorio/', DirectorioSearchView.as_view(), name='directorio-search'),
    path('api/directorio/<int:pk>/', DirectorioDeleteView.as_view(), name='directorio-delete'),
    path('api/turnos/', TurnoView.as_view(), name='turnos'),
    path('api/turnos/<int:pk>/', TurnoDetalleView.as_view(), name='turno-detalle'),
    path('api/turnos/<int:pk>/cancelar/', TurnoCancelarView.as_view(), name='turno-cancelar'),
    path('api/paquetes/', PaqueteView.as_view(), name='paquetes'),
    path('api/paquetes/<int:pk>/', PaqueteDetalleView.as_view(), name='paquete-detalle'),
    path('api/paquetes/marcar-impresos/', PaqueteMarcarImpresosView.as_view(), name='paquetes-marcar-impresos'),
    path('api/estructura-organizacional/', EstructuraOrganizacionalView.as_view(), name='estructura-organizacional'),
    path('api/auth/perfil/', PerfilUsuarioView.as_view(), name='auth-perfil'),
]
