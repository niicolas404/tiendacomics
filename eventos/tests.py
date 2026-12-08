from datetime import date

from django.test import TestCase
from django.urls import reverse

from catalogo.models import Comic, Editorial


class CatalogApiTests(TestCase):
    def setUp(self):
        self.editorial = Editorial.objects.create(
            nombre='Editorial de prueba',
            descripcion='Descripción de prueba',
        )
        self.comic = Comic.objects.create(
            editorial=self.editorial,
            titulo='Batman',
            autor='Autor de prueba',
            fecha_publicacion=date(2026, 1, 1),
            portada='portadas/batman.jpg',
            precio=1500,
            tomo=1,
            stock=0,
            disponible=True,
        )

    def test_public_editorial_and_comic_lists_include_expected_data(self):
        editorial_response = self.client.get(reverse('editorial-list'))
        comic_response = self.client.get(reverse('comic-list'))

        self.assertEqual(editorial_response.status_code, 200)
        self.assertFalse(editorial_response.wsgi_request.user.is_authenticated)
        self.assertEqual(
            editorial_response.json()[0]['nombre'],
            'Editorial de prueba',
        )
        self.assertEqual(comic_response.status_code, 200)
        self.assertFalse(comic_response.wsgi_request.user.is_authenticated)
        comic_data = comic_response.json()[0]
        self.assertEqual(comic_data['titulo'], 'Batman')
        self.assertEqual(comic_data['editorial'], 'Editorial de prueba')
        self.assertEqual(comic_data['precio'], 1500)
        self.assertEqual(comic_data['stock'], 0)
        self.assertTrue(comic_data['agotado'])
        self.assertEqual(
            comic_data['portada'],
            'http://testserver/media/portadas/batman.jpg',
        )

    def test_comic_detail_is_public_and_returns_json(self):
        response = self.client.get(
            reverse('comic-detail', kwargs={'pk': self.comic.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertEqual(response.json()['id'], self.comic.pk)
        self.assertEqual(response.json()['titulo'], 'Batman')

    def test_comics_can_be_filtered_by_editorial_and_title_together(self):
        other_editorial = Editorial.objects.create(nombre='Otra editorial')
        Comic.objects.create(
            editorial=other_editorial,
            titulo='Superman',
            autor='Otro autor',
            fecha_publicacion=date(2026, 2, 1),
            portada='portadas/superman.jpg',
            precio=2000,
            tomo=1,
            stock=2,
            disponible=True,
        )

        response = self.client.get(
            reverse('comic-list'),
            {'editorial': self.editorial.pk, 'q': 'bat'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [comic['titulo'] for comic in response.json()],
            ['Batman'],
        )

    def test_comics_can_be_filtered_by_editorial_alone(self):
        other_editorial = Editorial.objects.create(nombre='Otra editorial')
        Comic.objects.create(
            editorial=other_editorial,
            titulo='Superman',
            autor='Otro autor',
            fecha_publicacion=date(2026, 2, 1),
            portada='portadas/superman.jpg',
            precio=2000,
            tomo=1,
            stock=2,
            disponible=True,
        )

        response = self.client.get(
            reverse('comic-list'),
            {'editorial': self.editorial.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [comic['titulo'] for comic in response.json()],
            ['Batman'],
        )

    def test_comics_can_be_searched_by_title_with_q_or_legacy_buscar(self):
        for search_param in ('q', 'buscar'):
            with self.subTest(search_param=search_param):
                response = self.client.get(
                    reverse('comic-list'),
                    {search_param: 'bAt'},
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [comic['titulo'] for comic in response.json()],
                    ['Batman'],
                )

    def test_unavailable_comics_are_hidden_from_list_and_detail(self):
        self.comic.disponible = False
        self.comic.save(update_fields=['disponible'])

        list_response = self.client.get(reverse('comic-list'))
        detail_response = self.client.get(
            reverse('comic-detail', kwargs={'pk': self.comic.pk})
        )

        self.assertEqual(list_response.json(), [])
        self.assertEqual(detail_response.status_code, 404)

    def test_nonexistent_comic_detail_returns_404(self):
        response = self.client.get(
            reverse('comic-detail', kwargs={'pk': 999999})
        )

        self.assertEqual(response.status_code, 404)

    def test_catalog_endpoints_reject_writes(self):
        comic_detail = reverse('comic-detail', kwargs={'pk': self.comic.pk})
        editorial_detail = reverse(
            'editorial-detail',
            kwargs={'pk': self.editorial.pk},
        )
        write_attempts = (
            ('POST', reverse('comic-list')),
            ('PUT', comic_detail),
            ('PATCH', comic_detail),
            ('DELETE', comic_detail),
            ('POST', reverse('editorial-list')),
            ('PUT', editorial_detail),
            ('PATCH', editorial_detail),
            ('DELETE', editorial_detail),
        )

        for method, url in write_attempts:
            with self.subTest(method=method, url=url):
                response = self.client.generic(
                    method,
                    url,
                    data='{}',
                    content_type='application/json',
                )

                self.assertEqual(response.status_code, 405)
                self.assertFalse(response.wsgi_request.user.is_authenticated)

# Create your tests here.
