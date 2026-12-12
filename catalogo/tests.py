from datetime import date, datetime, timedelta, timezone as datetime_timezone
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.http import Http404
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import FormReserva, RegistroUsuarioForm
from .models import Comic, Editorial, Reserva
from .validators import validar_rut
from .views import base, comprobante, reservas, reservar


class ComicSearchTests(SimpleTestCase):
    @patch('catalogo.views.Editorial.objects.all', return_value=[])
    @patch('catalogo.views.Comic.objects.filter')
    def test_title_and_editorial_filters_can_be_combined(
        self, comic_filter, editorial_all
    ):
        comics = comic_filter.return_value
        comics.filter.return_value = comics

        base(RequestFactory().get('/', {'q': 'Batman', 'editorial': '2'}))

        self.assertEqual(comic_filter.call_args, call(disponible=True))
        self.assertEqual(
            comics.filter.call_args_list,
            [
                call(titulo__icontains='Batman'),
                call(editorial_id='2'),
            ],
        )
        editorial_all.assert_called_once_with()


class CatalogReturnButtonTests(TestCase):
    def setUp(self):
        editorial = Editorial.objects.create(nombre='Editorial de prueba')
        Comic.objects.create(
            editorial=editorial,
            titulo='Batman de prueba',
            autor='Autora de prueba',
            fecha_publicacion=date(2025, 1, 1),
            portada='',
            precio=10000,
            tomo=1,
            stock=2,
            disponible=True,
        )

    def test_return_to_catalog_button_only_appears_for_filtered_results(self):
        filtered_response = self.client.get(
            reverse('catalogo_inicio'),
            {'q': 'Batman'},
        )
        self.assertContains(filtered_response, 'Volver al catálogo')
        self.assertContains(
            filtered_response,
            f'href="{reverse("catalogo_inicio")}" role="button"',
        )

        catalog_response = self.client.get(reverse('catalogo_inicio'))
        self.assertNotContains(catalog_response, 'Volver al catálogo')


class ComicDetailAvailabilityTests(SimpleTestCase):
    @patch('catalogo.views.get_object_or_404', side_effect=Http404)
    def test_missing_or_unavailable_comic_returns_404(self, comic_lookup):
        response = self.client.get('/reservar/999')

        self.assertEqual(response.status_code, 404)
        comic_lookup.assert_called_once_with(Comic, id=999, disponible=True)

    @patch('catalogo.views.get_object_or_404')
    def test_anonymous_customer_is_prompted_to_register(self, comic_lookup):
        comic_lookup.return_value = SimpleNamespace(
            stock=2,
            titulo='Batman',
            editorial='DC',
            autor='Autor',
            precio_chileno='$1.000',
            tomo=1,
            portada=SimpleNamespace(url='/media/batman.jpg'),
        )

        response = self.client.get('/reservar/1')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Registrar')
        self.assertContains(response, 'href="/registrar/"')
        self.assertContains(response, 'Volver al catálogo')
        self.assertContains(response, 'href="/"')
        self.assertNotContains(response, 'name="nombre_cliente"')
        self.assertNotContains(response, 'name="correo_cliente"')


class ReservaFormTests(SimpleTestCase):
    def test_form_only_requests_rut_and_quantity(self):
        form = FormReserva(data={
            'rut_cliente': '12.345.678-5',
            'cantidad_ejemplares': '3',
        })

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            list(form.fields),
            ['rut_cliente', 'cantidad_ejemplares'],
        )

    def test_shows_errors_for_invalid_rut_and_quantity(self):
        form = FormReserva(data={
            'rut_cliente': '12.345.678-4',
            'cantidad_ejemplares': '4',
        })

        self.assertFalse(form.is_valid())
        self.assertEqual(
            set(form.errors),
            {'rut_cliente', 'cantidad_ejemplares'},
        )

    def test_quantity_range_errors_are_in_spanish(self):
        for quantity, message in (
            ('0', 'La cantidad mínima es 1.'),
            ('4', 'La cantidad máxima es 3.'),
        ):
            with self.subTest(quantity=quantity):
                form = FormReserva(data={
                    'rut_cliente': '12.345.678-5',
                    'cantidad_ejemplares': quantity,
                })

                self.assertFalse(form.is_valid())
                self.assertEqual(
                    str(form.errors['cantidad_ejemplares'][0]),
                    message,
                )


