from rest_framework import mixins, routers, viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from catalogo.models import Comic, Editorial
from .serializer import ComicSerializer, EditorialSerializer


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
    viewsets.GenericViewSet,
):
    serializer_class = ComicSerializer
    permission_classes = (IsAuthenticatedOrReadOnly,)

    def get_queryset(self):
        comics = (
            Comic.objects.filter(disponible=True)
            .select_related('editorial')
            .order_by('pk')
        )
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


router = routers.DefaultRouter()
router.register('editoriales', EditorialViewSet, basename='editorial')
router.register('comics', ComicViewSet, basename='comic')

urlpatterns = router.urls