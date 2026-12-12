# Tienda de cómics

Aplicación Django para consultar un catálogo de cómics, crear reservas y
administrarlas desde el sitio web o mediante una API REST.

## Información del proyecto

- **URL pública:** <https://niicolasjara.pythonanywhere.com/>
- **Integrante:** Nicolás Giovanni Jara Herrera
- **Tecnologías:** Python, Django, Django REST Framework, SQLite y JWT

## Requisitos

- Git
- Python compatible con las versiones fijadas en `requirements.txt`

## Instalación y ejecución local (Windows / PowerShell)

Clona el repositorio y entra a la carpeta que contiene `manage.py`:

```powershell
git clone https://github.com/niicolas404/tiendacomics.git
cd tiendacomics
```

Crea y activa un entorno virtual e instala las dependencias:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\requirements.txt
```

Si PowerShell no permite activar el entorno, puedes invocar directamente su
intérprete:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

Aplica las migraciones y ejecuta el servidor local:

```powershell
python manage.py migrate
python manage.py runserver
```

Abre <http://127.0.0.1:8000/>. En el entorno local, Django usa SQLite en
`db.sqlite3` y sirve las imágenes desde `media/`.

## Usuarios de prueba

Estas cuentas corresponden a los datos de prueba del ejercicio. No reutilices
estas contraseñas en otros servicios.

| Usuario | Contraseña de prueba | Grupo | Staff | Superusuario |
| --- | --- | --- | --- | --- |
| `admin` | `Inacap.2026` | Ninguno | Sí | Sí |
| `tienda` | `Inacap.2026` | Tienda | Sí | No |
| `cliente1` | `Inacap.2026` | Ninguno | No | No |
| `cliente2` | `Inacap.2026` | Ninguno | No | No |

`cliente1` y `cliente2` tienen al menos dos reservas cada uno en los datos de
prueba. Las reservas se muestran únicamente a su usuario propietario.

## Rutas del sitio web

Las rutas web usan la sesión de Django. Las páginas marcadas como públicas no
requieren iniciar sesión; `/reservas/` y los comprobantes requieren una sesión
del usuario propietario.

| Método | Ruta | Acceso | Función |
| --- | --- | --- | --- |
| `GET` | `/` | Público | Catálogo de cómics disponibles; permite buscar y filtrar por editorial. |
| `GET` | `/reservar/<comic_id>` | Público | Detalle del cómic y formulario de reserva para usuario autenticado. |
| `POST` | `/reservar/<comic_id>` | Sesión requerida para reservar + CSRF | Valida y crea una reserva; si no hay sesión, redirige a registro. |
| `GET` | `/registrar/` | Público | Formulario de creación de cuenta. |
| `POST` | `/registrar/` | Público + CSRF | Valida y registra una cuenta con los validadores de contraseña de Django. |
| `GET` | `/sesion/` | Público | Formulario de inicio de sesión. |
| `POST` | `/sesion/` | Público + CSRF | Inicia sesión con usuario y contraseña. |
| `POST` | `/cerrar-sesion/` | Usuario con sesión + CSRF | Cierra la sesión. |
| `GET` | `/reservas/` | Usuario autenticado | Lista las reservas del usuario actual. |
| `GET` | `/comprobante/<codigo_uuid>` | Usuario autenticado, propietario de la reserva | Muestra el comprobante y su código QR. |
| `GET`, `POST` | `/admin/` | Usuario staff; algunas acciones requieren superusuario | Administración Django de usuarios, cómics, editoriales y reservas mediante formularios CRUD. |

Los formularios POST del sitio usan protección CSRF. En producción se accede
por HTTPS.

## API REST

Las rutas de la API se sirven bajo `/api/`. Las lecturas de catálogo son
públicas. Las rutas privadas requieren un JWT en la cabecera
`Authorization: Bearer ACCESS_TOKEN`; la sesión del sitio o del admin no
sustituye ese token.

| Método | Ruta | ¿Exige token? | Ejemplo de petición |
| --- | --- | --- | --- |
| `GET` | `/api/` | No | `curl -i "https://niicolasjara.pythonanywhere.com/api/"` |
| `GET` | `/api/editoriales/` | No | `curl -i "https://niicolasjara.pythonanywhere.com/api/editoriales/"` |
| `GET` | `/api/editoriales/<id>/` | No | `curl -i "https://niicolasjara.pythonanywhere.com/api/editoriales/ID/"` |
| `GET` | `/api/comics/` | No | `curl -i "https://niicolasjara.pythonanywhere.com/api/comics/?q=batman&editorial=ID"` |
| `GET` | `/api/comics/<id>/` | No | `curl -i "https://niicolasjara.pythonanywhere.com/api/comics/ID/"` |
| `PATCH` | `/api/comics/<id>/` | Sí: JWT de usuario staff | `curl -i -X PATCH "https://niicolasjara.pythonanywhere.com/api/comics/ID/" -H "Authorization: Bearer ACCESS_TOKEN" -H "Content-Type: application/json" -d "{\"precio\":18000,\"stock\":5,\"disponible\":true}"` |
| `GET` | `/api/reservas/` | Sí: JWT de usuario autenticado | `curl -i "https://niicolasjara.pythonanywhere.com/api/reservas/" -H "Authorization: Bearer ACCESS_TOKEN"` |
| `GET` | `/api/reservas/<id>/` | Sí: JWT del propietario | `curl -i "https://niicolasjara.pythonanywhere.com/api/reservas/RESERVA_ID/" -H "Authorization: Bearer ACCESS_TOKEN"` |
| `POST` | `/api/reservas/` | Sí: JWT de usuario autenticado | `curl -i -X POST "https://niicolasjara.pythonanywhere.com/api/reservas/" -H "Authorization: Bearer ACCESS_TOKEN" -H "Content-Type: application/json" -d "{\"comic\":COMIC_ID,\"rut_cliente\":\"RUT_VALIDO\",\"cantidad_ejemplares\":1}"` |
| `POST` | `/api/token/` | No: requiere usuario y contraseña en el cuerpo | `curl -i -X POST "https://niicolasjara.pythonanywhere.com/api/token/" -H "Content-Type: application/json" -d "{\"username\":\"USUARIO\",\"password\":\"CONTRASENA\"}"` |
| `POST` | `/api/token/refresh/` | Sí: requiere el token `refresh` en el cuerpo | `curl -i -X POST "https://niicolasjara.pythonanywhere.com/api/token/refresh/" -H "Content-Type: application/json" -d "{\"refresh\":\"REFRESH_TOKEN\"}"` |

El token de acceso vence en 30 minutos y el token de renovación en 1 día. La
API no permite modificar ni eliminar reservas. La creación valida el RUT, la
cantidad (de 1 a 3), el stock disponible y que el cómic esté disponible.

Reemplaza `ID`, `RESERVA_ID`, `COMIC_ID`, `RUT_VALIDO`, `USUARIO` y
`CONTRASENA` por valores válidos. Para probar en local, cambia el host
`https://niicolasjara.pythonanywhere.com` por `http://127.0.0.1:8000`.