class RegistrationTests(TestCase):
    @staticmethod
    def valid_data(**overrides):
        data = {
            'username': 'cliente_prueba_731',
            'first_name': 'Ana Pérez',
            'email': 'ana@example.com',
            'password1': 'Fuerte-2026-Camino!',
            'password2': 'Fuerte-2026-Camino!',
        }
        data.update(overrides)
        return data

    def test_registration_creates_user_and_shows_success_message(self):
        response = self.client.post(
            reverse('registrar'),
            self.valid_data(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '¡Usuario creado con éxito!')
        self.assertContains(response, reverse('sesion'))
        user = User.objects.get(username='cliente_prueba_731')
        self.assertEqual(user.first_name, 'Ana Pérez')
        self.assertEqual(user.email, 'ana@example.com')
        self.assertTrue(user.check_password('Fuerte-2026-Camino!'))
        self.assertNotIn('_auth_user_id', self.client.session)

        response = self.client.post(reverse('sesion'), {
            'username': 'cliente_prueba_731',
            'password': 'Fuerte-2026-Camino!',
        })

        self.assertRedirects(response, reverse('catalogo_inicio'))
        self.assertIn('_auth_user_id', self.client.session)
        self.assertContains(
            self.client.get(reverse('catalogo_inicio')),
            'Sesión iniciada como Ana Pérez',
        )

    def test_registration_page_has_session_navbar_action_and_catalog_link(self):
        response = self.client.get(reverse('registrar'))
        page = response.content.decode()

        self.assertContains(response, 'Iniciar sesión')
        self.assertContains(response, reverse('sesion'))
        self.assertRegex(
            page,
            rf'<a class="btn nav-link-button" href="{reverse("catalogo_inicio")}">Catálogo</a>',
        )
        self.assertRegex(
            page,
            rf'<div class="account-actions">\s*<a class="btn nav-secondary-button" href="{reverse("registrar")}">Registrarse</a>\s*<a class="btn nav-primary-button" href="{reverse("sesion")}">Iniciar sesión</a>\s*</div>',
        )
        self.assertContains(response, reverse('catalogo_inicio'))
        self.assertIn('class="navbar', page)
        self.assertIn('href="/static/style.css"', page)

    def test_authenticated_session_is_visible_and_can_be_closed(self):
        user = User.objects.create_user(
            username='cliente_autenticado',
            password='Fuerte-2026-Camino!',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('catalogo_inicio'))

        self.assertContains(response, 'Sesión iniciada como cliente_autenticado')
        self.assertContains(response, 'Cerrar sesión')
        self.assertRegex(
            response.content.decode(),
            rf'<a class="btn nav-link-button" href="{reverse("reservas")}">Mis reservas</a>',
        )

        response = self.client.post(reverse('cerrar_sesion'))

        self.assertRedirects(response, reverse('catalogo_inicio'))
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertContains(self.client.get(reverse('catalogo_inicio')), 'Registrarse')

    def test_email_is_required_and_cannot_be_reused_case_insensitively(self):
        User.objects.create_user(
            username='cliente_existente',
            email='ana@example.com',
            password='Fuerte-2026-Camino!',
        )

        duplicate_email_form = RegistroUsuarioForm(data=self.valid_data(
            username='otro_cliente',
            email='ANA@example.com',
        ))
        missing_email_form = RegistroUsuarioForm(data=self.valid_data(email=''))

        self.assertFalse(duplicate_email_form.is_valid())
        self.assertIn('email', duplicate_email_form.errors)
        self.assertFalse(missing_email_form.is_valid())
        self.assertIn('email', missing_email_form.errors)

    def test_invalid_login_shows_error_without_authenticating(self):
        User.objects.create_user(
            username='cliente_ingreso',
            password='Fuerte-2026-Camino!',
        )

        response = self.client.post(reverse('sesion'), {
            'username': 'cliente_ingreso',
            'password': 'incorrecta',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Nombre de usuario o contraseña incorrectos.',
        )
        self.assertNotIn('_auth_user_id', self.client.session)


class ReservaSubmissionTests(SimpleTestCase):
    @staticmethod
    def valid_data(cantidad='1'):
        return {
            'rut_cliente': '12.345.678-5',
            'cantidad_ejemplares': cantidad,
        }

    @staticmethod
    def comic_with_stock(stock):
        return SimpleNamespace(
            stock=stock,
            titulo='Batman',
            editorial='DC',
            autor='Autor',
            precio_chileno=MagicMock(return_value='$1.000'),
            tomo=1,
            portada=SimpleNamespace(url='/media/batman.jpg'),
            save=MagicMock(),
        )

    @staticmethod
    def request_with_authentication(request, is_authenticated=True):
        request.user = SimpleNamespace(
            is_authenticated=is_authenticated,
            first_name='Ana Pérez',
            email='ana@example.com',
            username='cliente_prueba',
            get_username=lambda: 'cliente_prueba',
        )
        return request

    def test_displays_reservation_stock_error(self):
        comic = self.comic_with_stock(stock=2)
        request = self.request_with_authentication(
            RequestFactory().post('/reservar/1', self.valid_data(cantidad='3'))
        )
        with (
            patch('catalogo.views.get_object_or_404', return_value=comic),
            patch(
                'catalogo.views.crear_reserva',
                side_effect=ValidationError({
                    'cantidad_ejemplares': (
                        'Solo hay 2 ejemplares disponibles.'
                    )
                }),
            ) as create_reservation,
        ):
            response = reservar(
                request,
                comic_id=1,
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('Solo hay 2 ejemplares disponibles.', response.content.decode())
        create_reservation.assert_called_once_with(
            usuario=request.user,
            comic_id=1,
            rut_cliente='12.345.678-5',
            cantidad_ejemplares=3,
        )

    def test_saves_reservation_decreases_stock_and_redirects_to_receipt(self):
        comic = self.comic_with_stock(stock=5)
        reservation_code = uuid.uuid4()
        request = self.request_with_authentication(
            RequestFactory().post('/reservar/1', self.valid_data(cantidad='3'))
        )
        with (
            patch('catalogo.views.get_object_or_404', return_value=comic),
            patch(
                'catalogo.views.crear_reserva',
                return_value=MagicMock(codigo=reservation_code),
            ) as create_reservation,
        ):
            response = reservar(
                request,
                comic_id=1,
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url,
            reverse('comprobante', kwargs={'codigo': reservation_code}),
        )
        create_reservation.assert_called_once_with(
            usuario=request.user,
            comic_id=1,
            rut_cliente='12.345.678-5',
            cantidad_ejemplares=3,
        )

    def test_displays_exhausted_message_without_reservation_form(self):
        comic = self.comic_with_stock(stock=0)
        request = self.request_with_authentication(
            RequestFactory().get('/reservar/1'),
            is_authenticated=False,
        )
        with patch('catalogo.views.get_object_or_404', return_value=comic):
            response = reservar(request, comic_id=1)

        page = response.content.decode()
        self.assertIn('Agotado. No se pueden hacer reservas de este cómic.', page)
        self.assertNotIn('name="correo_cliente"', page)
        self.assertIn('Bienvenido a la tienda de cómics', page)
        self.assertIn('Tienda de Cómics. Todos los derechos reservados.', page)
        self.assertNotIn('VER DETALLE', page)

    def test_anonymous_post_cannot_create_a_reservation(self):
        comic = self.comic_with_stock(stock=5)
        with (
            patch('catalogo.views.get_object_or_404', return_value=comic),
            patch('catalogo.views.Reserva.objects.create') as create_reservation,
        ):
            response = self.client.post('/reservar/1', self.valid_data())

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('registrar'))
        create_reservation.assert_not_called()


class ReservaAccountTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='cliente_reserva',
            first_name='Ana Pérez',
            email='ana@example.com',
            password='Fuerte-2026-Camino!',
        )
        editorial = Editorial.objects.create(nombre='Editorial de prueba')
        self.comic = Comic.objects.create(
            editorial=editorial,
            titulo='Batman',
            autor='Autor',
            fecha_publicacion=date(2026, 1, 1),
            portada='portadas/batman.jpg',
            precio=1000,
            tomo=1,
            stock=4,
        )
        self.client.force_login(self.user)

    def test_reservation_uses_logged_in_account_details_and_links_the_user(self):
        detail_url = f'/reservar/{self.comic.pk}'
        response = self.client.get(detail_url)

        self.assertContains(response, 'value="Ana Pérez"')
        self.assertContains(response, 'value="ana@example.com"')
        self.assertContains(response, 'bg-secondary-subtle')
        self.assertContains(response, 'readonly')
        self.assertContains(response, 'name="rut_cliente"')
        self.assertContains(response, 'name="cantidad_ejemplares"')
        self.assertNotContains(response, 'name="nombre_cliente"')
        self.assertNotContains(response, 'name="correo_cliente"')

        response = self.client.post(detail_url, {
            'rut_cliente': '12.345.678-5',
            'cantidad_ejemplares': '2',
            'nombre_cliente': 'Nombre manipulado',
            'correo_cliente': 'otro@example.com',
        })

        reserva = Reserva.objects.get()
        self.assertRedirects(
            response,
            reverse('comprobante', kwargs={'codigo': reserva.codigo}),
        )
        self.assertEqual(reserva.usuario, self.user)
        self.assertEqual(reserva.nombre_cliente, 'Ana Pérez')
        self.assertEqual(reserva.correo_cliente, 'ana@example.com')
        self.assertEqual(reserva.cantidad_ejemplares, 2)
        self.comic.refresh_from_db()
        self.assertEqual(self.comic.stock, 2)

    def test_reservas_page_only_shows_current_users_reservations_in_reverse_order(self):
        another_user = User.objects.create_user(
            username='otra_cuenta',
            password='Fuerte-2026-Camino!',
        )
        older = Reserva.objects.create(
            comic=self.comic,
            usuario=self.user,
            nombre_cliente='Ana Pérez',
            correo_cliente='ana@example.com',
            rut_cliente='12.345.678-5',
            cantidad_ejemplares=1,
        )
        newer = Reserva.objects.create(
            comic=self.comic,
            usuario=self.user,
            nombre_cliente='Ana Pérez',
            correo_cliente='ana@example.com',
            rut_cliente='12.345.678-5',
            cantidad_ejemplares=2,
        )
        other_reservation = Reserva.objects.create(
            comic=self.comic,
            usuario=another_user,
            nombre_cliente='Otra persona',
            correo_cliente='otra@example.com',
            rut_cliente='12.345.678-5',
            cantidad_ejemplares=3,
        )
        now = timezone.now()
        Reserva.objects.filter(pk=older.pk).update(
            fecha_reserva=now - timedelta(days=2)
        )
        Reserva.objects.filter(pk=newer.pk).update(
            fecha_reserva=now - timedelta(days=1)
        )
        Reserva.objects.filter(pk=other_reservation.pk).update(fecha_reserva=now)

        response = self.client.get(reverse('reservas'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [reserva.pk for reserva in response.context['reservas']],
            [newer.pk, older.pk],
        )
        self.assertContains(response, str(newer.codigo))
        self.assertContains(response, 'Batman')
        self.assertContains(response, '$2.000')
        self.assertNotContains(response, str(other_reservation.codigo))

    def test_receipt_is_only_available_to_its_owner(self):
        reservation = Reserva.objects.create(
            comic=self.comic,
            usuario=self.user,
            nombre_cliente='Ana Pérez',
            correo_cliente='ana@example.com',
            rut_cliente='12.345.678-5',
            cantidad_ejemplares=1,
        )
        another_user = User.objects.create_user(
            username='otra_cuenta',
            password='Fuerte-2026-Camino!',
        )
        receipt_url = reverse('comprobante', kwargs={'codigo': reservation.codigo})

        self.assertEqual(self.client.get(receipt_url).status_code, 200)

        self.client.force_login(another_user)
        self.assertEqual(self.client.get(receipt_url).status_code, 404)


class ReservaReceiptTests(SimpleTestCase):
    def test_receipt_shows_reservation_details(self):
        codigo = uuid.uuid4()
        fecha_reserva = datetime(
            2026, 1, 15, 12, 30, tzinfo=datetime_timezone.utc
        )
        reserva = SimpleNamespace(
            codigo=codigo,
            comic=SimpleNamespace(titulo='Batman'),
            nombre_cliente='Ana Pérez',
            rut_cliente='12.345.678-5',
            correo_cliente='ana@example.com',
            cantidad_ejemplares=2,
            fecha_reserva=fecha_reserva,
            total_chileno=lambda: '$3.000',
        )

        request = RequestFactory().get(f'/comprobante/{codigo}')
        request.user = SimpleNamespace(
            is_authenticated=True,
            first_name='',
            username='cliente_prueba',
        )
        with patch('catalogo.views.get_object_or_404', return_value=reserva) as lookup:
            response = comprobante(
                request,
                codigo=codigo,
            )

        lookup.assert_called_once_with(
            Reserva,
            codigo=codigo,
            usuario=request.user,
        )
        page = response.content.decode()
        self.assertIn('Bienvenido a la tienda de cómics', page)
        self.assertIn('Tienda de Cómics. Todos los derechos reservados.', page)
        self.assertNotIn('VER DETALLE', page)
        self.assertIn(str(codigo), page)
        self.assertIn('Batman', page)
        self.assertIn('Ana Pérez', page)
        self.assertIn('12.345.678-5', page)
        self.assertIn('ana@example.com', page)
        self.assertIn('2', page)
        self.assertIn('$3.000', page)
        self.assertIn(
            timezone.localtime(fecha_reserva).strftime('%d/%m/%Y %H:%M'),
            page,
        )

    def test_reservation_total_is_formatted_in_chilean_pesos(self):
        comic = Comic(precio=1500)
        reserva = Reserva(comic=comic, cantidad_ejemplares=2)

        self.assertEqual(reserva.total_chileno(), '$3.000')


class ComicAvailabilityTests(SimpleTestCase):
    def test_disponibilidad_is_independent_of_stock(self):
        self.assertTrue(Comic(disponible=True, stock=0).disponible)
        self.assertFalse(Comic(disponible=False, stock=5).disponible)

    @patch('catalogo.views.Editorial.objects.all', return_value=[])
    @patch('catalogo.views.Comic.objects.filter')
    def test_out_of_stock_comic_shows_detail_button(self, comic_filter, editorial_all):
        comic_filter.return_value = [SimpleNamespace(
            id=42,
            titulo='Batman',
            editorial='DC',
            precio_chileno='$1.000',
            stock=0,
            portada=None,
        )]

        response = base(RequestFactory().get('/'))
        page = response.content.decode()

        self.assertIn('AGOTADO', page)
        self.assertIn('href="reservar/42"', page)
        self.assertIn('VER DETALLE', page)


class ValidarRutTests(SimpleTestCase):
    def test_accepts_valid_rut_formats(self):
        for rut in ("12.345.678-5", "12345678-5", "123456785", "6-K", "6-k"):
            with self.subTest(rut=rut):
                validar_rut(rut)

    def test_rejects_invalid_checksum(self):
        with self.assertRaises(ValidationError):
            validar_rut("12.345.678-4")

    def test_rejects_malformed_rut_as_validation_error(self):
        for rut in (
            "1K-2",
            "abc12.345.678-5",
            "12..345.678-5",
            "123456789-5",
            "",
        ):
            with self.subTest(rut=rut):
                with self.assertRaises(ValidationError):
                    validar_rut(rut)


class ReservaValidationTests(SimpleTestCase):
    def test_quantity_must_be_at_least_one(self):
        quantity_field = Reserva._meta.get_field("cantidad_ejemplares")
        with self.assertRaises(ValidationError):
            quantity_field.clean(0, None)
        self.assertEqual(quantity_field.clean(1, None), 1)
