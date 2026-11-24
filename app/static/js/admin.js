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
    const url = mod ? `/api/topics/?module=${mod}` : '/api/topics/';
    try {
        const res = await fetch(url);
        const data = await res.json();
        adminTopics = data.topics;
        document.getElementById('admin-topic-count').innerText = `${adminTopics.length} sujet(s) actif(s)`;
        renderAdminTopics();
    } catch (e) {
        console.error("Failed to load topics:", e);
    }
}

async function renderAdminTopics() {
    const container = document.getElementById('admin-topics-list');
    if (!adminTopics || adminTopics.length === 0) {
        container.innerHTML = `<div class="p-8 text-center text-slate-400 text-xs">Aucun sujet créé. Cliquez sur "Créer un Nouveau Sujet".</div>`;
        return;
    }

    let html = '';
    for (const t of adminTopics) {
        const isSpeaking = t.module_type === 'speaking';
        html += `
            <div class="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-4">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-3">
                    <div class="flex items-center space-x-2.5">
                        <span class="px-2.5 py-0.5 rounded-full text-xs font-extrabold ${isSpeaking ? 'bg-blue-100 text-brand-800' : 'bg-emerald-100 text-emerald-800'}">
                            ${isSpeaking ? '🎙️ Orale' : '✍️ Écrite'} • Tâche ${t.task_number}
                        </span>
                        <span class="text-xs bg-slate-100 text-slate-700 font-bold px-2 py-0.5 rounded">Semaine ${t.week_number}</span>
                        <h4 class="font-bold text-slate-900 text-sm sm:text-base">${t.title}</h4>
                    </div>
                    <div class="flex items-center space-x-2">
                        ${isSpeaking && t.task_number === 1 ? `
                            <button onclick="openAddQuestionModal(${t.id})" class="px-3 py-1.5 bg-brand-50 text-brand-700 hover:bg-brand-100 rounded-lg font-bold text-xs border border-brand-200 transition flex items-center space-x-1">
                                <i data-lucide="plus" class="w-3.5 h-3.5"></i>
                                <span>Ajouter Questions</span>
                            </button>
                        ` : ''}
                        <button onclick="deleteTopic(${t.id})" class="px-3 py-1.5 bg-red-50 text-red-600 hover:bg-red-100 rounded-lg font-bold text-xs border border-red-200 transition">
                            Supprimer
                        </button>
                    </div>
                </div>

                <div class="text-xs text-slate-600 leading-relaxed">
                    <div class="font-semibold text-slate-700 mb-0.5">Scénario / Consignes :</div>
                    <p class="italic bg-slate-50 p-3 rounded-xl border border-slate-100">${t.scenario || 'Aucune consigne spécifique.'}</p>
                </div>

                ${isSpeaking && t.task_number === 1 ? `
                    <div class="pt-2">
                        <button onclick="toggleTopicQuestions(${t.id})" class="text-xs font-bold text-brand-600 hover:text-brand-800 flex items-center space-x-1">
                            <span>Voir les questions de la banque pour ce sujet &darr;</span>
                        </button>
                        <div id="qlist-${t.id}" class="hidden mt-3 space-y-1.5 border-t border-slate-100 pt-2 text-xs"></div>
                    </div>
                ` : ''}
            </div>
        `;
    }
    container.innerHTML = html;
    lucide.createIcons();
}

