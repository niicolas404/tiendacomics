from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .validators import validar_rut


class InicioSesionForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "Nombre de usuario o contraseña incorrectos.",
        "inactive": "Esta cuenta está inactiva.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Nombre de usuario"
        self.fields["username"].widget.attrs.update({
            "class": "form-control",
            "autocomplete": "username",
        })
        self.fields["password"].label = "Contraseña"
        self.fields["password"].widget.attrs.update({
            "class": "form-control",
            "autocomplete": "current-password",
        })


class RegistroUsuarioForm(UserCreationForm):
    username = forms.CharField(max_length=150, label="Nombre de usuario")
    first_name = forms.CharField(max_length=150, label="Nombre")
    email = forms.EmailField(required=True, label="Correo")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Ya existe una cuenta con ese correo.")
        return email


class FormReserva(forms.Form):
    nombre_cliente = forms.CharField(max_length=50, label="Nombre")
    correo_cliente = forms.EmailField(max_length=50, label="Correo")
    rut_cliente = forms.CharField(
        max_length=12, label="RUT", validators=[validar_rut]
    )
    cantidad_ejemplares = forms.IntegerField(
        min_value=1,
        max_value=3,
        label="Cantidad de ejemplares",
        error_messages={
            'min_value': 'La cantidad mínima es 1.',
            'max_value': 'La cantidad máxima es 3.',
        },
    )

    nombre_cliente.widget.attrs['class'] = 'form-control'
    correo_cliente.widget.attrs['class'] = 'form-control'
    rut_cliente.widget.attrs['class'] = 'form-control'
    cantidad_ejemplares.widget.attrs['class'] = 'form-control'
    