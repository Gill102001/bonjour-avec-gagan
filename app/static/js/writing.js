// Writing Module Controller
let currentWritingTaskNumber = 1;
let currentWritingTopic = null;
let writingTimerInterval = null;
let writingSecondsLeft = 3600; // 60 minutes
let autoSaveInterval = null;

document.addEventListener('DOMContentLoaded', () => {
    const urlParams = new URLSearchParams(window.location.search);
    const taskParam = parseInt(urlParams.get('task')) || 1;
    selectWritingTask(taskParam);

    const editor = document.getElementById('essay-editor');
    editor.addEventListener('input', () => {
        updateWordCount();
    });

    // Start 60-min Exam Timer
    startWritingTimer();

    // Auto-save every 10 seconds
    autoSaveInterval = setInterval(autoSaveDraft, 10000);
});

async function selectWritingTask(taskNum) {
    // Save current editor content before switching away
    if (document.getElementById('essay-editor')) {
        autoSaveDraft();
    }
    currentWritingTaskNumber = taskNum;

    // Update tab styles
    for (let i = 1; i <= 3; i++) {
        const btn = document.getElementById(`wtab-task-${i}`);
        if (i === taskNum) {
            btn.className = "px-4 py-2 rounded-xl font-bold text-xs transition border flex items-center space-x-1.5 bg-emerald-600 text-white border-emerald-600 shadow-sm";
        } else {
            btn.className = "px-4 py-2 rounded-xl font-bold text-xs transition border flex items-center space-x-1.5 bg-slate-100 text-slate-700 border-slate-200 hover:bg-slate-200";
        }
    }

    // Load from API
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(`/api/topics/?module=writing&task_number=${taskNum}`);
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const data = await res.json();
        if (data.topics && data.topics.length > 0) {
            currentWritingTopic = data.topics[0];
            renderWritingSubject(currentWritingTopic);
        } else {
            currentWritingTopic = null;
        }
    } catch (e) {
        console.error("Failed to load writing topic:", e);
        if (window.showToast) showToast("Erreur lors du chargement du sujet.", "error");
    }

    // Restore draft from localStorage if available
    const savedDraft = localStorage.getItem(`tcf_writing_task_${taskNum}`);
    document.getElementById('essay-editor').value = savedDraft || "";
    updateWordCount();
}

function refreshWritingI18n() {
    if (currentWritingTopic) renderWritingSubject(currentWritingTopic);
    updateWordCount();
}

function renderWritingSubject(topic) {
    const isEn = (localStorage.getItem('tcf_lang') === 'en');
    document.getElementById('wtask-badge').innerText = isEn ? `TASK ${topic.task_number}` : `TÂCHE ${topic.task_number}`;
    document.getElementById('wtask-title').innerText = topic.title;
    document.getElementById('wtask-scenario').innerText = topic.scenario || "";
    document.getElementById('wtask-word-range').innerText = isEn ? `${topic.min_words} to ${topic.max_words} words` : `${topic.min_words} à ${topic.max_words} mots`;

    const docBContainer = document.getElementById('document-b-container');
    if (topic.document_b) {
        document.getElementById('document-b-text').innerText = topic.document_b;
        docBContainer.classList.remove('hidden');
    } else {
        docBContainer.classList.add('hidden');
    }
}

function updateWordCount() {
    const text = document.getElementById('essay-editor').value.trim();
    const words = text ? text.match(/[\w'’À-ÿ\-]+/g) : [];
    const count = words ? words.length : 0;

    document.getElementById('current-word-count').innerText = count;

    const min = currentWritingTopic ? currentWritingTopic.min_words : 60;
    const max = currentWritingTopic ? currentWritingTopic.max_words : 120;
    const badge = document.getElementById('word-badge');

    if (count < min) {
        badge.className = "px-4 py-2 rounded-xl text-xs font-extrabold flex items-center space-x-2 bg-amber-50 text-amber-800 border border-amber-200";
        document.getElementById('word-status-text').innerText = window.t('wrt_short', { n: min - count });
    } else if (max > 0 && count > (max + 15)) {
        badge.className = "px-4 py-2 rounded-xl text-xs font-extrabold flex items-center space-x-2 bg-red-50 text-red-800 border border-red-200";
        document.getElementById('word-status-text').innerText = window.t('wrt_over', { n: count - max });
    } else {
        badge.className = "px-4 py-2 rounded-xl text-xs font-extrabold flex items-center space-x-2 bg-emerald-50 text-emerald-800 border border-emerald-200";
        document.getElementById('word-status-text').innerText = window.t('wrt_ideal');
    }
}

function insertChar(char) {
    const editor = document.getElementById('essay-editor');
    const start = editor.selectionStart;
    const end = editor.selectionEnd;
    const text = editor.value;
    editor.value = text.substring(0, start) + char + text.substring(end);
    editor.focus();
    editor.selectionStart = editor.selectionEnd = start + char.length;
    updateWordCount();
}

function autoSaveDraft() {
    const editor = document.getElementById('essay-editor');
    if (!editor) return;
    const text = editor.value;
    const key = `tcf_writing_task_${currentWritingTaskNumber}`;
    if (text && text.trim().length > 0) {
        localStorage.setItem(key, text);
        const ind = document.getElementById('autosave-text');
        if (ind) {
            ind.innerText = `${window.t('wrt_saved_at')} ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}`;
        }
    } else {
        localStorage.removeItem(key);
    }
}

function startWritingTimer() {
    clearInterval(writingTimerInterval);
    writingTimerInterval = setInterval(() => {
        writingSecondsLeft--;
        const mins = Math.floor(Math.max(0, writingSecondsLeft) / 60);
        const secs = Math.max(0, writingSecondsLeft) % 60;
        document.getElementById('writing-timer').innerText = 
            `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;

        if (writingSecondsLeft <= 0) {
            clearInterval(writingTimerInterval);
            const hasText = document.getElementById('essay-editor').value.trim().length > 0;
            if (hasText) {
                if (window.showToast) showToast("Temps officiel écoulé ! Soumission en cours...", "warning");
                submitWriting();
            } else {
                if (window.showToast) showToast(window.t('wrt_empty_err'), "warning");
            }
        }
    }, 1000);
}

async function submitWriting() {
    const text = document.getElementById('essay-editor').value.trim();
    if (!text) {
        if (window.showToast) showToast(window.t('wrt_empty_err'), "warning");
        else alert(window.t('wrt_empty_err'));
        return;
    }

    const btn = document.getElementById('btn-submit-writing');
    const originalBtnHtml = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = `<span class="animate-spin mr-2">⏳</span><span>${window.escapeHtml(window.t('wrt_submitting'))}</span>`;

    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/writing/submit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                topic_id: currentWritingTopic ? currentWritingTopic.id : 6,
                task_number: currentWritingTaskNumber,
                mode: "practice",
                text: text,
                duration_seconds: Math.max(1, 3600 - writingSecondsLeft)
            })
        });

        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `HTTP ${res.status}`);
        }

        const data = await res.json();
        // Clear saved draft ONLY after confirmed success
        localStorage.removeItem(`tcf_writing_task_${currentWritingTaskNumber}`);
        window.location.href = `/report?session_id=${data.session_id}`;
    } catch (err) {
        console.error("Submission failed:", err);
        if (window.showToast) showToast("Erreur lors de la soumission : " + (err.message || ""), "error");
        btn.disabled = false;
        btn.innerHTML = originalBtnHtml;
        if (window.lucide) lucide.createIcons();
    }
}
