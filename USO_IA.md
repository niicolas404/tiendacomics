**Se usa IA Copilot para la creación de un archivo "validators.py" el cual valida el rut y luego lo importa hacia models. También se usa para importar uuid a models e incluirlo en el dato "codigo" dentro de el modelo "Reserva", para que dicho campo sea unico y se cree al generar una reserva sin tener que pedirselo al usuario.


**Se usa IA Copilot para separar el stock del dato "disponibilidad" para que así se pueda quitar un comic si el admin lo ve conveniente sin tener que ajustar el stock en "0" para sacarlo de la pagina web. Ahora los que estan sin stock se muestran como "Agotado".


**Se usa IA Copilot para generar una barra de busqueda que permita filtrar por titulo de cómic y editorial (o ambas a la vez).


**Se usa IA Copilot para crear la validación de datos (Email, Rut y control de stock ) Los resultados se muestran desde "reserva.html", cuando el usuario registra sus datos.


--------------------------------------------------------------------------------------------------------------------------


**Se usa IA Copilot para agregar registro.html y permitir registrar usuarios. Al mismo tiempo se deniega la reserva de cómics a un usuario sin autenticación y para ello se oculta el formulario de reserva; un mensaje de "se necesita iniciar sesion" se muestra en lugar del formlario. 

**Ia copilot Agrega estructura sesión.html con logica de bloques y agrega el formulario junto a las conexiones en views.py con forms.py.

**Se usa IA copilot para agregar rutas de tokens en el urls.py y además para agregar permisos de autenticación a los ViewSet en Api.py de eventos.

**Se usa IA Copilot para crear services.py en la app "catalogo" para centralizar la creación de reservas, comprobar disponibilidad y stock, registrar la reserva vinculada al usuario y descontar ejemplares dentro de una trasaccion. Así, tanto reserva desde el sitio (views.py) como la reserva por API (serializers.py) usan la misma función sin duplicar la logica. También la IA ayudó a la creación de la api privada, intregrando reservas a api.py y en el views.py para que las rutas privadas exijan token en la cabecera authorization.


**Se usa IA Copilot para preparar los archivos estáticos y hosts para producción en el settings.py del proyecto; se configura la ruta static para que STATIC_ROOT apunte a staticfiles/ para separar de la carpeta fuente "static/", y "STATIC_URL" pasa a ser "/static/". DEBUG  y ALLOWED_HOSTS se configuran mediante variables de entorno. En producción tambien exige DJANGO_SECRET_KEY.

**Se usa IA copilot para construir tablas con enlaces para pruebas de usuario e implementar una guia detallada de todo lo que se necesita para que cada peticion de usuario funcione correctamente. Todo se encuentra documentado en README.MD

**Se usa Ia para una mejora de estilo con css. Los cambios estan en style.css y las plantillas html. Ahora, el boton "mis reservas" aparece solo si el usuario esta logueado, de lo contrario el boton se cambia a uno llamado "catalogo", el cual redirige al incio de la pagina. Se cambia la paleta de colores, y el tamaño tanto para la web como para dispositivos mobiles. Adicionalmente se agrega un boton para volver al catalogo cuando la busqueda de comics coincide con un comics disponible.