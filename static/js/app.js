const tabButtons = document.querySelectorAll('.tab-btn');
const tabDashboard = document.getElementById('tab-dashboard');
const tabIA = document.getElementById('tab-ia');

function showTab(name) {
    if (!tabDashboard || !tabIA) return;
    tabDashboard.classList.toggle('hidden', name !== 'dashboard');
    tabIA.classList.toggle('hidden', name !== 'ia');

    tabButtons.forEach((button) => {
        const active = button.dataset.tab === name;
        button.classList.toggle('bg-cyan-400', active);
        button.classList.toggle('text-slate-950', active);
        button.classList.toggle('border-slate-700', !active);
        button.classList.toggle('bg-slate-800', !active);
        button.classList.toggle('text-slate-100', !active);
    });
}

if (tabButtons.length) {
    tabButtons.forEach((button) => {
        button.addEventListener('click', () => showTab(button.dataset.tab));
    });
    showTab('dashboard');
}

function toast(message, icon = 'info') {
    Swal.fire({
        icon,
        title: message,
        toast: true,
        position: 'top-end',
        showConfirmButton: false,
        timer: 2200,
        timerProgressBar: true,
    });
}

async function api(path, options = {}) {
    const response = await fetch(path, {
        headers: {
            'Content-Type': 'application/json',
            ...(options.headers || {}),
        },
        ...options,
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.message || 'Error inesperado');
    }
    return data;
}

async function loadRecords() {
    const body = document.getElementById('records-body');
    if (!body) return;

    try {
        const data = await api('/api/records');
        body.innerHTML = '';

        if (!data.records || !data.records.length) {
            body.innerHTML = '<tr><td colspan="4" class="px-3 py-4 text-slate-400">Sin registros todavía.</td></tr>';
            return;
        }

        data.records.forEach((record) => {
            const row = document.createElement('tr');
            row.innerHTML = `
        <td class="px-3 py-3">${record.nombre_variable || ''}</td>
        <td class="px-3 py-3">${record.valor_numerico ?? ''}</td>
        <td class="px-3 py-3">${record.estado_observado || ''}</td>
        <td class="px-3 py-3 flex gap-2">
          <button data-action="edit" data-id="${record.id}" class="rounded-xl border border-amber-400/50 bg-amber-400/10 px-3 py-1 text-amber-100">Editar</button>
          <button data-action="delete" data-id="${record.id}" class="rounded-xl border border-rose-400/50 bg-rose-400/10 px-3 py-1 text-rose-100">Eliminar</button>
        </td>`;
            body.appendChild(row);
        });
    } catch (error) {
        toast(error.message, 'error');
    }
}

function attachRecordHandlers() {
    document.getElementById('records-body')?.addEventListener('click', async (event) => {
        const target = event.target.closest('button');
        if (!target) return;

        const recordId = target.dataset.id;
        if (target.dataset.action === 'delete') {
            const result = await Swal.fire({
                title: '¿Eliminar este registro?',
                icon: 'warning',
                showCancelButton: true,
                confirmButtonText: 'Sí, eliminar',
                cancelButtonText: 'Cancelar',
            });
            if (!result.isConfirmed) return;

            try {
                await api(`/api/records/${recordId}`, { method: 'DELETE' });
                toast('Registro eliminado correctamente.', 'success');
                loadRecords();
            } catch (error) {
                toast(error.message, 'error');
            }
        }

        if (target.dataset.action === 'edit') {
            const record = (await api('/api/records')).records.find((item) => item.id === recordId);
            if (!record) return;
            document.getElementById('nombre_variable').value = record.nombre_variable || '';
            document.getElementById('valor_numerico').value = record.valor_numerico ?? '';
            document.getElementById('estado_observado').value = record.estado_observado || '';
            toast('Edita los campos y guarda para actualizar.', 'info');
            window.currentRecordId = recordId;
        }
    });
}

const recordForm = document.getElementById('record-form');
if (recordForm) {
    recordForm.addEventListener('submit', async (event) => {
        event.preventDefault();

        const payload = {
            nombre_variable: document.getElementById('nombre_variable').value,
            valor_numerico: Number(document.getElementById('valor_numerico').value),
            estado_observado: document.getElementById('estado_observado').value,
        };

        try {
            if (window.currentRecordId) {
                await api(`/api/records/${window.currentRecordId}`, { method: 'PATCH', body: JSON.stringify(payload) });
                toast('Registro actualizado correctamente.', 'success');
                delete window.currentRecordId;
            } else {
                await api('/api/records', { method: 'POST', body: JSON.stringify(payload) });
                toast('Registro guardado correctamente.', 'success');
            }
            recordForm.reset();
            loadRecords();
        } catch (error) {
            toast(error.message, 'error');
        }
    });
}