async function toggleTopicQuestions(topicId) {
    const box = document.getElementById(`qlist-${topicId}`);
    if (!box.classList.contains('hidden')) {
        box.classList.add('hidden');
        return;
    }

    try {
        const res = await fetch(`/api/topics/${topicId}`);
        const data = await res.json();
        if (data.questions && data.questions.length > 0) {
            box.innerHTML = `
                <div class="font-bold text-slate-500 uppercase text-[10px] mb-2">${data.questions.length} questions enregistrées dans cette banque :</div>
                <div class="max-h-60 overflow-y-auto space-y-1 pr-2">
                    ${data.questions.map(q => `
                        <div class="flex items-center justify-between p-2 rounded-lg bg-slate-50 hover:bg-slate-100 border border-slate-100">
                            <div>
                                <span class="font-bold text-brand-700">[${q.category}]</span>
                                <span class="text-slate-800 ml-1 font-medium">${q.question_french}</span>
                            </div>
                            <button onclick="deleteQuestion(${q.id}, ${topicId})" class="text-red-500 hover:text-red-700 font-bold ml-2">&times;</button>
                        </div>
                    `).join('')}
                </div>
            `;
        } else {
            box.innerHTML = `<div class="text-slate-400 italic">Aucune question dans cette banque. Cliquez sur "Ajouter Questions".</div>`;
        }
        box.classList.remove('hidden');
    } catch (e) {
        console.error("Failed to load questions:", e);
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
        task_number: parseInt(document.getElementById('modal-task-number').value),
        title: document.getElementById('modal-title').value,
        week_number: parseInt(document.getElementById('modal-week').value),
        scenario: document.getElementById('modal-scenario').value,
        exam_time_seconds: parseInt(document.getElementById('modal-exam-time').value),
        difficulty: document.getElementById('modal-difficulty').value,
        is_active: 1
    };

    try {
        const res = await fetch('/api/topics/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (res.ok) {
            closeTopicModal();
            loadAdminTopics();
        }
    } catch (err) {
        console.error("Error creating topic:", err);
    }
}

