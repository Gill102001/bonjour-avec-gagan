// Student Dashboard Controller
let progressChartInstance = null;
let radarChartInstance = null;

document.addEventListener('DOMContentLoaded', () => {
    loadDashboardData();
});

async function loadDashboardData() {
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/students/me/stats');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        renderDashboard(data);
    } catch (err) {
        console.error("Failed to load dashboard:", err);
        if (window.showToast && err.message !== 'Session expired') {
            showToast("Erreur lors du chargement du tableau de bord.", "error");
        }
    }
}

function renderDashboard(data) {
    const isEn = (localStorage.getItem('tcf_lang') === 'en');
    const esc = window.escapeHtml || (s => String(s || ''));

    // User info
    document.getElementById('dash-student-name').innerText = data.user.name;
    if (data.total_practices > 0 && data.current_nclc > 0) {
        document.getElementById('dash-current-nclc').innerText = `NCLC ${data.current_nclc}`;
        document.getElementById('dash-current-cefr').innerText = data.user.current_level || 'B1';
    } else {
        document.getElementById('dash-current-nclc').innerText = '--';
        document.getElementById('dash-current-cefr').innerText = window.t('dash_not_assessed');
    }
    document.getElementById('dash-target-nclc').innerText = `NCLC ${data.target_nclc}+`;

    // 4 Stats
    document.getElementById('dash-total-tests').innerText = data.total_practices;
    document.getElementById('dash-speaking-count').innerText = data.speaking_count;
    document.getElementById('dash-writing-count').innerText = data.writing_count;
    document.getElementById('dash-avg-score').innerText = `${data.avg_score} / 20`;

    // 6-Module Progress & Quick Launch Hub
    const modulesGrid = document.getElementById('dash-modules-grid');
    if (modulesGrid) {
        const modules = isEn ? [
            { mod: 'speaking', task: 1, title: 'Speaking · Task 1', sub: 'Personal Interview (2 min)', url: '/speaking?task=1', color: 'blue' },
            { mod: 'speaking', task: 2, title: 'Speaking · Task 2', sub: 'Role-Play (2m prep + 3m30)', url: '/speaking?task=2', color: 'blue' },
            { mod: 'speaking', task: 3, title: 'Speaking · Task 3', sub: 'Opinion (4m30)', url: '/speaking?task=3', color: 'blue' },
            { mod: 'writing', task: 1, title: 'Writing · Task 1', sub: 'Message (60–120 words)', url: '/writing?task=1', color: 'emerald' },
            { mod: 'writing', task: 2, title: 'Writing · Task 2', sub: 'Experience (120–150 words)', url: '/writing?task=2', color: 'emerald' },
            { mod: 'writing', task: 3, title: 'Writing · Task 3', sub: 'Comparison & Opinion (120–180w)', url: '/writing?task=3', color: 'emerald' }
        ] : [
            { mod: 'speaking', task: 1, title: 'Orale · Tâche 1', sub: 'Entretien Dirigé (2 min)', url: '/speaking?task=1', color: 'blue' },
            { mod: 'speaking', task: 2, title: 'Orale · Tâche 2', sub: 'Jeu de Rôle (2m prép + 3m30)', url: '/speaking?task=2', color: 'blue' },
            { mod: 'speaking', task: 3, title: 'Orale · Tâche 3', sub: 'Opinion (4m30)', url: '/speaking?task=3', color: 'blue' },
            { mod: 'writing', task: 1, title: 'Écrite · Tâche 1', sub: 'Message (60–120 mots)', url: '/writing?task=1', color: 'emerald' },
            { mod: 'writing', task: 2, title: 'Écrite · Tâche 2', sub: 'Récit (120–150 mots)', url: '/writing?task=2', color: 'emerald' },
            { mod: 'writing', task: 3, title: 'Écrite · Tâche 3', sub: 'Opinion & Comparaison (120–180m)', url: '/writing?task=3', color: 'emerald' }
        ];
        modulesGrid.innerHTML = modules.map(m => {
            const match = (data.sessions || []).find(s => s.module_type === m.mod && s.task_number === m.task);
            const badge = match
                ? `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">${match.score_out_of_20}/20 · NCLC ${match.nclc_score}</span>`
                : `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-100 text-slate-500">${esc(window.t('dash_not_started'))}</span>`;
            const btnClass = m.color === 'blue' ? 'bg-brand-600 hover:bg-brand-700' : 'bg-emerald-600 hover:bg-emerald-700';
            return `
                <div class="p-4 rounded-xl border border-slate-200 bg-slate-50/70 flex flex-col justify-between space-y-3 hover:shadow-sm transition">
                    <div class="flex items-start justify-between gap-2">
                        <div>
                            <div class="font-bold text-slate-900 text-xs">${esc(m.title)}</div>
                            <div class="text-[11px] text-slate-500">${esc(m.sub)}</div>
                        </div>
                        ${badge}
                    </div>
                    <a href="${m.url}" class="w-full text-center py-2 ${btnClass} text-white text-xs font-bold rounded-lg transition">
                        ${esc(match ? window.t('dash_practice_again') : window.t('dash_start'))}
                    </a>
                </div>
            `;
        }).join('');
    }

    // Teacher Direct Feedback (Gagandeep Kaur)
    const fbBox = document.getElementById('dash-teacher-feedback-box');
    if (fbBox) {
        let fbHtml = '';
        if (data.user.teacher_feedback) {
            fbHtml += `
                <div class="p-4 bg-white rounded-xl border border-brand-200 shadow-sm space-y-1">
                    <div class="font-bold text-brand-800">${esc(window.t('dash_msg_from'))}</div>
                    <p class="text-slate-700 whitespace-pre-line">${esc(data.user.teacher_feedback)}</p>
                </div>
            `;
        }
        const sessionNotes = (data.sessions || []).filter(s => s.teacher_notes);
        sessionNotes.slice(0, 3).forEach(s => {
            fbHtml += `
                <div class="p-3 bg-white rounded-xl border border-brand-100 space-y-1">
                    <div class="font-bold text-slate-800">📝 ${esc(s.topic_title || 'Session')} (${isEn ? 'Task' : 'Tâche'} ${s.task_number}) :</div>
                    <p class="text-slate-600">${esc(s.teacher_notes)}</p>
                </div>
            `;
        });
        if (!fbHtml) {
            fbHtml = `<div class="p-4 bg-white rounded-xl border border-brand-200/60 text-slate-500 italic">${esc(window.t('dash_no_feedback'))}</div>`;
        }
        fbBox.innerHTML = fbHtml;
    }

    // Frequent mistakes
    const mContainer = document.getElementById('dash-mistakes-container');
    if (data.frequent_mistakes && data.frequent_mistakes.length > 0) {
        mContainer.innerHTML = data.frequent_mistakes.map(m => `
            <div class="p-3 rounded-xl bg-amber-50/70 border border-amber-200/80 space-y-1">
                <div class="flex items-center justify-between">
                    <span class="font-bold text-amber-900 line-through">« ${esc(m.original)} »</span>
                    <span class="px-2 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px] font-bold">${esc(m.rule || 'Règle')}</span>
                </div>
                <div class="font-bold text-emerald-800">${esc(window.t('dash_correction_prefix'))} « ${esc(m.correction)} »</div>
                <div class="text-[11px] text-slate-600">${esc(m.explanation)}</div>
            </div>
        `).join('');
    } else {
        mContainer.innerHTML = `<div class="p-4 rounded-xl bg-slate-50 text-slate-500 italic">${esc(window.t('dash_no_mistakes'))}</div>`;
    }

    // Sessions History Table
    const tbody = document.getElementById('dash-sessions-tbody');
    document.getElementById('dash-history-count').innerText = `${data.sessions.length} session(s)`;

    if (data.sessions && data.sessions.length > 0) {
        tbody.innerHTML = data.sessions.map(s => {
            const isSpeaking = s.module_type === 'speaking';
            const dateStr = s.created_at ? s.created_at.substring(0, 16).replace('T', ' ') : '-';
            const modBadgeText = isSpeaking ? (isEn ? '🎙️ Speaking' : '🎙️ Orale') : (isEn ? '✍️ Writing' : '✍️ Écrite');
            const taskText = isEn ? `Task ${s.task_number}` : `Tâche ${s.task_number}`;
            return `
                <tr class="hover:bg-slate-50 transition">
                    <td class="py-3 px-4 font-medium text-slate-600">${esc(dateStr)}</td>
                    <td class="py-3 px-4">
                        <span class="px-2.5 py-0.5 rounded-full font-bold text-[11px] ${isSpeaking ? 'bg-blue-100 text-brand-800' : 'bg-emerald-100 text-emerald-800'}">
                            ${modBadgeText}
                        </span>
                    </td>
                    <td class="py-3 px-4 font-bold text-slate-800">${taskText}</td>
                    <td class="py-3 px-4 text-slate-600 truncate max-w-xs">${esc(s.topic_title || 'TCF')}</td>
                    <td class="py-3 px-4">
                        <span class="font-extrabold text-brand-700">${s.nclc_score ? 'NCLC ' + s.nclc_score : '--'}</span> 
                        <span class="text-slate-400">(${esc(s.cefr_level || '-')})</span>
                    </td>
                    <td class="py-3 px-4 font-black text-slate-900">${s.score_out_of_20 !== null && s.score_out_of_20 !== undefined ? s.score_out_of_20 + ' / 20' : '-'}</td>
                    <td class="py-3 px-4 text-right">
                        <a href="/report?session_id=${s.session_id}" class="px-3 py-1 bg-slate-100 hover:bg-brand-50 hover:text-brand-700 text-slate-700 font-bold rounded-lg border border-slate-200 transition text-[11px]">
                            ${esc(window.t('dash_view_report'))}
                        </a>
                    </td>
                </tr>
            `;
        }).join('');
    } else {
        tbody.innerHTML = `<tr><td colspan="7" class="py-4 text-center text-slate-400">${esc(window.t('dash_no_sessions'))}</td></tr>`;
    }

    // Render Charts
    renderProgressChart(data.chart);
    renderRadarChart(data.radar);
}

