from rest_framework import serializers

from catalogo.models import Comic, Editorial


class EditorialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Editorial
        fields = ('id', 'nombre', 'descripcion')


class ComicSerializer(serializers.ModelSerializer):
    editorial = serializers.CharField(source='editorial.nombre', read_only=True)
    agotado = serializers.SerializerMethodField()

    class Meta:
        model = Comic
        fields = (
            'id',
            'titulo',
            'editorial',
            'precio',
            'stock',
            'agotado',
            'portada',
        )

    def get_agotado(self, comic):
        return comic.stock == 0