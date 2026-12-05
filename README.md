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