const authForm = document.getElementById('auth-form');
const authSubmit = document.getElementById('auth-submit');
const authModeText = document.getElementById('auth-mode-text');
const authModeButtons = document.querySelectorAll('.auth-mode-btn');

if (authModeButtons.length && authForm && authSubmit && authModeText) {
    authModeButtons.forEach((button) => {
        button.addEventListener('click', () => {
            const mode = button.dataset.mode;
            authForm.dataset.mode = mode;
            authSubmit.textContent = mode === 'register' ? 'Crear cuenta' : 'Iniciar sesión';
            authModeText.textContent = mode === 'register'
                ? 'Regístrate para guardar tus mediciones y acceder al laboratorio de IA.'
                : 'Ingresa con tu cuenta para gestionar registros y análisis.';
            authModeButtons.forEach((item) => {
                const active = item === button;
                item.classList.toggle('bg-cyan-400', active);
                item.classList.toggle('text-slate-950', active);
                item.classList.toggle('bg-slate-800', !active);
                item.classList.toggle('text-slate-200', !active);
            });
        });
    });
}

if (authForm) {
    authForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const mode = authForm.dataset.mode || 'login';
        try {
            const result = await api(`/api/auth/${mode}`, {
                method: 'POST',
                body: JSON.stringify({
                    email: document.getElementById('email').value,
                    password: document.getElementById('password').value,
                }),
            });
            toast(result.message, 'success');
            if (result.ok) {
                window.location.href = '/dashboard';
            }
        } catch (error) {
            toast(error.message, 'error');
        }
    });
}

const reloadBtn = document.getElementById('reload-records');
reloadBtn?.addEventListener('click', loadRecords);

const aiButton = document.getElementById('ai-run');
const aiSummary = document.getElementById('ai-summary');
const aiHighlights = document.getElementById('ai-highlights');
const aiRisks = document.getElementById('ai-risks');
const aiRecommendations = document.getElementById('ai-recommendations');
if (aiButton && aiSummary && aiHighlights && aiRisks && aiRecommendations) {
    aiButton.addEventListener('click', async () => {
        aiSummary.textContent = 'Procesando análisis...';
        aiHighlights.innerHTML = '';
        aiRisks.innerHTML = '';
        aiRecommendations.innerHTML = '';
        try {
            const result = await api('/api/ai/analyze', { method: 'POST' });
            aiSummary.textContent = result.summary || 'Análisis completado. Revisa las recomendaciones.';
            aiHighlights.innerHTML = result.highlights && result.highlights.length
                ? result.highlights.map((item) => `<li class="rounded-2xl bg-slate-800/80 px-4 py-3 text-slate-100">${item}</li>`).join('')
                : '<li class="rounded-2xl bg-slate-800/80 px-4 py-3 text-slate-400">No hay información relevante disponible.</li>';
            aiRisks.innerHTML = result.risks && result.risks.length
                ? result.risks.map((item) => `<li class="rounded-2xl bg-rose-800/80 px-4 py-3 text-rose-100">${item}</li>`).join('')
                : '<li class="rounded-2xl bg-slate-800/80 px-4 py-3 text-slate-400">No se detectaron riesgos críticos.</li>';
            aiRecommendations.innerHTML = result.recommendations && result.recommendations.length
                ? result.recommendations.map((item) => `<li class="rounded-2xl bg-slate-800/80 px-4 py-3 text-slate-100">${item}</li>`).join('')
                : '<li class="rounded-2xl bg-slate-800/80 px-4 py-3 text-slate-400">Sin recomendaciones disponibles.</li>';
            toast('Análisis IA concluido.', 'info');
        } catch (error) {
            aiSummary.textContent = 'No fue posible analizar los registros';
            aiHighlights.innerHTML = '';
            aiRisks.innerHTML = '';
            aiRecommendations.innerHTML = '<li class="rounded-2xl bg-slate-800/80 px-4 py-3 text-rose-200">Error al obtener recomendaciones.</li>';
            toast(error.message, 'error');
        }
    });
}

loadRecords();
attachRecordHandlers();