function renderProgressChart(chartData) {
    const emptyOverlay = document.getElementById('progress-chart-empty');
    const ctx = document.getElementById('progressChart').getContext('2d');
    if (progressChartInstance) progressChartInstance.destroy();

    const isEn = (localStorage.getItem('tcf_lang') === 'en');
    const hasData = chartData && chartData.labels && chartData.labels.length > 0;
    if (emptyOverlay) {
        emptyOverlay.classList.toggle('hidden', hasData);
    }

    const labels = hasData ? chartData.labels : [isEn ? 'No tests yet' : 'Aucun test'];
    const scores = hasData ? chartData.scores : [0];
    const nclcs = hasData ? chartData.nclc : [0];

    progressChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: isEn ? 'Score / 20' : 'Score sur 20',
                    data: scores,
                    borderColor: '#2563eb',
                    backgroundColor: 'rgba(37, 99, 235, 0.1)',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.35,
                    yAxisID: 'y'
                },
                {
                    label: isEn ? 'NCLC Level' : 'Niveau NCLC',
                    data: nclcs,
                    borderColor: '#dc2626',
                    backgroundColor: 'rgba(220, 38, 38, 0.05)',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.2,
                    yAxisID: 'y1'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    min: 0,
                    max: 20,
                    title: { display: true, text: 'Score / 20' }
                },
                y1: {
                    min: 0,
                    max: 12,
                    position: 'right',
                    grid: { drawOnChartArea: false },
                    title: { display: true, text: isEn ? 'NCLC Level' : 'Niveau NCLC' }
                }
            }
        }
    });
}

function renderRadarChart(radarData) {
    const ctx = document.getElementById('radarChart').getContext('2d');
    if (radarChartInstance) radarChartInstance.destroy();

    const isEn = (localStorage.getItem('tcf_lang') === 'en');
    const enKeyMap = {
        'Prononciation': 'Pronunciation',
        'Grammaire': 'Grammar',
        'Vocabulaire': 'Vocabulary',
        'Aisance': 'Fluency',
        'Cohérence': 'Coherence'
    };
    const labels = Object.keys(radarData).map(k => isEn ? (enKeyMap[k] || k) : k);

    radarChartInstance = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: labels,
            datasets: [{
                label: isEn ? 'Average (/ 20)' : 'Moyenne (sur 20)',
                data: Object.values(radarData),
                backgroundColor: 'rgba(147, 51, 234, 0.2)',
                borderColor: '#9333ea',
                pointBackgroundColor: '#9333ea',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    min: 0,
                    max: 20,
                    ticks: { stepSize: 5 }
                }
            }
        }
    });
}
