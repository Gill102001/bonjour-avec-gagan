// Teacher Admin CMS Controller
let adminTopics = [];

document.addEventListener('DOMContentLoaded', () => {
    loadAdminTopics();
    loadAdminSettings();
});

function switchAdminTab(tabName) {
    const tabs = ['topics', 'prompts', 'evaluations', 'students'];
    tabs.forEach(t => {
        const btn = document.getElementById(`atab-${t}`);
        const sec = document.getElementById(`section-${t}`);
        if (t === tabName) {
            btn.className = "py-3 px-1 border-b-2 border-brand-600 text-brand-600 flex items-center space-x-2";
            sec.classList.remove('hidden');
        } else {
            btn.className = "py-3 px-1 border-b-2 border-transparent text-slate-500 hover:text-slate-700 flex items-center space-x-2";
            sec.classList.add('hidden');
        }
    });

    if (tabName === 'evaluations') loadAdminEvaluations();
    if (tabName === 'students') loadAdminStudents();
}

// TOPICS MANAGEMENT
async function loadAdminTopics() {
    const mod = document.getElementById('topic-filter-module').value;
    const url = mod ? `/api/topics/?module=${mod}&include_inactive=true` : '/api/topics/?include_inactive=true';
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(url);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        adminTopics = data.topics || [];
        const isEn = localStorage.getItem('tcf_lang') === 'en';
        const activeCnt = adminTopics.filter(t => t.is_active).length;
        document.getElementById('admin-topic-count').innerText = isEn
            ? `${activeCnt} active / ${adminTopics.length} total topic(s)`
            : `${activeCnt} actif(s) / ${adminTopics.length} sujet(s)`;
        renderAdminTopics();
    } catch (e) {
        console.error("Failed to load topics:", e);
        if (window.showToast && e.message !== 'Session expired') showToast("Erreur lors du chargement des sujets.", "error");
    }
}

async function renderAdminTopics() {
    const isEn = localStorage.getItem('tcf_lang') === 'en';
    const esc = window.escapeHtml || (s => String(s || ''));
    const container = document.getElementById('admin-topics-list');
    if (!adminTopics || adminTopics.length === 0) {
        container.innerHTML = `<div class="p-8 text-center text-slate-400 text-xs">${isEn ? 'No topics yet. Click "Create New Topic".' : 'Aucun sujet créé. Cliquez sur "Créer un Nouveau Sujet".'}</div>`;
        return;
    }

    let html = '';
    for (const t of adminTopics) {
        const isSpeaking = t.module_type === 'speaking';
        const modLabel = isEn
            ? (isSpeaking ? '🎙️ Speaking' : '✍️ Writing') + ` • Task ${t.task_number}`
            : (isSpeaking ? '🎙️ Orale' : '✍️ Écrite') + ` • Tâche ${t.task_number}`;
        const weekLabel = isEn ? `Week ${t.week_number}` : `Semaine ${t.week_number}`;
        const addQText = isEn ? 'Add Questions' : 'Ajouter Questions';
        const delText = isEn ? 'Delete' : 'Supprimer';
        const toggleText = t.is_active ? (isEn ? 'Active' : 'Actif') : (isEn ? 'Paused' : 'Inactif');
        const toggleCls = t.is_active ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-slate-100 text-slate-500 border-slate-300';
        const scenLabel = isEn ? 'Scenario / Instructions:' : 'Scénario / Consignes :';
        const noScen = isEn ? 'No specific instructions.' : 'Aucune consigne spécifique.';
        const viewQs = isEn ? 'View questions in bank for this topic &darr;' : 'Voir les questions de la banque pour ce sujet &darr;';

        html += `
            <div class="bg-white rounded-2xl p-6 shadow-sm border ${t.is_active ? 'border-slate-200' : 'border-slate-200 opacity-75'} space-y-4">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-3">
                    <div class="flex flex-wrap items-center gap-2">
                        <span class="px-2.5 py-0.5 rounded-full text-xs font-extrabold ${isSpeaking ? 'bg-blue-100 text-brand-800' : 'bg-emerald-100 text-emerald-800'}">
                            ${modLabel}
                        </span>
                        <span class="text-xs bg-slate-100 text-slate-700 font-bold px-2 py-0.5 rounded">${weekLabel}</span>
                        <h4 class="font-bold text-slate-900 text-sm sm:text-base">${esc(t.title)}</h4>
                    </div>
                    <div class="flex flex-wrap items-center gap-2">
                        <button onclick="toggleTopicActive(${t.id})" class="px-2.5 py-1.5 rounded-lg font-bold text-xs border transition ${toggleCls}">
                            ${toggleText}
                        </button>
                        ${isSpeaking && t.task_number === 1 ? `
                            <button onclick="openAddQuestionModal(${t.id})" class="px-3 py-1.5 bg-brand-50 text-brand-700 hover:bg-brand-100 rounded-lg font-bold text-xs border border-brand-200 transition flex items-center space-x-1">
                                <i data-lucide="plus" class="w-3.5 h-3.5"></i>
                                <span>${addQText}</span>
                            </button>
                        ` : ''}
                        <button onclick="deleteTopic(${t.id})" class="px-3 py-1.5 bg-red-50 text-red-600 hover:bg-red-100 rounded-lg font-bold text-xs border border-red-200 transition">
                            ${delText}
                        </button>
                    </div>
                </div>

                <div class="text-xs text-slate-600 leading-relaxed">
                    <div class="font-semibold text-slate-700 mb-0.5">${scenLabel}</div>
                    <p class="italic bg-slate-50 p-3 rounded-xl border border-slate-100 whitespace-pre-line">${esc(t.scenario || noScen)}</p>
                </div>

                ${isSpeaking && t.task_number === 1 ? `
                    <div class="pt-2">
                        <button onclick="toggleTopicQuestions(${t.id})" class="text-xs font-bold text-brand-600 hover:text-brand-800 flex items-center space-x-1">
                            <span>${viewQs}</span>
                        </button>
                        <div id="qlist-${t.id}" class="hidden mt-3 space-y-1.5 border-t border-slate-100 pt-2 text-xs"></div>
                    </div>
                ` : ''}
            </div>
        `;
    }
    container.innerHTML = html;
    if (window.lucide) lucide.createIcons();
}

