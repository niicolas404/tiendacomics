
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from catalogo import views
from catalogo.forms import InicioSesionForm
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from tiendacomics import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtener'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_renovar'),
    path('api/', include('eventos.api')),
    path('', views.base, name='catalogo_inicio'),
    path('registrar/', views.registrar, name='registrar'),
    path(
        'sesion/',
        auth_views.LoginView.as_view(
            authentication_form=InicioSesionForm,
            template_name='sesion.html',
            next_page='catalogo_inicio',
            redirect_authenticated_user=True,
        ),
        name='sesion',
    ),
    path(
        'cerrar-sesion/',
        auth_views.LogoutView.as_view(next_page='catalogo_inicio'),
        name='cerrar_sesion',
    ),
    path('reservas/', views.reservas, name='reservas'),
    path('reservar/<int:comic_id>', views.reservar),
    path('comprobante/<uuid:codigo>', views.comprobante, name='comprobante'),
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
