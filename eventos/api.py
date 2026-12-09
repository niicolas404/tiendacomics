from rest_framework import mixins, routers, viewsets
from rest_framework.permissions import (
    IsAdminUser,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)

from catalogo.models import Comic, Editorial, Reserva
from .serializer import (
    ComicSerializer,
    ComicUpdateSerializer,
    EditorialSerializer,
    ReservaSerializer,
)


class EditorialViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Editorial.objects.all().order_by('nombre')
    serializer_class = EditorialSerializer
    permission_classes = (IsAuthenticatedOrReadOnly,)


class ComicViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ComicSerializer
    permission_classes = (IsAuthenticatedOrReadOnly,)
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_permissions(self):
        if self.action in ('partial_update', 'update'):
            permission_classes = (IsAdminUser,)
        else:
            permission_classes = self.permission_classes
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action in ('partial_update', 'update'):
            return ComicUpdateSerializer
        return self.serializer_class

    def get_queryset(self):
        comics = Comic.objects.select_related('editorial')
        user = self.request.user
        if not (user.is_authenticated and user.is_staff):
            comics = comics.filter(disponible=True)
        comics = comics.order_by('pk')
        editorial = self.request.query_params.get('editorial', '').strip()
        titulo = self.request.query_params.get(
            'q',
            self.request.query_params.get('buscar', ''),
        ).strip()

        if editorial.isdecimal():
            comics = comics.filter(editorial_id=editorial)
        if titulo:
            comics = comics.filter(titulo__icontains=titulo)

        return comics


class ReservaViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ReservaSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return (
            Reserva.objects.filter(usuario=self.request.user)
            .select_related('comic')
            .order_by('-fecha_reserva', '-pk')
        )


router = routers.DefaultRouter()
router.register('editoriales', EditorialViewSet, basename='editorial')
router.register('comics', ComicViewSet, basename='comic')
router.register('reservas', ReservaViewSet, basename='reserva')

urlpatterns = router.urls