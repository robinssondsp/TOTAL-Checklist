# Despliegue de TOTAL Checklist: Render + Aiven

## Antes de activar el despliegue
- Se requiere una base **total_checklist** separada dentro del servicio Aiven existente.
- Crear el usuario `checklist_app` y darle permisos para crear y modificar tablas en **total_checklist**. No ejecutar migraciones en `defaultdb`.
- Nunca subir a GitHub la contraseña PostgreSQL, el `DATABASE_URL` real ni la clave de Django.
- Cambiar la clave Django antigua porque se incluyó en el historial del repositorio público.
- Usar una sola instancia web al emplear `start.sh` para ejecutar migraciones.

## Render (Web Service: total-checklist)
Repositorio: `robinssondsp/TOTAL-Checklist` rama `main`. Root Directory: vacío.

Build Command:
```sh
bash build.sh
```

Start Command (CAMBIAR EL COMANDO ACTUAL):
```sh
bash start.sh
```

Variables en **Environment**:
- `DJANGO_SECRET_KEY`: clave aleatoria nueva y privada.
- `DJANGO_DEBUG`: `False`.
- `DJANGO_ALLOWED_HOSTS`: `total-checklist.onrender.com`.
- `CSRF_TRUSTED_ORIGINS`: `https://total-checklist.onrender.com`.
- `DATABASE_URL`: PostgreSQL URI de Aiven usando el usuario `checklist_app` y la base `total_checklist`. Debe incluir `sslmode=require` como mínimo.
- Opcional, **recomendado para verificar certificados**: descargar CA de Aiven y configurar `DATABASE_SSLROOTCERT` con la ruta de un archivo de certificado disponible dentro de Render (por ejemplo como Secret File). Si se establece, Django exigirá `sslmode=verify-full`.

NO colocar usuarios de la tienda como KEY de las variables. No hay que crear otra base PostgreSQL en Render.

**Importante:** el Build Command prepara código y estáticos; el Start Command ejecuta migraciones, crea las 17 definiciones de tareas y arranca Gunicorn. No crea una cuenta de usuario ni borra registros existentes.

## Primer usuario de Django
Si la base `total_checklist` es nueva, debes crear una cuenta de Django en ella (los usuarios del SQLite local no se transfieren automáticamente). Realiza `python manage.py createsuperuser` desde una terminal segura que tenga las variables de conexión a Aiven. No publiques contraseñas ni credenciales en el código.

## Validación
En el entorno de desarrollo con `DJANGO_DEBUG=True` y `DJANGO_SECRET_KEY`:
```sh
python manage.py check
python manage.py test checklist.tests
```

En Render, verificar logs, que `migrate` y `seed_tasks` finalizan bien, que el servidor inicia y que el inicio de sesión y el marcado de tareas persisten tras actualizar el navegador.

El servicio web de Render es accesible públicamente por URL: las vistas de checklist requieren autenticación, pero eso no equivale a restringir el acceso de red.
