# Sabores del Valle Banquetería

Plataforma web de catering y banquetería desarrollada con **Django** para la asignatura **Programación Back End (TI3041)** de INACAP.

- **Evaluación Sumativa N° 3:** catálogo público de servicios, cotizador de eventos en sesión (`request.session`) y panel operativo protegido para el personal.
- **Evaluación Sumativa N° 4:** API RESTful con **Django REST Framework**, autenticación **JWT**, grupo de usuarios con permisos limitados y un **front HTML/JavaScript** que consume la API. Ver la sección [API REST y JWT](#api-rest-y-jwt-evaluación-sumativa-n-4).

## Ficha de registro

| Campo | Detalle |
|---|---|
| **Nombre de la Organización o Plataforma** | Sabores del Valle Banquetería |
| **Modelo de Negocio / Giro** | Servicio de catering y banquetería para matrimonios, eventos corporativos y celebraciones |
| **Integrantes del Equipo** | Fernando Chandia Molina |
| **Entidad de Contexto / Agrupación (ORM)** | `TipoMenu` |
| **Entidad Principal Gestionable (ORM)** | `ServicioCatering` |
| **Propósito de la Sesión (request.session)** | Cotizador de evento: selección de servicios por número de invitados, validación de mínimo/máximo por servicio y cálculo de subtotal, 10% de servicio de garzones, IVA 19% y total final |

---

## Tecnologías

- Python 3.12 o superior (desarrollado con Python 3.15)
- Django 6.1.3
- Pillow 13.0.0 (manejo de imágenes)
- python-dotenv 1.2.4 (variables de entorno)
- Django REST Framework 3.18.3 (API REST)
- djangorestframework-simplejwt 5.5.1 (autenticación JWT)
- SQLite (base de datos de desarrollo)
- Bootstrap 5.3 y Bootstrap Icons (por CDN)

---

## Instalación paso a paso

Comandos para **PowerShell en Windows**. En macOS/Linux se indica la alternativa.

**1. Clonar el repositorio**

```powershell
git clone https://github.com/mystl-e/sabores-del-valle.git
cd sabores-del-valle
```

**2. Crear y activar el entorno virtual**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> macOS/Linux: `python3 -m venv .venv` y `source .venv/bin/activate`
> Si PowerShell bloquea la activación: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**3. Instalar dependencias**

```powershell
python -m pip install -r requirements.txt
```

**4. Configurar variables de entorno**

```powershell
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copiar la clave generada en `SECRET_KEY` dentro del archivo `.env`.

> macOS/Linux: `cp .env.example .env`

**5. Aplicar migraciones y cargar datos iniciales**

```powershell
python manage.py migrate
python manage.py poblar_datos
```

El comando `poblar_datos` carga 5 tipos de menú, 10 servicios de catering, 3 usuarios de prueba y el grupo **Coordinadores de eventos** con permisos limitados. Es idempotente: se puede ejecutar varias veces sin duplicar registros. Con `python manage.py poblar_datos --reset` se borra y recarga el catálogo.

**6. Ejecutar el servidor**

```powershell
python manage.py runserver
```

Abrir http://127.0.0.1:8000/

---

## Credenciales de prueba

| Usuario | Contraseña | Tipo | Acceso |
|---|---|---|---|
| `admin` | `Admin.2026` | Superusuario (rol Administrador) | Todo el sitio, Gestión y Django Admin |
| `coordinador` | `Coord.2026` | Staff **sin** superusuario, grupo **Coordinadores de eventos** | Gestión y Django Admin: puede ver, crear y editar tipos de menú y servicios, pero **no eliminar** |
| `cliente` | `Cliente.2026` | Usuario estándar (rol Cliente) | Catálogo, cotizador y confirmación de solicitudes |

---

## Rutas principales

| Ruta | Descripción | Acceso |
|---|---|---|
| `/` | Catálogo público con búsqueda, filtro, orden y paginación | Público |
| `/servicio/<slug>/` | Ficha de detalle del servicio | Público |
| `/cotizacion/` | Cotizador de evento (colección en sesión) | Público |
| `/cotizacion/comprobante/` | Comprobante de la última solicitud | Usuario autenticado |
| `/cuentas/registro/` · `/cuentas/login/` · `/cuentas/perfil/` | Registro, inicio de sesión y perfil | Público / autenticado |
| `/gestion/` | Backoffice: listado, crear, editar, baja lógica y reactivar | Solo staff |
| `/admin/` | Django Admin personalizado (es-ES, con bienvenida propia) | Solo staff |
| `/api/` | API REST (raíz navegable de Django REST Framework) | Ver sección API |
| `/api/token/` · `/api/token/refresh/` | Obtención y renovación de tokens JWT | Público (requiere credenciales) |
| `/front/` | Front HTML/JS que consume la API con JWT | Público (login JWT dentro de la página) |

---

### Autenticación JWT

1. Obtener el token:

```powershell
$r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/token/ -ContentType 'application/json' -Body '{"username":"admin","password":"Admin.2026"}'
$h = @{ Authorization = "Bearer $($r.access)" }
```

2. Consumir la API con el header `Authorization: Bearer <access>`:

```powershell
(Invoke-RestMethod -Uri http://127.0.0.1:8000/api/servicios/ -Headers $h) | Select-Object id, codigo, nombre -First 3
```

- El `access` token dura **30 minutos** y el `refresh` **1 día** (`SIMPLE_JWT` en `config/settings.py`).
- Por indicación de la pauta (punto 4.2), las vistas de servicios **no** llevan aún el decorador de permisos. En `catering/api_views.py`, debajo de `@api_view`, quedan dos líneas comentadas para activarlo durante la revisión:

```python
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])                            # solo autenticación
# @permission_classes([IsAuthenticated, PermisoServicioCatering])   # autenticación + permisos del grupo
def servicio_lista(request):
```

Con el decorador activo, una solicitud sin token responde **401 Unauthorized**:

```powershell
curl.exe -i http://127.0.0.1:8000/api/servicios/
```

### Restricción por grupo en la API

`catering/permissions.py` define `PermisoServicioCatering`, que traduce cada verbo HTTP al permiso de Django correspondiente (`POST` → `add`, `PUT`/`PATCH` → `change`, `DELETE` → `delete`). Con `@permission_classes([IsAuthenticated, PermisoServicioCatering])`:

| Usuario | GET | POST | PUT / PATCH | DELETE |
|---|---|---|---|---|
| Sin token | 401 | 401 | 401 | 401 |
| `cliente` (sin grupo) | 200 | 403 | 403 | 403 |
| `coordinador` (Coordinadores de eventos) | 200 | 201 | 200 | **403** |
| `admin` (superusuario) | 200 | 201 | 200 | 204 |

### Pruebas con Postman

Importar `docs/postman/SaboresDelValle_API.postman_collection.json` (Postman → **Import**). La colección:

- Usa la variable `{{baseUrl}}` = `http://127.0.0.1:8000`.
- **"1. Token (admin)"** guarda automáticamente el token en `{{access}}`; los demás requests lo envían como `Bearer {{access}}`. "1b. Token (coordinador)" permite probar la restricción del grupo.
- **"GET tipos de menú"** guarda un id válido en `{{tipoMenuId}}` y **"POST crear servicio"** guarda el id creado en `{{servicioId}}`, que usan `GET detalle`, `PUT`, `PATCH` y `DELETE`.
- La carpeta **"Pruebas de seguridad"** incluye una solicitud sin token (401 con el decorador activo) y una con datos inválidos (400).