async function toggleTopicQuestions(topicId, forceOpen = false) {
    const box = document.getElementById(`qlist-${topicId}`);
    if (!box) return;
    if (!forceOpen && !box.classList.contains('hidden')) {
        box.classList.add('hidden');
        return;
    }

    const esc = window.escapeHtml || (s => String(s || ''));
    const isEn = localStorage.getItem('tcf_lang') === 'en';
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(`/api/topics/${topicId}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (data.questions && data.questions.length > 0) {
            box.innerHTML = `
                <div class="font-bold text-slate-500 uppercase text-[10px] mb-2">${data.questions.length} ${isEn ? 'saved questions in this bank:' : 'questions enregistrées dans cette banque :'}</div>
                <div class="max-h-60 overflow-y-auto space-y-1 pr-2">
                    ${data.questions.map(q => `
                        <div class="flex items-center justify-between p-2 rounded-lg bg-slate-50 hover:bg-slate-100 border border-slate-100">
                            <div>
                                <span class="font-bold text-brand-700">[${esc(q.category)}]</span>
                                <span class="text-slate-800 ml-1 font-medium">${esc(q.question_french)}</span>
                            </div>
                            <button onclick="deleteQuestion(${q.id}, ${topicId})" class="text-red-500 hover:text-red-700 font-bold ml-2">&times;</button>
                        </div>
                    `).join('')}
                </div>
            `;
        } else {
            box.innerHTML = `<div class="text-slate-400 italic">${isEn ? 'No questions in this bank yet.' : 'Aucune question dans cette banque. Cliquez sur "Ajouter Questions".'}</div>`;
        }
        box.classList.remove('hidden');
    } catch (e) {
        console.error("Failed to load questions:", e);
        if (window.showToast) showToast("Impossible de charger les questions.", "error");
    }
}

async function toggleTopicActive(topicId) {
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(`/api/topics/${topicId}/toggle`, { method: 'PATCH' });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        loadAdminTopics();
    } catch (e) {
        console.error("Toggle failed:", e);
        if (window.showToast) showToast("Erreur lors de la mise à jour.", "error");
    }
}

// MODAL TOPIC
function openNewTopicModal() {
    document.getElementById('modal-new-topic').classList.remove('hidden');
}

function closeTopicModal() {
    document.getElementById('modal-new-topic').classList.add('hidden');
}

async function handleCreateTopic(e) {
    e.preventDefault();
    const payload = {
        module_type: document.getElementById('modal-module-type').value,
        task_number: parseInt(document.getElementById('modal-task-number').value) || 1,
        title: document.getElementById('modal-title').value.trim(),
        week_number: parseInt(document.getElementById('modal-week').value) || 1,
        scenario: document.getElementById('modal-scenario').value.trim(),
        document_b: document.getElementById('modal-document-b')?.value.trim() || null,
        prep_time_seconds: parseInt(document.getElementById('modal-prep-time')?.value) || 0,
        exam_time_seconds: parseInt(document.getElementById('modal-exam-time').value) || 120,
        min_words: parseInt(document.getElementById('modal-min-words')?.value) || 0,
        max_words: parseInt(document.getElementById('modal-max-words')?.value) || 0,
        difficulty: document.getElementById('modal-difficulty').value.trim() || "Intermédiaire (B1-B2)",
        is_active: 1
    };

    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/topics/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || `HTTP ${res.status}`);
        }
        document.getElementById('form-new-topic').reset();
        closeTopicModal();
        loadAdminTopics();
        if (window.showToast) showToast("Nouveau sujet créé !", "success");
    } catch (err) {
        console.error("Error creating topic:", err);
        if (window.showToast) showToast("Erreur : " + (err.message || "Création impossible."), "error");
    }
}

async function deleteTopic(id) {
    const isEn = localStorage.getItem('tcf_lang') === 'en';
    const msg = isEn ? "Delete (or archive if students already took it) this topic?" : "Voulez-vous vraiment supprimer ce sujet ?";
    if (!confirm(msg)) return;
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(`/api/topics/${id}`, { method: 'DELETE' });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        loadAdminTopics();
        if (window.showToast) {
            showToast(data.status === 'archived'
                ? (isEn ? "Topic archived (existing student attempts preserved)." : "Sujet désactivé (les essais des étudiants sont conservés).")
                : (isEn ? "Topic deleted." : "Sujet supprimé."), "info");
        }
    } catch (err) {
        console.error("Delete topic error:", err);
        if (window.showToast) showToast("Erreur lors de la suppression.", "error");
    }
}

// MODAL QUESTIONS
function openAddQuestionModal(topicId) {
    document.getElementById('qmodal-topic-id').value = topicId;
    document.getElementById('modal-add-question').classList.remove('hidden');
}

function closeQuestionModal() {
    document.getElementById('modal-add-question').classList.add('hidden');
}

async function handleBatchUploadQuestions() {
    const topicId = document.getElementById('qmodal-topic-id').value;
    const cat = document.getElementById('qmodal-category').value.trim() || 'Général';
    const textEl = document.getElementById('qmodal-bulk-text');
    const text = textEl.value.trim();

    if (!text) {
        if (window.showToast) showToast("Veuillez coller au moins une question.", "warning");
        return;
    }

    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(`/api/topics/batch-questions/${topicId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ category: cat, text: text })
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        textEl.value = "";
        closeQuestionModal();
        toggleTopicQuestions(topicId, true);
        if (window.showToast) showToast(`${data.added_count} questions ajoutées avec succès !`, "success");
    } catch (e) {
        console.error("Batch upload failed:", e);
        if (window.showToast) showToast("Erreur lors de l'ajout des questions.", "error");
    }
}

