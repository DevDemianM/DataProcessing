import logging
import os  # acceder a variables de entorno
from pathlib import Path  # obtener ruta base del proyecto
from urllib.parse import urlencode  # construir query strings para Supabase

import requests  # realizar llamadas HTTP a Supabase
from dotenv import load_dotenv  # cargar .env local
from flask import Flask, jsonify, redirect, render_template, request, session, url_for  # funciones de Flask

# cargar variables de entorno desde el .env en la carpeta del proyecto
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / '.env')

app = Flask(__name__)  # instancia de la app Flask
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')  # clave para sesiones
SUPABASE_URL = (os.getenv('SUPABASE_URL', '') or '').strip().rstrip('/')  # URL del proyecto Supabase
SUPABASE_ANON_KEY = (os.getenv('SUPABASE_ANON_KEY', '') or '').strip()  # clave pública anon


def auth_headers(token: str | None = None) -> dict:  # construir headers para llamadas a Supabase
    headers = {
        'apikey': SUPABASE_ANON_KEY,  # api key necesaria
        'Content-Type': 'application/json',  # indicar JSON
    }
    if token:
        headers['Authorization'] = f'Bearer {token}'  # añadir token si existe
    return headers


def supabase_request(path: str, method: str = 'GET', data=None, token: str | None = None):
    """Enviar una petición a la REST API de Supabase y devolver el objeto Response.
    Retorna None si faltan credenciales o hay error de conexión.
    """
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        return None  # sin configuración, no hacemos la petición

    url = f"{SUPABASE_URL}{path}"  # construir URL completa
    try:
        headers = auth_headers(token)  # preparar headers
        if method.upper() in ('POST', 'PATCH'):
            headers['Prefer'] = 'return=representation'  # pedir representación en mutaciones

        response = requests.request(method=method, url=url, headers=headers, json=data, timeout=25)
        if not response.ok:
            logging.warning('Supabase %s %s => %s %s', method, url, response.status_code, response.text)
        return response
    except requests.RequestException as exc:
        logging.error('Supabase request failed %s %s: %s', method, url, exc)
        return None  # problema de red o timeout


def current_user():
    token = session.get('access_token')  # token guardado en sesión
    if not token:
        return None  # no autenticado

    response = supabase_request('/auth/v1/user', token=token)  # pedir datos del usuario a Supabase
    if response is None or not response.ok:
        return None
    return response.json()  # devolver objeto JSON del usuario


@app.get('/')
def index():
    return render_template('auth.html')  # página de login/registro


@app.post('/api/auth/register')
def api_register():
    payload = request.get_json(silent=True) or {}  # leer JSON del body
    email = (payload.get('email') or '').strip().lower()  # normalizar email
    password = (payload.get('password') or '').strip()  # obtener contraseña

    if not email or not password:
        return jsonify({'ok': False, 'message': 'Email y contraseña son obligatorios.'}), 400

    # solicitar signup a Supabase
    response = requests.post(
        f"{SUPABASE_URL}/auth/v1/signup",
        headers={'apikey': SUPABASE_ANON_KEY, 'Content-Type': 'application/json'},
        json={'email': email, 'password': password},
        timeout=25,
    )

    if not response.ok:
        return jsonify({'ok': False, 'message': response.text}), response.status_code

    data = response.json()
    # si Supabase requiere confirmación por email, no habrá session en la respuesta
    if data.get('user') is None and data.get('session') is None:
        return jsonify({'ok': True, 'message': 'Registro creado. Confirma tu correo si es necesario.', 'user': None})

    # guardar tokens y user en sesión
    session['access_token'] = data.get('access_token')
    session['refresh_token'] = data.get('refresh_token')
    session['user'] = data.get('user')
    return jsonify({'ok': True, 'message': 'Registro completado. Ya puedes entrar.', 'user': data.get('user')})