Orden sugerido: Token (admin) → GET tipos de menú → GET listar → POST crear → GET detalle → PUT → PATCH → DELETE.

### Interfaz web de Django REST Framework

Con el servidor corriendo, http://127.0.0.1:8000/api/servicios/ muestra la API navegable de DRF, que permite probar GET, POST, PUT, PATCH y DELETE desde el navegador (botón **Log in** arriba a la derecha para autenticarse con la sesión de Django).

### Front que consume la API

http://127.0.0.1:8000/front/ es una página HTML + JavaScript independiente de las plantillas del sitio:

1. Inicia sesión con `POST /api/token/` y guarda los tokens en `sessionStorage`.
2. Lista los servicios con `GET /api/servicios/` enviando `Authorization: Bearer <access>`.
3. Crea servicios con `POST /api/servicios/` (muestra los errores 400 del serializador).
4. Elimina con `DELETE /api/servicios/<id>/` previa confirmación.
5. Si el `access` vence (401), lo renueva con `POST /api/token/refresh/` y reintenta.
6. Muestra un registro de cada petición con su código HTTP.

---

## Bitácora de uso de Inteligencia Artificial

Durante el desarrollo se utilizó **Claude (Anthropic)** como asistente técnico. Todas las respuestas fueron revisadas, probadas en el proyecto y adaptadas a los requerimientos del negocio.

### Caso 1 — Arquitectura del modelo ORM

**Prompt:**
> Necesito modelar en Django un catálogo de servicios de catering agrupados por tipo de menú. La pauta exige ForeignKey con PROTECT, un código único o slug, al menos un valor numérico con MinValueValidator, un estado con choices, un ImageField y baja lógica. ¿Cómo estructuro los modelos?

**Respuesta técnica de la IA:**
Propuso dos modelos: `TipoMenu` como entidad de contexto y `ServicioCatering` como entidad principal. La relación usa `ForeignKey(on_delete=models.PROTECT, related_name='servicios')`, el estado usa `TextChoices`, el slug se genera en `save()` con `slugify` y la vigencia se maneja con un booleano `activo`. También sugirió un `clean()` a nivel de modelo para validar reglas entre campos.

**Adaptación aplicada:**
Se definieron `minimo_invitados` y `maximo_invitados` como los "cupos" del negocio, porque luego los usa el cotizador en sesión para validar cada servicio. El slug se genera combinando código y nombre (`cat-003-asado-campestre`), lo que garantiza unicidad porque el código es único. Se comprobó en el admin que `PROTECT` impide borrar un tipo de menú con servicios asociados.

