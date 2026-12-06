
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from catalogo import views
from tiendacomics import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.base, name='catalogo_inicio'),
    path('registrar/', views.registrar, name='registrar'),
    path('sesion/', views.sesion, name='sesion'),
    path(
        'cerrar-sesion/',
        auth_views.LogoutView.as_view(next_page='catalogo_inicio'),
        name='cerrar_sesion',
    ),
    path('reservar/<int:comic_id>', views.reservar),
    path('comprobante/<uuid:codigo>', views.comprobante, name='comprobante'),
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