@app.post('/api/auth/login')
def api_login():
    payload = request.get_json(silent=True) or {}
    email = (payload.get('email') or '').strip().lower()
    password = (payload.get('password') or '').strip()

    if not email or not password:
        return jsonify({'ok': False, 'message': 'Email y contraseña son obligatorios.'}), 400

    # solicitar token a Supabase
    response = requests.post(
        f"{SUPABASE_URL}/auth/v1/token?grant_type=password",
        headers={'apikey': SUPABASE_ANON_KEY, 'Content-Type': 'application/json', 'Authorization': f'Bearer {SUPABASE_ANON_KEY}'},
        json={'email': email, 'password': password},
        timeout=25,
    )

    if not response.ok:
        return jsonify({'ok': False, 'message': 'Credenciales inválidas o usuario no activo.'}), response.status_code

    data = response.json()
    session['access_token'] = data.get('access_token')
    session['refresh_token'] = data.get('refresh_token')

    # obtener datos del usuario y guardarlos en sesión
    user_response = supabase_request('/auth/v1/user', token=data.get('access_token'))
    if user_response and user_response.ok:
        session['user'] = user_response.json()

    return jsonify({'ok': True, 'message': 'Inicio de sesión exitoso.', 'user': session.get('user')})


@app.get('/logout')
def logout():
    session.clear()  # limpiar sesión
    return redirect(url_for('index'))


@app.get('/dashboard')
def dashboard():
    user = current_user()
    if not user:
        return redirect(url_for('index'))
    return render_template('dashboard.html', user=user)  # mostrar dashboard


@app.route('/api/records', methods=['GET', 'POST'])
def records():
    """GET: devolver registros del usuario; POST: crear nuevo registro."""
    try:
        user = current_user()
        if not user:
            return jsonify({'ok': False, 'message': 'No autorizado.'}), 401

        token = session.get('access_token')
        if request.method == 'GET':
            query = {'select': '*', 'user_id': f"eq.{user['id']}", 'order': 'created_at.desc'}
            response = supabase_request(f"/rest/v1/registros_datos_cafe?{urlencode(query)}", token=token)
            if not response or not response.ok:
                return jsonify({'ok': False, 'message': 'No se pudieron cargar los registros.'}), 500
            return jsonify({'ok': True, 'records': response.json()})

        # crear registro
        payload = request.get_json(silent=True) or {}
        nombre_variable = (payload.get('nombre_variable') or '').strip()
        estado_observado = (payload.get('estado_observado') or '').strip()
        try:
            valor_numerico = float(payload.get('valor_numerico'))
        except (TypeError, ValueError):
            return jsonify({'ok': False, 'message': 'Valor numérico inválido. Usa un número válido.'}), 400

        if not nombre_variable or not estado_observado:
            return jsonify({'ok': False, 'message': 'Todos los campos del registro son obligatorios.'}), 400

        body = {'user_id': user['id'], 'nombre_variable': nombre_variable, 'valor_numerico': valor_numerico, 'estado_observado': estado_observado}
        response = supabase_request('/rest/v1/registros_datos_cafe', method='POST', data=body, token=token)
        if not response:
            return jsonify({'ok': False, 'message': 'Error de conexión con Supabase.'}), 500
        if not response.ok:
            return jsonify({'ok': False, 'message': f'No se pudo guardar el registro: {response.status_code} {response.text}'}), response.status_code
        resp_json = response.json()
        return jsonify({'ok': True, 'record': resp_json[0] if isinstance(resp_json, list) else resp_json})
    except Exception as e:
        # devolver mensaje conciso sin traza larga
        return jsonify({'ok': False, 'message': str(e)}), 500