async function deleteQuestion(qId, topicId) {
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(`/api/topics/questions/${qId}`, { method: 'DELETE' });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        toggleTopicQuestions(topicId, true);
    } catch (e) {
        console.error("Delete question failed:", e);
        if (window.showToast) showToast("Impossible de supprimer la question.", "error");
    }
}

function renderAdminAiStatusBadge(provider) {
    const badge = document.getElementById('admin-ai-status-badge');
    if (!badge) return;
    const isEn = localStorage.getItem('tcf_lang') === 'en';
    if (provider === 'openai') {
        badge.className = "px-3 py-1.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold shrink-0";
        badge.innerText = isEn ? "✅ Active: OpenAI GPT-4o + Whisper" : "✅ Actif : OpenAI GPT-4o + Whisper";
    } else if (provider === 'gemini') {
        badge.className = "px-3 py-1.5 rounded-xl bg-blue-50 border border-blue-200 text-brand-800 text-xs font-bold shrink-0";
        badge.innerText = isEn ? "✅ Active: Google Gemini Pro Coach + Neural Voice" : "✅ Actif : Google Gemini + Voix Neurale";
    } else if (provider === 'groq') {
        badge.className = "px-3 py-1.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold shrink-0";
        badge.innerText = isEn ? "✅ Active: Groq Llama-3.3 + Whisper" : "✅ Actif : Groq Llama-3.3 + Whisper";
    } else {
        badge.className = "px-3 py-1.5 rounded-xl bg-blue-50 border border-blue-200 text-brand-800 text-xs font-bold shrink-0";
        badge.innerText = isEn ? "✨ Active: Smart French NLP + Neural Voice" : "✨ Actif : Moteur NLP Français + Voix Neurale";
    }
}

