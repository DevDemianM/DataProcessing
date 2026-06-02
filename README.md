# Monitoreo Café IA

Aplicación web de monitoreo de parámetros de café con Flask y Supabase.

## Qué hace
- Autenticación de usuarios con Supabase Auth.
- Registro, edición y eliminación de datos propios en un dashboard.
- Análisis automatizado tipo "Laboratorio de IA" con riesgos y recomendaciones.

## Requisitos
- Python 3.11+ instalado.
- Proyecto Supabase con Auth y una tabla `registros_datos_cafe`.
- Variables de entorno en `.env`:
  - `SUPABASE_URL`
  - `SUPABASE_ANON_KEY`
  - `SECRET_KEY`

## Instalación
1. Crear un entorno virtual: `python -m venv .venv`
2. Activarlo:
   - Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
   - Windows CMD: `.\.venv\Scripts\activate.bat`
3. Instalar dependencias:
   - `pip install -r requirements.txt`

## Ejecutar
- `python app.py`
- Abrir `http://127.0.0.1:5000/`

## Supabase
### Tabla recomendada
```sql
create table if not exists public.registros_datos_cafe (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  nombre_variable text not null,
  valor_numerico numeric not null,
  estado_observado text,
  created_at timestamp with time zone default now()
);
```

### Seguridad
- La app usa RLS implícito mediante `user_id` en las consultas.
- Cada petición protege el token del usuario en la sesión de Flask.

## Estructura principal
- `app.py`: backend Flask, autenticación y lógica de IA.
- `templates/auth.html`: login/registro.
- `templates/dashboard.html`: dashboard y panel IA.
- `static/js/app.js`: llamadas AJAX y comportamiento de UI.
- `static/css/style.css`: estilos adicionales.