@app.route('/api/records/<record_id>', methods=['DELETE', 'PATCH'])
def record_detail(record_id):
    """Eliminar o actualizar un registro por id."""
    try:
        user = current_user()
        if not user:
            return jsonify({'ok': False, 'message': 'No autorizado.'}), 401

        token = session.get('access_token')
        query = {'id': f'eq.{record_id}'}

        if request.method == 'DELETE':
            response = supabase_request(f"/rest/v1/registros_datos_cafe?{urlencode(query)}", method='DELETE', token=token)
            if not response:
                return jsonify({'ok': False, 'message': 'Error de conexión con Supabase.'}), 500
            if not response.ok:
                return jsonify({'ok': False, 'message': f'No se pudo eliminar el registro: {response.status_code} {response.text}'}), response.status_code
            return jsonify({'ok': True, 'message': 'Registro eliminado.'})

        payload = request.get_json(silent=True) or {}
        response = supabase_request(f"/rest/v1/registros_datos_cafe?{urlencode(query)}", method='PATCH', data=payload, token=token)
        if not response:
            return jsonify({'ok': False, 'message': 'Error de conexión con Supabase.'}), 500
        if not response.ok:
            return jsonify({'ok': False, 'message': f'No se pudo actualizar el registro: {response.status_code} {response.text}'}), response.status_code
        resp_json = response.json()
        return jsonify({'ok': True, 'message': 'Registro actualizado.', 'record': resp_json[0] if isinstance(resp_json, list) else resp_json})
    except Exception as e:
        return jsonify({'ok': False, 'message': str(e)}), 500