// SETTINGS & PROMPT
async function loadAdminSettings() {
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/admin/settings');
        if (!res.ok) return;
        const data = await res.json();
        if (data.examiner_prompt) {
            document.getElementById('setting-examiner-prompt').value = data.examiner_prompt;
        }
        if (data.silence_seconds) {
            document.getElementById('setting-silence-seconds').value = data.silence_seconds;
        }
        if (data.openai_api_key) {
            document.getElementById('setting-openai-key').value = data.openai_api_key;
        }
        if (data.gemini_api_key && document.getElementById('setting-gemini-key')) {
            document.getElementById('setting-gemini-key').value = data.gemini_api_key;
        }
        if (data.groq_api_key && document.getElementById('setting-groq-key')) {
            document.getElementById('setting-groq-key').value = data.groq_api_key;
        }
        renderAdminAiStatusBadge(data.active_ai_provider || 'hybrid');
    } catch (e) {
        console.error("Error loading settings:", e);
    }
}

async function saveAdminSettings() {
    const prompt = document.getElementById('setting-examiner-prompt').value;
    const silence = document.getElementById('setting-silence-seconds').value;
    const openaiKey = document.getElementById('setting-openai-key').value.trim();
    const geminiKey = document.getElementById('setting-gemini-key')?.value.trim() || "";
    const groqKey = document.getElementById('setting-groq-key')?.value.trim() || "";

    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/admin/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                examiner_prompt: prompt,
                silence_seconds: silence,
                openai_api_key: openaiKey,
                gemini_api_key: geminiKey,
                groq_api_key: groqKey
            })
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        await loadAdminSettings();
        if (window.showToast) showToast("Paramètres de l'examinateur IA enregistrés avec succès !", "success");
    } catch (e) {
        console.error("Error saving settings:", e);
        if (window.showToast) showToast("Erreur lors de l'enregistrement.", "error");
    }
}

async function changeAdminPassword() {
    const current_password = document.getElementById('admin-current-pw')?.value || "";
    const new_password = document.getElementById('admin-new-pw')?.value || "";
    if (!current_password || !new_password) {
        if (window.showToast) showToast("Veuillez remplir les deux champs de mot de passe.", "warning");
        return;
    }
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/admin/change-password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ current_password, new_password })
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
        document.getElementById('admin-current-pw').value = "";
        document.getElementById('admin-new-pw').value = "";
        if (window.showToast) showToast(data.message || "Mot de passe mis à jour !", "success");
    } catch (e) {
        if (window.showToast) showToast(e.message || "Erreur lors du changement de mot de passe.", "error");
    }
}