### Caso 2 — Optimización de consultas y búsqueda insensible a tildes

**Prompt:**
> La búsqueda del catálogo con `Q(nombre__icontains=q)` encuentra "cóctel" pero no "coctel" ni "CÓCTEL". Uso SQLite. ¿Cómo hago una búsqueda que ignore tildes y mayúsculas sin cambiar de motor de base de datos? ¿Y cómo evito consultas repetidas al mostrar el tipo de menú de cada servicio?

**Respuesta técnica de la IA:**
Explicó que SQLite compara texto literal y no trata "o" y "ó" como iguales. Propuso un campo oculto `texto_busqueda` que guarda código, nombre, descripción e incluye **normalizados** (sin tildes y en minúsculas con `unicodedata`), llenado automáticamente en `save()`, y agregar `Q(texto_busqueda__contains=normalizar(q))` a la búsqueda. Para el problema N+1 recomendó `select_related('tipo_menu')` en el catálogo, la gestión y el cotizador, `list_select_related` en el admin y `annotate(Count('servicios'))` para contar servicios por tipo de menú en una sola consulta.

**Adaptación aplicada:**
Se mantuvieron las condiciones `Q` originales por nombre, código y descripción, y se agregó la búsqueda normalizada como una condición más. Al probar, `poblar_datos` no llenaba el nuevo campo: `update_or_create` guarda solo los campos indicados (`update_fields`). Se corrigió `save()` para incluir `texto_busqueda` y `slug` en `update_fields`. Esta misma revisión permitió detectar y reparar un registro creado con el slug vacío, que provocaba un error `NoReverseMatch` en el catálogo.

### Caso 3 — Seguridad: control de acceso, CSRF y sesión

**Prompt:**
> ¿Cómo protejo las vistas del CRUD para que solo el personal pueda usarlas, usando @login_required y @user_passes_test? Además, en el cotizador en sesión, ¿qué datos debo guardar para que un usuario no pueda manipular los precios?

**Respuesta técnica de la IA:**
Recomendó combinar `@login_required` con `@user_passes_test` y una función `es_staff`. Si el usuario está autenticado pero no es staff, lanza `PermissionDenied` (error 403) en lugar de redirigirlo al login en bucle. Sugirió que las acciones que modifican datos (baja lógica, reactivar, logout, operaciones del cotizador) acepten solo POST con `{% csrf_token %}` usando `@require_POST`. Para la sesión, propuso guardar solo `{id_servicio: {'invitados': N}}` y calcular precios y totales siempre desde la base de datos, marcando `session.modified = True` al cambiar el diccionario.

**Adaptación aplicada:**
Se creó una página `403.html` con la identidad del sitio. La confirmación de la cotización exige sesión iniciada, y la cotización de un visitante anónimo se conserva al hacer login. Se agregó `quitar_no_disponibles()` para que un servicio dado de baja mientras estaba en la cotización se elimine automáticamente con un aviso. Se verificó que un POST sin token CSRF es rechazado (403), que un cliente no puede entrar a `/gestion/` y que un anónimo es redirigido al login.

### Reflexión sobre el uso ético de la IA
La IA se usó como apoyo para diseñar y depurar, no como reemplazo del análisis propio. Cada propuesta se ejecutó y probó en el proyecto. Los errores detectados en las pruebas, como el campo de búsqueda vacío o el slug faltante, se analizaron y corrigieron entendiendo su causa antes de aplicar el cambio.

---

## Estructura del proyecto

```
sabores-del-valle/
├── catering/                  # Catálogo, CRUD y cotizador
│   ├── management/commands/poblar_datos.py
│   ├── templatetags/formato.py          # filtros |clp y |color_estado
│   ├── admin.py
│   ├── api_urls.py                      # rutas de la API y de JWT
│   ├── api_views.py                     # vistas @api_view (CRUD en JSON)
│   ├── context_processors.py            # contador de la cotización
│   ├── cotizacion.py                    # lógica de la colección en sesión
│   ├── forms.py                         # ServicioCateringForm
│   ├── mixins.py                        # BootstrapFormMixin
│   ├── models.py                        # TipoMenu y ServicioCatering
│   ├── permissions.py                   # PermisoServicioCatering (restricción por grupo)
│   ├── serializers.py                   # serializadores DRF
│   ├── utils.py                         # normalizar()
│   ├── views.py                         # catálogo y detalle
│   ├── views_cotizacion.py
│   └── views_gestion.py                 # backoffice protegido
├── usuarios/                  # Registro, login y perfil
│   ├── admin.py · forms.py · models.py · validators.py · views.py · urls.py
├── config/                    # settings.py y urls.py del proyecto
├── templates/                 # base.html, 403.html y plantillas por app
│   ├── admin/                           # bienvenida personalizada del admin
│   └── front/index.html                 # front que consume la API con JWT
├── docs/postman/                        # colección de Postman de la API
├── static/css/estilos.css
├── media/                     # imágenes subidas (no se versiona)
├── .env.example
├── requirements.txt
└── manage.py
```
