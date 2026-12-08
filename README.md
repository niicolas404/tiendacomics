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




## API de catálogo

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


Para ver por Curl; con el serser corriendo, ejecuta en cmd:

Lista de editoriales: 
curl -i http://127.0.0.1:8000/api/editoriales/

Lista de comics disponibles: 
curl -i http://127.0.0.1:8000/api/comics/

Comics por ID: 
curl -i http://127.0.0.1:8000/api/comics/ID/

Prueba de busqueda: 
curl -i "http://127.0.0.1:8000/api/comics/?q=batman"

Prueba de filtro y ambos juntos por ID: 
curl -i "http://127.0.0.1:8000/api/comics/?editorial=ID"
curl -i "http://127.0.0.1:8000/api/comics/?q=batman&editorial=ID"
