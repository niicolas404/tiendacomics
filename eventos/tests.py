from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from catalogo.models import Comic, Editorial, Reserva


class PrivateApiView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        return Response({'detail': 'private'})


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

                self.assertEqual(response.status_code, 401)
                self.assertFalse(response.wsgi_request.user.is_authenticated)

        user = get_user_model().objects.create_user(
            username='catalog-writer',
            password='test-password',
        )
        token = AccessToken.for_user(user)
        for method, url in write_attempts:
            with self.subTest(method=method, url=url, authenticated=True):
                response = self.client.generic(
                    method,
                    url,
                    data='{}',
                    content_type='application/json',
                    HTTP_AUTHORIZATION=f'Bearer {token}',
                )

                expected_status = (
                    403
                    if url == comic_detail and method in ('PUT', 'PATCH')
                    else 405
                )
                self.assertEqual(response.status_code, expected_status)

    def test_staff_can_patch_comic_and_view_unavailable_comics(self):
        self.comic.disponible = False
        self.comic.save(update_fields=['disponible'])
        staff_user = get_user_model().objects.create_user(
            username='catalog-staff',
            password='test-password',
            is_staff=True,
        )
        token = AccessToken.for_user(staff_user)
        detail_url = reverse('comic-detail', kwargs={'pk': self.comic.pk})

        public_response = self.client.get(detail_url)
        staff_response = self.client.get(
            detail_url,
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertEqual(public_response.status_code, 404)
        self.assertEqual(staff_response.status_code, 200)

        response = self.client.patch(
            detail_url,
            data='{"precio": 2500, "stock": 5, "disponible": true}',
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

        self.assertEqual(response.status_code, 200)
        self.comic.refresh_from_db()
        self.assertEqual(self.comic.precio, 2500)
        self.assertEqual(self.comic.stock, 5)
        self.assertTrue(self.comic.disponible)


class ReservaApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='reserva-user',
            first_name='Ana Pérez',
            email='ana@example.com',
            password='test-password',
        )
        self.other_user = get_user_model().objects.create_user(
            username='otra-cuenta',
            first_name='Otra persona',
            email='otra@example.com',
            password='test-password',
        )
        editorial = Editorial.objects.create(nombre='Editorial de reservas')
        self.comic = Comic.objects.create(
            editorial=editorial,
            titulo='Cómic de reserva',
            autor='Autor de prueba',
            fecha_publicacion=date(2026, 1, 1),
            portada='portadas/reserva.jpg',
            precio=1500,
            tomo=1,
            stock=4,
            disponible=True,
        )
        self.token = AccessToken.for_user(self.user)
        self.url = reverse('reserva-list')
        self.auth = {'HTTP_AUTHORIZATION': f'Bearer {self.token}'}

    def create_reservation(self, user, quantity=1):
        return Reserva.objects.create(
            comic=self.comic,
            usuario=user,
            nombre_cliente=user.first_name or user.get_username(),
            correo_cliente=user.email,
            rut_cliente='12.345.678-5',
            cantidad_ejemplares=quantity,
        )

    def test_reservation_routes_require_authentication_and_scope_to_owner(self):
        own_reservation = self.create_reservation(self.user)
        other_reservation = self.create_reservation(self.other_user)

        self.assertEqual(self.client.get(self.url).status_code, 401)
        unauthenticated_create = self.client.post(
            self.url,
            data={
                'comic': self.comic.pk,
                'rut_cliente': '12.345.678-5',
                'cantidad_ejemplares': 1,
            },
            content_type='application/json',
        )
        self.assertEqual(unauthenticated_create.status_code, 401)

        expired_token = AccessToken.for_user(self.user)
        expired_token.set_exp(lifetime=timedelta(seconds=-1))
        expired_response = self.client.get(
            self.url,
            HTTP_AUTHORIZATION=f'Bearer {expired_token}',
        )
        self.assertEqual(expired_response.status_code, 401)

        response = self.client.get(self.url, **self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [reservation['id'] for reservation in response.json()],
            [own_reservation.pk],
        )

        own_detail = self.client.get(
            reverse('reserva-detail', kwargs={'pk': own_reservation.pk}),
            **self.auth,
        )
        other_detail = self.client.get(
            reverse('reserva-detail', kwargs={'pk': other_reservation.pk}),
            **self.auth,
        )
        self.assertEqual(own_detail.status_code, 200)
        self.assertEqual(other_detail.status_code, 404)

    def test_logged_in_web_session_alone_does_not_authenticate_api(self):
        self.create_reservation(self.user)
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_reservations_cannot_be_updated_or_deleted_through_the_api(self):
        reservation = self.create_reservation(self.user)
        detail_url = reverse('reserva-detail', kwargs={'pk': reservation.pk})

        for method in ('PUT', 'PATCH', 'DELETE'):
            with self.subTest(method=method):
                response = self.client.generic(
                    method,
                    detail_url,
                    data='{}',
                    content_type='application/json',
                    **self.auth,
                )
                self.assertEqual(response.status_code, 405)

        reservation.refresh_from_db()
        self.assertEqual(reservation.cantidad_ejemplares, 1)

    def test_create_reservation_uses_authenticated_user_and_reduces_stock(self):
        response = self.client.post(
            self.url,
            data={
                'comic': self.comic.pk,
                'rut_cliente': '12.345.678-5',
                'cantidad_ejemplares': 2,
                'usuario': self.other_user.pk,
                'nombre_cliente': 'Nombre falso',
                'correo_cliente': 'falso@example.com',
            },
            content_type='application/json',
            **self.auth,
        )

        self.assertEqual(response.status_code, 201, response.content)
        reservation = Reserva.objects.get()
        self.assertEqual(reservation.usuario, self.user)
        self.assertEqual(reservation.nombre_cliente, 'Ana Pérez')
        self.assertEqual(reservation.correo_cliente, 'ana@example.com')
        self.assertEqual(reservation.cantidad_ejemplares, 2)
        self.comic.refresh_from_db()
        self.assertEqual(self.comic.stock, 2)

    def test_invalid_rut_quantity_stock_and_availability_are_rejected(self):
        invalid_reservations = (
            (
                {'comic': self.comic.pk, 'rut_cliente': '12.345.678-4',
                 'cantidad_ejemplares': 1},
                'rut_cliente',
            ),
            (
                {'comic': self.comic.pk, 'rut_cliente': '12.345.678-5',
                 'cantidad_ejemplares': 0},
                'cantidad_ejemplares',
            ),
            (
                {'comic': self.comic.pk, 'rut_cliente': '12.345.678-5',
                 'cantidad_ejemplares': 4},
                'cantidad_ejemplares',
            ),
        )
        for data, error_field in invalid_reservations:
            with self.subTest(data=data):
                response = self.client.post(
                    self.url,
                    data=data,
                    content_type='application/json',
                    **self.auth,
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(error_field, response.json())

        self.comic.stock = 1
        self.comic.save(update_fields=['stock'])
        response = self.client.post(
            self.url,
            data={
                'comic': self.comic.pk,
                'rut_cliente': '12.345.678-5',
                'cantidad_ejemplares': 2,
            },
            content_type='application/json',
            **self.auth,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('Solo hay 1 ejemplares disponibles.', str(response.json()))

        self.comic.disponible = False
        self.comic.save(update_fields=['disponible'])
        response = self.client.post(
            self.url,
            data={
                'comic': self.comic.pk,
                'rut_cliente': '12.345.678-5',
                'cantidad_ejemplares': 1,
            },
            content_type='application/json',
            **self.auth,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('no está disponible', str(response.json()))
        self.assertEqual(Reserva.objects.count(), 0)


class JwtTokenTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='jwt-user',
            password='test-password',
        )

    def test_token_routes_issue_configured_lifetimes_and_refresh(self):
        response = self.client.post(
            reverse('token_obtener'),
            {'username': 'jwt-user', 'password': 'test-password'},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        tokens = response.json()
        access_token = AccessToken(tokens['access'])
        refresh_token = RefreshToken(tokens['refresh'])
        self.assertEqual(access_token['exp'] - access_token['iat'], 30 * 60)
        self.assertEqual(
            refresh_token['exp'] - refresh_token['iat'],
            24 * 60 * 60,
        )

        refresh_response = self.client.post(
            reverse('token_renovar'),
            {'refresh': tokens['refresh']},
            content_type='application/json',
        )

        self.assertEqual(refresh_response.status_code, 200)
        self.assertIn('access', refresh_response.json())

    def test_private_api_view_requires_a_valid_access_token(self):
        factory = APIRequestFactory()
        private_view = PrivateApiView.as_view()

        anonymous_response = private_view(factory.get('/private/'))
        self.assertEqual(anonymous_response.status_code, 401)

        expired_token = AccessToken.for_user(self.user)
        expired_token.set_exp(lifetime=timedelta(seconds=-1))
        expired_response = private_view(
            factory.get(
                '/private/',
                HTTP_AUTHORIZATION=f'Bearer {expired_token}',
            )
        )
        self.assertEqual(expired_response.status_code, 401)

        valid_token = AccessToken.for_user(self.user)
        authenticated_response = private_view(
            factory.get(
                '/private/',
                HTTP_AUTHORIZATION=f'Bearer {valid_token}',
            )
        )
        self.assertEqual(authenticated_response.status_code, 200)

# Create your tests here.