// EVALUATIONS REVIEW & OVERRIDES
async function loadAdminEvaluations() {
    const isEn = localStorage.getItem('tcf_lang') === 'en';
    const esc = window.escapeHtml || (s => String(s || ''));
    const container = document.getElementById('admin-evaluations-table-container');
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/admin/evaluations');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (data.evaluations && data.evaluations.length > 0) {
            container.innerHTML = `
                <table class="w-full text-left divide-y divide-slate-100">
                    <thead class="text-slate-400 font-bold uppercase">
                        <tr>
                            <th class="py-2.5">${isEn ? 'Date' : 'Date'}</th>
                            <th class="py-2.5">${isEn ? 'Student' : 'Candidat'}</th>
                            <th class="py-2.5">Module</th>
                            <th class="py-2.5">Score / NCLC</th>
                            <th class="py-2.5">${isEn ? 'Adjust Score' : 'Ajuster Score'}</th>
                            <th class="py-2.5">${isEn ? 'Feedback for Student' : 'Feedback pour l\'étudiant'}</th>
                            <th class="py-2.5 text-right">Actions</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100">
                        ${data.evaluations.map(ev => `
                            <tr>
                                <td class="py-2 text-slate-500">${esc(ev.created_at ? ev.created_at.substring(0, 16) : '-')}</td>
                                <td class="py-2 font-bold text-slate-900">${esc(ev.student_name)}</td>
                                <td class="py-2 font-semibold">${ev.module_type === 'speaking' ? (isEn ? '🎙️ Speaking' : '🎙️ Orale') : (isEn ? '✍️ Writing' : '✍️ Écrite')} (T${ev.task_number})</td>
                                <td class="py-2 font-black text-brand-700">${ev.score_out_of_20}/20 · NCLC ${ev.nclc_score}</td>
                                <td class="py-2">
                                    <input type="number" step="0.5" min="0" max="20" id="adj-score-${ev.id}" value="${ev.score_out_of_20}" class="w-16 p-1 border rounded text-xs font-bold">
                                </td>
                                <td class="py-2">
                                    <input type="text" id="adj-note-${ev.id}" value="${esc(ev.teacher_notes || '')}" placeholder="${isEn ? 'Write feedback...' : 'Écrire un feedback...'}" class="w-48 p-1 border rounded text-xs">
                                </td>
                                <td class="py-2 text-right space-x-1 whitespace-nowrap">
                                    <button onclick="saveManualAdjust(${ev.id})" class="px-2.5 py-1 bg-brand-600 text-white rounded font-bold text-[11px]">${isEn ? 'Save' : 'Enregistrer'}</button>
                                    <a href="/report?session_id=${ev.session_id}" class="px-2.5 py-1 bg-slate-100 text-slate-700 rounded font-bold text-[11px] border">${isEn ? 'View' : 'Voir'}</a>
                                </td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        } else {
            container.innerHTML = `<div class="p-6 text-center text-slate-400">${isEn ? 'No evaluations recorded yet.' : 'Aucune évaluation enregistrée.'}</div>`;
        }
    } catch (e) {
        console.error("Failed to load evaluations:", e);
        container.innerHTML = `<div class="p-6 text-center text-red-500">${isEn ? 'Error loading evaluations.' : 'Erreur lors du chargement des évaluations.'}</div>`;
    }
}

async function saveManualAdjust(evalId) {
    const newScore = parseFloat(document.getElementById(`adj-score-${evalId}`).value);
    if (Number.isNaN(newScore) || newScore < 0 || newScore > 20) {
        if (window.showToast) showToast("Le score doit être entre 0 et 20.", "warning");
        return;
    }
    const note = document.getElementById(`adj-note-${evalId}`).value.trim();
    let nclc = 4;
    let cefr = "A2";
    if (newScore >= 18) { nclc = 10; cefr = "C2"; }
    else if (newScore >= 15) { nclc = 9; cefr = "C1"; }
    else if (newScore >= 12) { nclc = 8; cefr = "B2+"; }
    else if (newScore >= 10) { nclc = 7; cefr = "B2"; }
    else if (newScore >= 8) { nclc = 6; cefr = "B1+"; }
    else if (newScore >= 6) { nclc = 5; cefr = "B1"; }
    else if (newScore >= 4) { nclc = 4; cefr = "A2"; }
    else { nclc = 2; cefr = "A1"; }

    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/admin/evaluations/adjust', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                evaluation_id: evalId,
                score_out_of_20: newScore,
                cefr_level: cefr,
                nclc_score: nclc,
                teacher_notes: note
            })
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        loadAdminEvaluations();
        if (window.showToast) showToast("Note et feedback enregistrés pour l'étudiant !", "success");
    } catch (e) {
        console.error("Adjustment failed:", e);
        if (window.showToast) showToast("Erreur lors de l'enregistrement.", "error");
    }
}