Para consultar una reserva concreta, primero usa `GET /api/reservas/` y toma
el valor numérico del campo `id` de una de tus reservas; úsalo como
`RESERVA_ID`. La respuesta del endpoint de token contiene `access` y
`refresh`. Usa `access` como `ACCESS_TOKEN` en las solicitudes protegidas y no
publiques ni compartas esos tokens.

### Ejemplos de peticiones con curl desde Windows CMD

Los siguientes ejemplos complementan la tabla anterior. Reemplaza `ID`,
`RESERVA_ID`, `COMIC_ID`, `RUT_VALIDO`, `USUARIO`, `CONTRASENA`,
`ACCESS_TOKEN` y `REFRESH_TOKEN` por valores válidos. Para probar en local,
cambia `https://niicolasjara.pythonanywhere.com` por
`http://127.0.0.1:8000`.

**Consultar el índice de la API**

```cmd
curl -i "https://niicolasjara.pythonanywhere.com/api/"
```

**Listar editoriales y consultar una editorial por ID**

```cmd
curl -i "https://niicolasjara.pythonanywhere.com/api/editoriales/"
curl -i "https://niicolasjara.pythonanywhere.com/api/editoriales/ID/"
```

**Listar cómics disponibles y consultar un cómic por ID**

```cmd
curl -i "https://niicolasjara.pythonanywhere.com/api/comics/"
curl -i "https://niicolasjara.pythonanywhere.com/api/comics/ID/"
```

**Buscar cómics por título y filtrar por editorial**

`q` busca por título; `editorial` recibe el ID de una editorial. También se
admite el parámetro `buscar` como alternativa a `q`.

```cmd
curl -i "https://niicolasjara.pythonanywhere.com/api/comics/?q=batman"
curl -i "https://niicolasjara.pythonanywhere.com/api/comics/?editorial=ID"
curl -i "https://niicolasjara.pythonanywhere.com/api/comics/?q=batman&editorial=ID"
```

**Obtener access token y refresh token**

```cmd
curl -i -X POST "https://niicolasjara.pythonanywhere.com/api/token/" -H "Content-Type: application/json" -d "{\"username\":\"USUARIO\",\"password\":\"CONTRASENA\"}"
```

La respuesta contiene `access` y `refresh`. Usa `access` como
`ACCESS_TOKEN` en las solicitudes protegidas. No publiques ni compartas los
tokens.

**Listar las reservas propias**

```cmd
curl -i "https://niicolasjara.pythonanywhere.com/api/reservas/" -H "Authorization: Bearer ACCESS_TOKEN"
```

La respuesta incluye el campo numérico `id` de cada reserva. Usa ese valor
como `RESERVA_ID` para consultar una reserva específica.

**Consultar una reserva propia por ID numérico**

```cmd
curl -i "https://niicolasjara.pythonanywhere.com/api/reservas/RESERVA_ID/" -H "Authorization: Bearer ACCESS_TOKEN"
```

**Crear una reserva**

Reemplaza `COMIC_ID` por el ID de un cómic disponible con stock y `RUT_VALIDO`
por un RUT válido.

```cmd
curl -i -X POST "https://niicolasjara.pythonanywhere.com/api/reservas/" -H "Authorization: Bearer ACCESS_TOKEN" -H "Content-Type: application/json" -d "{\"comic\":COMIC_ID,\"rut_cliente\":\"RUT_VALIDO\",\"cantidad_ejemplares\":1}"
```

**Renovar el access token**

```cmd
curl -i -X POST "https://niicolasjara.pythonanywhere.com/api/token/refresh/" -H "Content-Type: application/json" -d "{\"refresh\":\"REFRESH_TOKEN\"}"
```

**Actualizar precio, stock o disponibilidad de un cómic (solo staff)**

```cmd
curl -i -X PATCH "https://niicolasjara.pythonanywhere.com/api/comics/ID/" -H "Authorization: Bearer ACCESS_TOKEN" -H "Content-Type: application/json" -d "{\"precio\":18000,\"stock\":5,\"disponible\":true}"
```

Para modificar cómics, el token debe pertenecer a una cuenta staff.

Una solicitud privada sin un token válido responde `401`; un usuario sin
permisos de staff que intente modificar un cómic recibe `403`. Los errores de
validación de una reserva responden `400`.