async function deleteTopic(id) {
    if (!confirm("Voulez-vous vraiment supprimer ce sujet et toutes ses questions associées ?")) return;
    await fetch(`/api/topics/${id}`, { method: 'DELETE' });
    loadAdminTopics();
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
    const text = document.getElementById('qmodal-bulk-text').value.trim();

    if (!text) {
        alert("Veuillez coller au moins une question.");
        return;
    }

    try {
        const res = await fetch(`/api/topics/batch-questions/${topicId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ category: cat, text: text })
        });
        const data = await res.json();
        alert(`${data.added_count} questions ajoutées avec succès !`);
        closeQuestionModal();
        toggleTopicQuestions(topicId);
    } catch (e) {
        console.error("Batch upload failed:", e);
    }
}

async function deleteQuestion(qId, topicId) {
    await fetch(`/api/topics/questions/${qId}`, { method: 'DELETE' });
    toggleTopicQuestions(topicId);
}

// SETTINGS & PROMPT
async function loadAdminSettings() {
    try {
        const res = await fetch('/api/admin/settings');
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
    } catch (e) {
        console.error("Error loading settings:", e);
    }
}

async function saveAdminSettings() {
    const prompt = document.getElementById('setting-examiner-prompt').value;
    const silence = document.getElementById('setting-silence-seconds').value;
    const openaiKey = document.getElementById('setting-openai-key').value;

    try {
        const res = await fetch('/api/admin/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                examiner_prompt: prompt,
                silence_seconds: silence,
                openai_api_key: openaiKey
            })
        });
        if (res.ok) alert("Paramètres de l'examinateur IA enregistrés avec succès !");
    } catch (e) {
        console.error("Error saving settings:", e);
    }
}

// EVALUATIONS REVIEW & OVERRIDES
async function loadAdminEvaluations() {
    const container = document.getElementById('admin-evaluations-table-container');
    try {
        const res = await fetch('/api/admin/evaluations');
        const data = await res.json();
        if (data.evaluations && data.evaluations.length > 0) {
            container.innerHTML = `
                <table class="w-full text-left divide-y divide-slate-100">
                    <thead class="text-slate-400 font-bold uppercase">
                        <tr>
                            <th class="py-2.5">Date</th>
                            <th class="py-2.5">Candidat</th>
                            <th class="py-2.5">Module</th>
                            <th class="py-2.5">Score IA</th>
                            <th class="py-2.5">NCLC</th>
                            <th class="py-2.5">Ajustement Enseignant</th>
                            <th class="py-2.5 text-right">Actions</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100">
                        ${data.evaluations.map(ev => `
                            <tr>
                                <td class="py-2 text-slate-500">${ev.created_at ? ev.created_at.substring(0, 16) : '-'}</td>
                                <td class="py-2 font-bold text-slate-900">${ev.student_name}</td>
                                <td class="py-2 font-semibold">${ev.module_type === 'speaking' ? '🎙️ Orale' : '✍️ Écrite'} (T${ev.task_number})</td>
                                <td class="py-2 font-black text-brand-700">${ev.score_out_of_20} / 20</td>
                                <td class="py-2 font-bold">NCLC ${ev.nclc_score} (${ev.cefr_level})</td>
                                <td class="py-2">
                                    <input type="number" step="0.5" id="adj-score-${ev.id}" value="${ev.score_out_of_20}" class="w-16 p-1 border rounded text-xs font-bold">
                                </td>
                                <td class="py-2 text-right space-x-1">
                                    <button onclick="saveManualAdjust(${ev.id})" class="px-2.5 py-1 bg-brand-600 text-white rounded font-bold text-[11px]">Enregistrer</button>
                                    <a href="/report?session_id=${ev.session_id}" class="px-2.5 py-1 bg-slate-100 text-slate-700 rounded font-bold text-[11px] border">Voir</a>
                                </td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        } else {
            container.innerHTML = `<div class="p-6 text-center text-slate-400">Aucune évaluation enregistrée.</div>`;
        }
    } catch (e) {
        console.error("Failed to load evaluations:", e);
    }
}

async function saveManualAdjust(evalId) {
    const newScore = parseFloat(document.getElementById(`adj-score-${evalId}`).value);
    let nclc = 6;
    let cefr = "B1";
    if (newScore >= 16) { nclc = 9; cefr = "C1"; }
    else if (newScore >= 14) { nclc = 7; cefr = "B2"; }
    else if (newScore >= 12) { nclc = 6; cefr = "B1+"; }
    else if (newScore >= 10) { nclc = 5; cefr = "B1"; }
    else { nclc = 4; cefr = "A2"; }

    try {
        const res = await fetch('/api/admin/evaluations/adjust', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                evaluation_id: evalId,
                score_out_of_20: newScore,
                cefr_level: cefr,
                nclc_score: nclc,
                teacher_notes: "Note ajustée par Professeur Gagan."
            })
        });
        if (res.ok) alert("Note mise à jour avec succès !");
    } catch (e) {
        console.error("Adjustment failed:", e);
    }
}

// STUDENTS MANAGEMENT
async function loadAdminStudents() {
    const container = document.getElementById('admin-students-table-container');
    try {
        const res = await fetch('/api/admin/students');
        const data = await res.json();
        if (data.students && data.students.length > 0) {
            container.innerHTML = `
                <table class="w-full text-left divide-y divide-slate-100">
                    <thead class="text-slate-400 font-bold uppercase">
                        <tr>
                            <th class="py-2.5">Nom du Candidat</th>
                            <th class="py-2.5">Courriel</th>
                            <th class="py-2.5">Niveau Actuel</th>
                            <th class="py-2.5">Cible NCLC Canada</th>
                            <th class="py-2.5 text-right">Inscrit le</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100">
                        ${data.students.map(st => `
                            <tr>
                                <td class="py-2 font-bold text-slate-900">${st.name}</td>
                                <td class="py-2 text-slate-500">${st.email}</td>
                                <td class="py-2"><span class="px-2 py-0.5 rounded bg-blue-100 text-brand-800 font-bold">${st.current_level}</span></td>
                                <td class="py-2"><span class="px-2 py-0.5 rounded bg-red-100 text-red-800 font-bold">NCLC ${st.target_nclc}+</span></td>
                                <td class="py-2 text-right text-slate-400">${st.created_at ? st.created_at.substring(0, 10) : '-'}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        }
    } catch (e) {
        console.error("Failed to load students:", e);
    }
}
