from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from catalogo.models import Comic, Editorial, Reserva

from catalogo.forms import FormReserva, RegistroUsuarioForm

def base(request):
    comics = Comic.objects.filter(disponible=True)
    search_query = request.GET.get('q', '').strip()
    selected_editorial = request.GET.get('editorial', '')

    if search_query:
        comics = comics.filter(titulo__icontains=search_query)
    if selected_editorial.isdecimal():
        comics = comics.filter(editorial_id=selected_editorial)

    data = {
        'comics': comics,
        'editoriales': Editorial.objects.all(),
        'search_query': search_query,
        'selected_editorial': selected_editorial,
    }
    return render(request, 'base.html', data)

def reservar(request, comic_id):
    comic = get_object_or_404(Comic, id=comic_id, disponible=True)
    authenticated = request.user.is_authenticated

    if request.method == 'POST' and not authenticated:
        return redirect('registrar')

    if request.method == 'POST':
        form = FormReserva(request.POST)
        if form.is_valid():
            with transaction.atomic():
                comic = get_object_or_404(
                    Comic.objects.select_for_update(),
                    id=comic_id,
                    disponible=True,
                )
                cantidad = form.cleaned_data['cantidad_ejemplares']
                if cantidad > comic.stock:
                    form.add_error(
                        'cantidad_ejemplares',
                        f'Solo hay {comic.stock} ejemplares disponibles.',
                    )
                else:
                    reserva = Reserva.objects.create(
                        comic=comic,
                        usuario=request.user,
                        nombre_cliente=(
                            request.user.first_name or request.user.get_username()
                        ),
                        correo_cliente=request.user.email,
                        rut_cliente=form.cleaned_data['rut_cliente'],
                        cantidad_ejemplares=cantidad,
                    )
                    comic.stock -= cantidad
                    comic.save(update_fields=['stock'])
                    return redirect('comprobante', codigo=reserva.codigo)
    else:
        form = FormReserva() if authenticated else None

    data = {
        'comic': comic,
        'form': form,
        'authenticated': authenticated,
        'cliente_nombre': (
            request.user.first_name or request.user.get_username()
            if authenticated else ''
        ),
        'cliente_correo': request.user.email if authenticated else '',
    }
    return render(request, 'reservar.html', data)


@login_required
def reservas(request):
    reservas_usuario = (
        Reserva.objects.filter(usuario=request.user)
        .select_related('comic')
        .order_by('-fecha_reserva', '-pk')
    )
    return render(request, 'reservas.html', {'reservas': reservas_usuario})


@login_required
def comprobante(request, codigo):
    reserva = get_object_or_404(
        Reserva,
        codigo=codigo,
        usuario=request.user,
    )
    return render(request, 'comprobante.html', {'reserva': reserva})


def registrar(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            form.save()
            return render(request, 'registrar.html', {
                'registro_exitoso': True,
                'sesion_url': reverse('sesion'),
            })
    else:
        form = RegistroUsuarioForm()

    return render(request, 'registrar.html', {'form': form})