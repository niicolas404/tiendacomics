# Tienda de cómics

## Requisitos

- Git
- Python compatible con la versión de Django indicada en `requeriments.txt`

## Instalación en Windows (PowerShell)

Clona el repositorio y entra a la carpeta que contiene `manage.py`:

```powershell
git clone https://github.com/TU_USUARIO/TU_REPOSITORIO.git
cd TU_REPOSITORIO
```

Reemplaza la URL y el nombre de carpeta de ejemplo por los del repositorio.
Desde esa carpeta, crea y activa un entorno virtual:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instala las dependencias del proyecto:

```powershell
python -m pip install -r .\requeriments.txt
```

Si PowerShell no permite activar el entorno, usa directamente su intérprete:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\requeriments.txt
```

En ese caso, usa también `.\.venv\Scripts\python.exe` en lugar de `python`
para los comandos `manage.py` de las secciones siguientes.

## Preparar y ejecutar

Aplica las migraciones para crear la base de datos SQLite:

```powershell
python manage.py migrate
```

Inicia el servidor de desarrollo:

```powershell
python manage.py runserver
```

Abre <http://127.0.0.1:8000/> en el navegador. 

-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


## API publica de catálogo

`q` busca el título sin distinguir mayúsculas y minúsculas. `editorial` recibe
el ID de una editorial, disponible en `GET /api/editoriales/`. El parámetro
`buscar` también se admite por compatibilidad.

En el navegador

Inicia el servidor desde D:\TIENDA-DJANGO\tiendacomics:
*Para ver editoriales: 
http://127.0.0.1:8000/api/editoriales/
O Abre: 
http://127.0.0.1:8000/api/editoriales/ y pega el ID de una editorial.

*Para ver lista de comics disponibles:
http://127.0.0.1:8000/api/comics/
O Abre: 
http://127.0.0.1:8000/api/comics/ y pega el ID del comic

*Prueba la búsqueda: 
http://127.0.0.1:8000/api/comics/?q=batman

*Prueba el filtro y ambos juntos:
http://127.0.0.1:8000/api/comics/?editorial=ID
http://127.0.0.1:8000/api/comics/?q=batman&editorial=ID

Reemplaza ID por el número real. Deberías recibir una lista JSON; si no hay coincidencias, será [].

-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


### Consultas de catálogo con curl desde CMD

Ejecuta cada comando en CMD con el servidor en marcha. Reemplaza `ID` por
el identificador real.

**Listar editoriales**

```cmd
curl -i "http://127.0.0.1:8000/api/editoriales/"
```

**Listar cómics disponibles**

```cmd
curl -i "http://127.0.0.1:8000/api/comics/"
```

**Consultar un cómic por ID**

```cmd
curl -i "http://127.0.0.1:8000/api/comics/ID/"
```

**Buscar cómics por título**

```cmd
curl -i "http://127.0.0.1:8000/api/comics/?q=batman"
```

**Filtrar cómics por editorial**

```cmd
curl -i "http://127.0.0.1:8000/api/comics/?editorial=ID"
```

**Combinar búsqueda por título y filtro por editorial**

```cmd
curl -i "http://127.0.0.1:8000/api/comics/?q=batman&editorial=ID"
```


----------------------------------------------------------------------------------------------------------------------------------------------------------------------------


## API privada de reservas y administración (JWT)

Ejecuta estos comandos desde CMD con el servidor en marcha. Sustituye
`USUARIO` y `CONTRASENA` por las credenciales de la cuenta.

Todas las rutas privadas requieren un JWT en la cabecera
`Authorization: Bearer ACCESS_TOKEN`. Iniciar sesión en la tienda o en el
admin no sustituye este token. Abrir la URL desde la barra del navegador no
envía la cabecera; utiliza `curl`, Postman o Thunder Client. Sin un JWT válido,
o con uno vencido, la respuesta es `401`.

**1. Obtener un access token y un refresh token**

```cmd
curl -i -X POST "http://127.0.0.1:8000/api/token/" -H "Content-Type: application/json" -d "{\"username\":\"USUARIO\",\"password\":\"CONTRASENA\"}"
```

La respuesta contiene `access` y `refresh`. Usa el valor de `access` en las
solicitudes protegidas. El access token vence en 30 minutos.

**2. Ver reservas del usuario:
```cmd
curl -i "http://127.0.0.1:8000/api/reservas/" -H "Authorization: Bearer PEGA_AQUI_EL_ACCESS"
```

**3. Renovar el access token con el refresh token**

```cmd
curl -i -X POST "http://127.0.0.1:8000/api/token/refresh/" -H "Content-Type: application/json" -d "{\"refresh\":\"REFRESH_TOKEN\"}"
```

El refresh token es válido por 1 día. En los siguientes comandos, reemplaza
`ACCESS_TOKEN` por el valor de `access` recibido al obtener o renovar el token.
No escribas los signos `< >`; usa el token real.

| Método y ruta | Acceso | Comportamiento |
| --- | --- | --- |
| `GET /api/reservas/` | Cuenta autenticada | Lista solo las reservas de esa cuenta. |
| `GET /api/reservas/<id>/` | Dueño autenticado | Una reserva ajena o inexistente responde `404`. |
| `POST /api/reservas/` | Cuenta autenticada | Crea una reserva. El usuario, nombre y correo se toman de la cuenta autenticada. |
| `PATCH /api/comics/<id>/` | Solo staff | Modifica `precio`, `stock` o `disponible`. |

**4. Listar las reservas de la cuenta del token**

```cmd
curl -i "http://127.0.0.1:8000/api/reservas/" -H "Authorization: Bearer ACCESS_TOKEN"
```

**5. Consultar una reserva propia por ID numérico**

Reemplaza `ID` por el `id` numérico de la reserva; no uses el código UUID.

```cmd
curl -i "http://127.0.0.1:8000/api/reservas/ID/" -H "Authorization: Bearer ACCESS_TOKEN"
```

**6. Crear una reserva**

Reemplaza `3` por el ID de un cómic disponible y con stock.

```cmd
curl -i -X POST "http://127.0.0.1:8000/api/reservas/" -H "Authorization: Bearer PEGA EL ACCESS_TOKEN" -H "Content-Type: application/json" -d "{\"comic\":3,\"rut_cliente\":\"PEGA AQUÍ EL RUT\",\"cantidad_ejemplares\":1}"
```

**7. Modificar precio, stock o disponibilidad de un cómic (solo staff)**

Reemplaza `ID` por el identificador real del cómic.

```cmd
curl -i -X PATCH "http://127.0.0.1:8000/api/comics/ID/" -H "Authorization: Bearer ACCESS_TOKEN" -H "Content-Type: application/json" -d "{\"precio\":18000,\"stock\":5,\"disponible\":true}"
```

Para modificar cómics, el token debe pertenecer a una cuenta staff.

El cuerpo de `POST /api/reservas/` acepta `comic` (ID), `rut_cliente` y
`cantidad_ejemplares`. Se valida el RUT y la cantidad (de 1 a 3); la reserva
no puede superar el stock ni usar un cómic no disponible. Los errores de
validación responden `400`. Las reservas no se pueden modificar ni eliminar
por la API. El catálogo sigue permitiendo lecturas públicas; las personas sin
permisos de staff reciben `403` al intentar modificar un cómic.

------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------