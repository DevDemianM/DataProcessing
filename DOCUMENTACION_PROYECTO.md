# Documentación completa del proyecto

Este documento explica paso a paso cómo funciona el proyecto, qué hace cada componente y cómo se conecta todo.

## 1. Propósito del proyecto

El proyecto es una aplicación web para monitorear parámetros de café usando:
- Flask como backend.
- Supabase para autenticación y almacenamiento de datos.
- HTML/CSS/Tailwind para la interfaz.
- SweetAlert2 para notificaciones.

El objetivo es que cada usuario guarde sus propios registros y obtenga un análisis automatizado con recomendaciones y riesgos.

## 2. Componentes principales

### 2.1 `app.py`

Este archivo es el corazón del proyecto.

Funciones principales:
- Configura Flask y carga variables de entorno desde `.env`.
- Se conecta a Supabase usando `SUPABASE_URL` y `SUPABASE_ANON_KEY`.
- Gestiona rutas para:
  - `/` → página de login/registro.
  - `/api/auth/register` → registro de usuario.
  - `/api/auth/login` → inicio de sesión.
  - `/logout` → cerrar sesión.
  - `/dashboard` → interfaz principal del usuario.
  - `/api/records` → obtener y crear registros.
  - `/api/records/<record_id>` → editar o eliminar registros.
  - `/api/ai/analyze` → generar análisis de IA sobre los registros.

También contiene utilidades:
- `auth_headers()` construye los encabezados HTTP para Supabase.
- `supabase_request()` hace las llamadas a la REST API de Supabase.
- `current_user()` valida la sesión y obtiene el usuario actual.

### 2.2 `templates/auth.html`

- Interfaz de login y registro.
- Permite al usuario cambiar entre formularios de acceso y alta.
- Conecta con `/api/auth/register` y `/api/auth/login` usando JavaScript.

### 2.3 `templates/dashboard.html`

- Pantalla principal donde el usuario ve sus registros.
- Muestra formulario para crear nuevos datos.
- Incluye botones para editar y borrar cada registro.
- Contiene el panel de "Laboratorio de IA" donde se ejecuta el análisis.

### 2.4 `static/js/app.js`

- Controla la interacción del frontend.
- Captura eventos de formulario y botones.
- Hace llamadas `fetch()` a las rutas de la API.
- Actualiza el DOM con los registros y los resultados del análisis.
- Muestra SweetAlert2 para mensajes de éxito y error.

### 2.5 `static/css/style.css`

- Añade estilos simples a la app.
- Se usa junto a las clases de Tailwind para un diseño moderno.

## 3. Flujo de usuario

### 3.1 Registro e inicio de sesión

1. El usuario abre `http://127.0.0.1:5000/`.
2. Elige registrarse o iniciar sesión.
3. El formulario envía los datos a Supabase.
4. Si el registro o login son correctos, el backend guarda `access_token` y `refresh_token` en la sesión de Flask.
5. Después de autenticarse, la app redirige al usuario a `/dashboard`.

### 3.2 Dashboard y CRUD

1. En `/dashboard`, el frontend pide `/api/records`.
2. El backend consulta Supabase con el `user_id` del usuario autenticado.
3. Se cargan solo los registros del usuario actual.
4. El usuario puede:
   - Añadir un nuevo registro.
   - Eliminar uno existente.
   - Actualizar un registro.
5. Cada acción se envía de nuevo a Supabase usando la REST API.

### 3.3 Análisis de IA

1. Cuando el usuario pulsa "Procesar y Transformar con IA", el frontend llama a `/api/ai/analyze`.
2. El backend obtiene todos los registros del usuario.
3. Agrupa los datos por `nombre_variable`.
4. Calcula estadísticas básicas: promedio, mínimo, máximo.
5. Genera:
   - `summary`: resumen general.
   - `highlights`: puntos clave de cada variable.
   - `risks`: riesgos detectados según condiciones.
   - `recommendations`: acciones sugeridas.
6. El frontend muestra los resultados en el panel de IA.

## 4. Lógica de análisis en detalle

### Agrupación de datos

- Se ordenan los registros del más reciente al más antiguo.
- Para cada variable, se guardan los valores numéricos y los estados observados.

### Estadísticas

Para cada variable se calcula:
- cantidad de mediciones.
- promedio.
- mínimo.
- máximo.

### Detección de riesgos y recomendaciones

Se aplican reglas específicas para variables como:
- `Humedad Ambiente`
- `Temperatura Secado`
- `Temperatura Masa Café`

Por ejemplo:
- Si la humedad media es mayor a 16 → riesgo de hongos.
- Si la temperatura de secado es mayor a 48 → riesgo de sobrecalentamiento.

También se revisa el estado textual más reciente para añadir recomendaciones contextuales.

### Combinación de variables

Si hay datos de `Humedad Ambiente` y `Temperatura Secado`, se generan alertas adicionales según combinaciones como:
- humedad alta + secado lento.
- humedad alta + secado intenso.
- humedad baja + secado intenso.

## 5. Configuración de Supabase

### Variables necesarias en `.env`

- `SUPABASE_URL`: URL de tu proyecto Supabase.
- `SUPABASE_ANON_KEY`: clave pública anon para REST.
- `SECRET_KEY`: clave secreta de Flask para sesiones.

### Estructura de tabla recomendada

La aplicación espera la tabla `registros_datos_cafe` con estos campos:
- `id`: UUID generado automáticamente.
- `user_id`: UUID del usuario que creó el registro.
- `nombre_variable`: texto.
- `valor_numerico`: número.
- `estado_observado`: texto libre.
- `created_at`: timestamp.

## 6. Cómo explicar el proyecto a otra persona

1. "Es una app web que registra parámetros de café y los analiza automáticamente." 
2. "Usa Supabase para autenticar usuarios y guardar datos privados." 
3. "Desde el dashboard se pueden crear, editar y borrar registros." 
4. "Al pulsar el panel de IA, el sistema genera riesgos y recomendaciones basadas en los valores ingresados." 
5. "La lógica principal está en `app.py`, mientras que `templates/` define la vista y `static/js/app.js` gestiona la interacción." 

## 7. Uso recomendado

- Explica la separación de responsabilidades: backend, frontend y base de datos.
- Menciona que el análisis no es un modelo de ML, sino reglas de negocio aplicadas a los registros.
- Destaca que cada usuario ve solo sus registros gracias al token y al `user_id`.

## 8. Resumen rápido

- `app.py`: controla todo el flujo.
- `Supabase`: maneja auth y datos.
- `dashboard.html`: pantalla principal.
- `ai/analyze`: analiza datos y produce recomendaciones.
- `README.md`: instalación rápida.

Con esta documentación tienes toda la explicación lista para entender el proyecto en detalle y comunicarlo claramente.