@app.post('/api/ai/analyze')
def ai_analyze():
    """Leer registros y generar un análisis avanzado por variable y riesgos."""
    try:
        user = current_user()
        if not user:
            return jsonify({'ok': False, 'message': 'No autorizado.'}), 401

        token = session.get('access_token')
        query = {'select': '*', 'user_id': f"eq.{user['id']}", 'order': 'created_at.desc'}
        response = supabase_request(f"/rest/v1/registros_datos_cafe?{urlencode(query)}", token=token)
        if not response:
            return jsonify({'ok': False, 'message': 'Error de conexión con Supabase.'}), 500
        if not response.ok:
            return jsonify({'ok': False, 'message': f'No fue posible analizar los datos: {response.status_code} {response.text}'}), response.status_code

        records = response.json()
        if not records:
            return jsonify({'ok': False, 'message': 'No hay registros para analizar.', 'summary': 'No se detectaron datos.', 'highlights': [], 'recommendations': [], 'risks': []}), 200

        grouped = {}
        for item in records:
            name = (item.get('nombre_variable') or 'Sin variable').strip()
            value = item.get('valor_numerico')
            state = (item.get('estado_observado') or '').strip()
            if name not in grouped:
                grouped[name] = {'values': [], 'states': [], 'last': None}
            try:
                value_float = float(value)
                grouped[name]['values'].append(value_float)
            except (TypeError, ValueError):
                value_float = None
            if state:
                grouped[name]['states'].append(state)
            grouped[name]['last'] = item

        def stats(values):
            if not values:
                return {'count': 0, 'avg': 0, 'min': 0, 'max': 0}
            return {
                'count': len(values),
                'avg': round(sum(values) / len(values), 2),
                'min': round(min(values), 2),
                'max': round(max(values), 2),
            }

        summary = []
        highlights = []
        recommendations = []
        risks = []

        for name, info in grouped.items():
            metric = stats(info['values'])
            last = info['last']
            last_val = last and last.get('valor_numerico')
            last_state = last and last.get('estado_observado', '').strip()
            trend_text = ''
            if metric['count'] >= 3:
                first_value = info['values'][-1]
                last_value = info['values'][0]
                diff = round(last_value - first_value, 2)
                if abs(diff) >= max(1, metric['avg'] * 0.05):
                    trend_text = 'tendencia ascendente' if diff > 0 else 'tendencia descendente'

            label = f'{name}: promedio {metric["avg"]} (mín {metric["min"]}, máx {metric["max"]}).'
            details = [label]

            if name == 'Humedad Ambiente':
                if metric['avg'] > 16:
                    risks.append('Humedad muy alta: riesgo extremo de hongos y fermentación anómala.')
                    recommendations.append('Reducir la humedad ambiente con ventilación intensa y evitar acumulación de vapor.')
                elif metric['avg'] > 12:
                    risks.append('Humedad alta: riesgo de hongos y deterioro de calidad.')
                    recommendations.append('Mejorar la circulación de aire y revisar el secado inmediato.')
                elif metric['avg'] < 8:
                    risks.append('Humedad baja: posible sobresecado y pérdida de aroma.')
                    recommendations.append('Aumentar ligeramente la humedad para preservar la calidad del grano.')
                else:
                    details.append('Humedad dentro del rango recomendado.')
            elif name == 'Temperatura Secado':
                if metric['avg'] > 48:
                    risks.append('Temperatura de secado muy alta: riesgo de sobrecalentamiento y pérdida de peso de grano.')
                    recommendations.append('Reducir la temperatura de secado y acortar el tiempo de exposición.')
                elif metric['avg'] > 42:
                    risks.append('Temperatura alta: riesgo de sobresecado y estrés térmico del grano.')
                    recommendations.append('Ajustar la calefacción y controlar tiempos de secado.')
                elif metric['avg'] < 30:
                    risks.append('Temperatura de secado baja: secado lento y riesgo de moho.')
                    recommendations.append('Incrementar la temperatura para mantener un secado efectivo.')
                else:
                    details.append('Temperatura de secado en rango seguro.')
            elif name == 'Temperatura Masa Café':
                if metric['avg'] > 45:
                    risks.append('Temperatura de la masa demasiado alta: daño interno al grano.')
                    recommendations.append('Disminuir calor y controlar la transferencia térmica durante el secado.')
                elif metric['avg'] < 20:
                    risks.append('Temperatura de masa baja: secado posiblemente insuficiente.')
                    recommendations.append('Aumentar temperatura de manera controlada para acelerar el secado.')
                else:
                    details.append('Temperatura interna de la masa estable dentro de parámetros aceptables.')
            else:
                details.append('Variable registrada; requiere más datos para generar riesgo específico.')

            if last_state:
                lower_state = last_state.lower()
                state_note = f'Último estado observado: "{last_state}".'
                details.append(state_note)
                if 'seco' in lower_state and 'alto' in lower_state:
                    recommendations.append('Verifica condiciones de secado y controla que no haya sobresecado grave.')
                if 'húmedo' in lower_state or 'humedo' in lower_state or 'moho' in lower_state:
                    recommendations.append('Actúa rápido con ventilación y revisión de condiciones de humedad.')
                if 'riesgo' in lower_state:
                    risks.append(f'Advertencia de estado: {last_state}.')

            if trend_text:
                details.append(f'Se observa {trend_text}.')

            highlights.append(' '.join(details))

        if 'Humedad Ambiente' in grouped and 'Temperatura Secado' in grouped:
            hum = stats(grouped['Humedad Ambiente']['values'])['avg']
            sec = stats(grouped['Temperatura Secado']['values'])['avg']
            if hum > 12 and sec < 32:
                risks.append('Humedad alta con secado lento: riesgo alto de hongos y fermentación irregular.')
                recommendations.append('Aumentar flujo de aire y ajustar el proceso de secado para acelerar la pérdida de humedad.')
            elif hum > 12 and sec > 45:
                risks.append('Humedad alta con secado intenso: riesgo simultáneo de hongos y sobresecado.')
                recommendations.append('Prioriza estabilizar humedad antes de elevar más la temperatura.')
            elif hum < 8 and sec > 45:
                risks.append('Humedad baja con secado intenso: riesgo de grano excesivamente seco y pérdida de cuerpo.')
                recommendations.append('Reducir temperatura o acortar los tiempos de secado.')
            elif 8 <= hum <= 12 and 30 <= sec <= 45:
                highlights.append('Combinación estable: buenos parámetros de humedad y temperatura.')

        if not risks:
            highlights.append('No se identificaron riesgos críticos en los datos actuales.')
            summary_text = 'Análisis completo: condiciones estabilizadas, mantén el monitoreo continúa.'
        else:
            summary_text = f'Análisis completo: se identificaron {len(risks)} riesgos clave. Prioriza las recomendaciones listadas.'

        unique_recommendations = []
        for rec in recommendations:
            if rec not in unique_recommendations:
                unique_recommendations.append(rec)

        return jsonify({
            'ok': True,
            'summary': summary_text,
            'highlights': highlights,
            'recommendations': unique_recommendations,
            'risks': risks,
        })
    except Exception as e:
        return jsonify({'ok': False, 'message': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)