// STUDENTS MANAGEMENT & DIRECT FEEDBACK
async function loadAdminStudents() {
    const isEn = localStorage.getItem('tcf_lang') === 'en';
    const esc = window.escapeHtml || (s => String(s || ''));
    const container = document.getElementById('admin-students-table-container');
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/admin/students');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        const totalCount = data.total_students || 0;
        const headerHtml = `
            <div class="mb-4 p-4 rounded-xl bg-blue-50 border border-blue-200 flex flex-wrap items-center justify-between gap-2">
                <div class="text-sm font-bold text-brand-900">👥 ${isEn ? 'Total Registered Students:' : 'Total Étudiants Inscrits :'} <span class="text-xl font-black text-brand-700">${totalCount}</span></div>
                <div class="text-xs text-slate-500">${isEn ? 'Send private feedback to any student below (visible only to that student)' : 'Envoyez un feedback privé à un étudiant ci-dessous (visible uniquement par lui)'}</div>
            </div>
        `;

        if (data.students && data.students.length > 0) {
            container.innerHTML = headerHtml + `
                <table class="w-full text-left divide-y divide-slate-100">
                    <thead class="text-slate-400 font-bold uppercase">
                        <tr>
                            <th class="py-2.5">${isEn ? 'Student' : 'Candidat'}</th>
                            <th class="py-2.5">${isEn ? 'Tests / Avg' : 'Tests / Moyenne'}</th>
                            <th class="py-2.5">${isEn ? 'Target NCLC' : 'Cible NCLC'}</th>
                            <th class="py-2.5">${isEn ? 'Private Feedback (Visible to Student & You)' : 'Feedback Privé (Visible par l\'étudiant & vous)'}</th>
                            <th class="py-2.5 text-right">${isEn ? 'Send' : 'Envoyer'}</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100">
                        ${data.students.map(st => `
                            <tr>
                                <td class="py-2.5 align-top">
                                    <div class="font-bold text-slate-900">${esc(st.name)}</div>
                                    <div class="text-[11px] text-slate-500">${esc(st.email)}</div>
                                </td>
                                <td class="py-2.5 align-top">
                                    <span class="font-bold text-slate-800">${st.total_sessions || 0} test(s)</span>
                                    <div class="text-[11px] text-brand-700 font-semibold">${st.avg_score ? (isEn ? 'Avg: ' : 'Moy: ') + st.avg_score + '/20' : (isEn ? 'No score yet' : 'Aucun score')} ${st.best_nclc ? '• NCLC ' + st.best_nclc : ''}</div>
                                </td>
                                <td class="py-2.5 align-top"><span class="px-2 py-0.5 rounded bg-red-100 text-red-800 font-bold">NCLC ${st.target_nclc}+</span></td>
                                <td class="py-2.5 space-y-1.5">
                                    <input type="text" id="st-fb-${st.id}" value="${esc(st.teacher_feedback || '')}" placeholder="${esc((isEn ? 'Write feedback for ' : 'Écrire un feedback à ') + st.name + '...')}" class="w-full min-w-[220px] p-1.5 border rounded-lg text-xs">
                                    ${st.teacher_feedback ? `<div class="text-[11px] text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-md px-2 py-1"><strong>✓ ${isEn ? 'Sent:' : 'Envoyé :'}</strong> ${esc(st.teacher_feedback)}</div>` : ''}
                                </td>
                                <td class="py-2.5 text-right align-top">
                                    <button onclick="sendStudentFeedback(${st.id})" class="px-3 py-1.5 bg-brand-600 hover:bg-brand-700 text-white rounded-lg font-bold text-[11px]">
                                        ${isEn ? 'Send ✓' : 'Envoyer ✓'}
                                    </button>
                                </td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        } else {
            container.innerHTML = headerHtml + `<div class="p-6 text-center text-slate-400">${isEn ? 'No registered students yet. Students can create accounts from the login page.' : 'Aucun étudiant inscrit pour le moment.'}</div>`;
        }
    } catch (e) {
        console.error("Failed to load students:", e);
        container.innerHTML = `<div class="p-6 text-center text-red-500">${isEn ? 'Failed to load student list.' : 'Erreur lors du chargement des étudiants.'}</div>`;
    }
}

async function sendStudentFeedback(studentId) {
    const isEn = localStorage.getItem('tcf_lang') === 'en';
    const fb = document.getElementById(`st-fb-${studentId}`).value.trim();
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(`/api/admin/students/${studentId}/feedback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ feedback: fb })
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        if (window.showToast) {
            showToast(isEn ? "Feedback sent! Only this student will see it on their Dashboard." : "Feedback envoyé ! Seul cet étudiant le verra sur son Tableau de bord.", "success");
        }
        loadAdminStudents();
    } catch (e) {
        console.error("Failed to send feedback:", e);
        if (window.showToast) showToast("Erreur lors de l'envoi.", "error");
    }
}
