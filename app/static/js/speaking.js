// Speaking Module Controller
let currentTaskNumber = 1;
let currentTopic = null;
let currentMode = 'practice'; // 'practice' or 'mock_exam'
let speechEngine = null;
let conversationHistory = []; // [{speaker: 'ai'|'student', text: '...', timestamp: 12}]
let examTimeRemaining = 120;
let examTimerInterval = null;
let prepTimeRemaining = 0;
let prepTimerInterval = null;
let sessionStartTime = null;
let isPaused = false;

let configuredSilenceSeconds = 25;
let whisperEnabled = false;
let manualTurnMode = false;
let isCommittingTurn = false;
let pendingStudentBuffer = "";
let latestInterimSpeech = "";
let lastFlushedInterim = "";
let turnDebounceTimer = null;
let timerStarted = false;
let isInPrepPhase = false;
let isSubmittingSpeaking = false;

// Initialize on page load
document.addEventListener('DOMContentLoaded', async () => {
    const urlParams = new URLSearchParams(window.location.search);
    const taskParam = parseInt(urlParams.get('task')) || 1;
    const modeParam = urlParams.get('mode') || 'practice';

    currentMode = modeParam;
    refreshSpeakingI18n();

    const fallbackInput = document.getElementById('text-fallback-input');
    if (fallbackInput) {
        fallbackInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                sendFallbackSpeech();
            }
        });
    }

    try {
        const cfgRes = await (window.apiFetch || fetch)('/api/speaking/config');
        if (cfgRes.ok) {
            const cfg = await cfgRes.json();
            if (cfg.silence_seconds) {
                configuredSilenceSeconds = cfg.silence_seconds;
                const limEl = document.getElementById('silence-limit-display');
                if (limEl) limEl.innerText = `${configuredSilenceSeconds}s`;
            }
            whisperEnabled = Boolean(cfg.whisper_enabled);
        }
    } catch (e) {}

    selectSpeakingTask(taskParam);
});

function updateTurnModeUI() {
    const btn = document.getElementById('btn-turn-mode');
    const lbl = document.getElementById('turn-mode-label');
    if (!btn || !lbl) return;
    if (manualTurnMode) {
        lbl.innerText = window.t('spk_mode_manual');
        btn.className = "px-2 py-0.5 rounded-md bg-amber-50 hover:bg-amber-100 border border-amber-300 text-[10px] font-bold text-amber-800 transition";
    } else {
        lbl.innerText = window.t('spk_mode_auto');
        btn.className = "px-2 py-0.5 rounded-md bg-slate-100 hover:bg-slate-200 border border-slate-200 text-[10px] font-bold text-slate-700 transition";
    }
}

function toggleTurnMode() {
    manualTurnMode = !manualTurnMode;
    updateTurnModeUI();
    clearTimeout(turnDebounceTimer);
    if (!manualTurnMode && currentTaskNumber !== 3 && (pendingStudentBuffer.trim() || latestInterimSpeech.trim())) {
        scheduleAutoCommit(5500);
    }
}

function refreshSpeakingI18n() {
    const isEn = (localStorage.getItem('tcf_lang') === 'en');
    const modeTextEl = document.getElementById('mode-text');
    const modeBadgeEl = document.getElementById('mode-badge');
    if (modeTextEl && modeBadgeEl) {
        if (currentMode === 'mock_exam') {
            modeTextEl.innerText = window.t('speaking_mode_exam');
            modeBadgeEl.className = 'px-3 py-1 bg-red-50 border border-red-200 text-red-700 text-xs font-bold rounded-lg flex items-center space-x-1.5';
        } else {
            modeTextEl.innerText = window.t('speaking_mode_practice');
            modeBadgeEl.className = 'px-3 py-1 bg-blue-50 border border-blue-200 text-brand-700 text-xs font-bold rounded-lg flex items-center space-x-1.5';
        }
    }
    if (currentTopic) renderTaskHeader(currentTopic);
    const pauseEl = document.getElementById('pause-text');
    if (pauseEl) pauseEl.innerText = isPaused ? window.t('btn_resume') : window.t('btn_pause');
    const tc = document.getElementById('turn-counter');
    if (tc) tc.innerText = `${conversationHistory.length} ${window.t('spk_turns_suffix')}`;
    updateTurnModeUI();
}

async function selectSpeakingTask(taskNum) {
    // Cleanly tear down any in-progress session before switching tasks
    clearInterval(examTimerInterval);
    clearInterval(prepTimerInterval);
    clearTimeout(turnDebounceTimer);
    if (speechEngine) {
        try { await speechEngine.stopAudio(); } catch (e) {}
        speechEngine = null;
    }

    currentTaskNumber = taskNum;
    conversationHistory = [];
    pendingStudentBuffer = "";
    latestInterimSpeech = "";
    lastFlushedInterim = "";
    sessionStartTime = null;
    isPaused = false;
    timerStarted = false;
    isInPrepPhase = false;
    isSubmittingSpeaking = false;

    document.getElementById('btn-start').disabled = false;
    document.getElementById('btn-pause').disabled = true;
    document.getElementById('btn-finish').disabled = true;
    document.getElementById('btn-done-turn').disabled = true;
    document.getElementById('text-fallback-input').disabled = true;
    document.getElementById('btn-send-fallback').disabled = true;
    document.getElementById('waveform-overlay').classList.remove('hidden');
    document.getElementById('thirty-sec-banner').classList.add('hidden');
    document.getElementById('silence-counter').innerText = '0s';
    document.getElementById('silence-bar').style.width = '0%';
    document.getElementById('turn-counter').innerText = `0 ${window.t('spk_turns_suffix')}`;
    document.getElementById('transcript-feed').innerHTML = `<div class="p-3 rounded-xl bg-slate-50 border border-slate-100 text-slate-600 italic">${window.escapeHtml(window.t('transcript_feed_placeholder'))}</div>`;

    // Update active tab buttons
    for (let i = 1; i <= 3; i++) {
        const btn = document.getElementById(`tab-task-${i}`);
        if (i === taskNum) {
            btn.className = "px-4 py-2 rounded-xl font-bold text-xs transition border flex items-center space-x-1.5 bg-brand-600 text-white border-brand-600 shadow-sm";
        } else {
            btn.className = "px-4 py-2 rounded-xl font-bold text-xs transition border flex items-center space-x-1.5 bg-slate-100 text-slate-700 border-slate-200 hover:bg-slate-200";
        }
    }

    // Fetch topic from API
    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher(`/api/topics/?module=speaking&task_number=${taskNum}`);
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const data = await res.json();
        if (data.topics && data.topics.length > 0) {
            currentTopic = data.topics[0];
            renderTaskHeader(currentTopic);
        }
    } catch (err) {
        console.error("Failed to load topic:", err);
        if (window.showToast) showToast("Erreur lors du chargement du sujet.", "error");
    }
}

function renderTaskHeader(topic) {
    const isEn = (localStorage.getItem('tcf_lang') === 'en');
    document.getElementById('task-badge').innerText = isEn ? `TASK ${topic.task_number}` : `TÂCHE ${topic.task_number}`;
    document.getElementById('task-title').innerText = topic.title;
    document.getElementById('task-instructions').innerText = topic.scenario || "";

    examTimeRemaining = topic.exam_time_seconds;
    document.getElementById('exam-timer').innerText = formatTimer(examTimeRemaining);

    // If Task 2, show prep timer
    const prepContainer = document.getElementById('prep-timer-container');
    if (topic.prep_time_seconds > 0) {
        prepTimeRemaining = topic.prep_time_seconds;
        document.getElementById('prep-timer').innerText = formatTimer(prepTimeRemaining);
        prepContainer.classList.remove('hidden');
        prepContainer.classList.add('flex');
        document.getElementById('task-timing').innerText = isEn
            ? `Prep: ${Math.floor(topic.prep_time_seconds/60)} min • Exam: ${Math.floor(topic.exam_time_seconds/60)}m${topic.exam_time_seconds%60}s`
            : `Préparation : ${Math.floor(topic.prep_time_seconds/60)} min • Échange : ${Math.floor(topic.exam_time_seconds/60)}m${topic.exam_time_seconds%60}s`;
    } else {
        prepContainer.classList.add('hidden');
        prepContainer.classList.remove('flex');
        document.getElementById('task-timing').innerText = isEn
            ? `Duration: ${Math.floor(topic.exam_time_seconds/60)} min • No preparation`
            : `Durée : ${Math.floor(topic.exam_time_seconds/60)} min • Sans préparation`;
    }
}

function formatTimer(seconds) {
    const safe = Math.max(0, seconds);
    const mins = Math.floor(safe / 60);
    const secs = safe % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

async function startSpeakingSession() {
    conversationHistory = [];
    pendingStudentBuffer = "";
    latestInterimSpeech = "";
    lastFlushedInterim = "";
    sessionStartTime = Date.now();
    isPaused = false;
    timerStarted = false;
    isInPrepPhase = false;
    isSubmittingSpeaking = false;
    document.getElementById('thirty-sec-banner').classList.add('hidden');

    document.getElementById('btn-start').disabled = true;
    document.getElementById('btn-pause').disabled = false;
    document.getElementById('btn-finish').disabled = false;
    document.getElementById('btn-done-turn').disabled = false;
    document.getElementById('text-fallback-input').disabled = false;
    document.getElementById('btn-send-fallback').disabled = false;
    document.getElementById('waveform-overlay').classList.add('hidden');

    // Initialize speech engine with configured silence threshold
    speechEngine = new TCFSpeechEngine({
        maxSilenceSeconds: configuredSilenceSeconds + 1,
        onMicStateChange: (active) => {
            const dot = document.getElementById('mic-live-dot');
            if (dot) {
                dot.className = active
                    ? "w-2 h-2 rounded-full bg-emerald-500 animate-ping"
                    : "w-2 h-2 rounded-full bg-amber-400";
            }
        },
        onVoiceActivity: () => {
            // Candidate is actively speaking into mic — extend pause timer so AI never interrupts mid-thought!
            if (currentTaskNumber !== 3 && (pendingStudentBuffer.trim() || latestInterimSpeech.trim())) {
                scheduleAutoCommit(5500);
            }
        },
        onStudentSpeech: (text) => handleStudentSpeech(text),
        onInterim: (text) => {
            if (isPaused) return;
            latestInterimSpeech = text || "";
            const combined = [pendingStudentBuffer, latestInterimSpeech].filter(Boolean).join(" ").trim();
            if (combined) {
                document.getElementById('interim-speech-preview').innerText = combined;
                // Keep resetting debounce while user is actively producing interim words!
                if (currentTaskNumber !== 3 && latestInterimSpeech.trim()) {
                    scheduleAutoCommit(5500);
                }
            }
        },
        onSilenceTick: (sec, max) => {
            if (isInPrepPhase || isPaused) return;
            const limit = configuredSilenceSeconds;
            const displaySec = Math.min(sec, limit);
            document.getElementById('silence-counter').innerText = `${displaySec}s`;
            const pct = Math.min(100, (sec / max) * 100);
            const bar = document.getElementById('silence-bar');
            bar.style.width = `${pct}%`;
            if (sec > limit * 0.72) {
                bar.className = "bg-red-500 h-2 rounded-full transition-all duration-300";
            } else {
                bar.className = "bg-amber-500 h-2 rounded-full transition-all duration-300";
            }
        },
        onSilenceTriggered: () => {
            if (!isInPrepPhase && !isPaused) handleSilenceRelance();
        },
        onError: (msg) => {
            if (window.showToast) showToast(msg, "warning");
            else alert(msg);
        }
    });

    const canvas = document.getElementById('waveform-canvas');
    await speechEngine.startAudio(canvas);

    // Trigger Examiner's opening greeting / instructions first; timer starts AFTER spoken instructions
    triggerExaminerTurn("", false);
}

function scheduleAutoCommit(delayMs = 5500) {
    clearTimeout(turnDebounceTimer);
    if (manualTurnMode) return;
    turnDebounceTimer = setTimeout(() => {
        if (manualTurnMode) return;
        const combined = [pendingStudentBuffer, latestInterimSpeech].filter(Boolean).join(" ").trim();
        if (combined) {
            commitStudentTurnNow(false);
        }
    }, delayMs);
}

function startPrepTimer() {
    isInPrepPhase = true;
    clearInterval(prepTimerInterval);
    updateAIStatus(window.t('spk_status_prep'), "bg-amber-500");
    document.getElementById('current-speaker-tag').innerText = window.t('speaking_prep_label');
    document.getElementById('current-speech-text').innerText = "Préparez vos questions en silence. Vous pouvez prendre des notes.";

    prepTimerInterval = setInterval(() => {
        if (isPaused) return;
        prepTimeRemaining--;
        document.getElementById('prep-timer').innerText = formatTimer(prepTimeRemaining);

        if (prepTimeRemaining <= 0) {
            clearInterval(prepTimerInterval);
            isInPrepPhase = false;
            const startDialogueMsg = "Nous avons maintenant trois minutes trente pour échanger. Vous pouvez commencer.";
            conversationHistory.push({
                speaker: 'ai',
                text: startDialogueMsg,
                timestamp: Math.round((Date.now() - sessionStartTime) / 1000)
            });
            renderTranscriptFeed();
            document.getElementById('current-speech-text').innerText = `« ${startDialogueMsg} »`;
            speechEngine.speakFrench(startDialogueMsg, () => {
                startExamTimer();
                timerStarted = true;
                updateAIStatus(window.t('spk_status_listening'), "bg-emerald-500 animate-ping");
                document.getElementById('current-speaker-tag').innerText = "Vous / Candidate";
                document.getElementById('current-speech-text').innerText = "Posez votre première question...";
            });
        }
    }, 1000);
}

function startExamTimer() {
    clearInterval(examTimerInterval);
    examTimerInterval = setInterval(() => {
        if (isPaused) return;
        examTimeRemaining--;
        document.getElementById('exam-timer').innerText = formatTimer(examTimeRemaining);

        // Display visual 30-second conclusion reminder
        if (examTimeRemaining === 30) {
            document.getElementById('thirty-sec-banner').classList.remove('hidden');
        }

        if (examTimeRemaining <= 0) {
            clearInterval(examTimerInterval);
            finishSpeakingSession();
        }
    }, 1000);
}

async function triggerExaminerTurn(studentText, isSilence = false) {
    if (!speechEngine || !sessionStartTime) return;
    updateAIStatus("...", "bg-amber-400 animate-ping");

    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/speaking/turn', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                topic_id: currentTopic ? currentTopic.id : 1,
                task_number: currentTaskNumber,
                conversation_history: conversationHistory,
                student_latest_text: studentText,
                is_silence_prompt: isSilence
            })
        });

        if (!res.ok) throw new Error('HTTP ' + res.status);
        const data = await res.json();
        const reply = data.reply;

        // Add to transcript
        conversationHistory.push({
            speaker: 'ai',
            text: reply,
            timestamp: Math.round((Date.now() - sessionStartTime) / 1000)
        });

        renderTranscriptFeed();

        // Update bubble & speak French
        document.getElementById('current-speaker-tag').innerText = window.t('speaking_examiner_name');
        document.getElementById('current-speech-text').innerText = `« ${reply} »`;
        updateAIStatus(window.t('spk_status_speaking'), "bg-blue-500 animate-pulse");

        speechEngine.speakFrench(reply, () => {
            if (data.status === "prep" && currentTaskNumber === 2 && prepTimeRemaining > 0) {
                startPrepTimer();
                return;
            }
            if (!timerStarted) {
                startExamTimer();
                timerStarted = true;
            }
            updateAIStatus(window.t('spk_status_listening'), "bg-emerald-500 animate-ping");
            document.getElementById('current-speaker-tag').innerText = "Candidat";
            document.getElementById('current-speech-text').innerText = window.t('mic_listening_placeholder');
        });

    } catch (err) {
        console.error("Examiner turn error:", err);
        updateAIStatus("Erreur de connexion", "bg-red-500");
        if (window.showToast) showToast("Erreur de connexion avec l'examinateur.", "error");
    }
}

function handleStudentSpeech(text) {
    if (!sessionStartTime || isPaused || !text || text.trim().length === 0) return;

    const cleaned = text.trim();
    const cleanedLower = cleaned.toLowerCase();

    // Prevent duplicating interim words that were already flushed into transcript
    if (lastFlushedInterim) {
        if (cleanedLower === lastFlushedInterim) {
            lastFlushedInterim = "";
            latestInterimSpeech = "";
            return;
        }
        if (cleanedLower.startsWith(lastFlushedInterim + " ")) {
            const remainder = cleaned.slice(lastFlushedInterim.length).trim();
            lastFlushedInterim = "";
            if (!remainder) return;
            return handleStudentSpeech(remainder);
        }
        lastFlushedInterim = "";
    }

    latestInterimSpeech = "";
    pendingStudentBuffer = pendingStudentBuffer
        ? `${pendingStudentBuffer} ${cleaned}`
        : cleaned;

    document.getElementById('interim-speech-preview').innerText = pendingStudentBuffer;
    updateAIStatus(window.t('spk_status_listening'), "bg-emerald-500 animate-pulse");

    clearTimeout(turnDebounceTimer);

    if (currentTaskNumber === 3) {
        turnDebounceTimer = setTimeout(() => {
            if (latestInterimSpeech.trim()) {
                lastFlushedInterim = latestInterimSpeech.trim().toLowerCase();
            }
            const fullTxt = [pendingStudentBuffer, latestInterimSpeech].filter(Boolean).join(" ").trim();
            if (fullTxt) {
                conversationHistory.push({
                    speaker: 'student',
                    text: fullTxt,
                    timestamp: Math.round((Date.now() - sessionStartTime) / 1000)
                });
                pendingStudentBuffer = "";
                latestInterimSpeech = "";
                renderTranscriptFeed();
                document.getElementById('interim-speech-preview').innerText = window.t('mic_listening_placeholder');
            }
        }, 3500);
    } else {
        // Task 1 & Task 2: Patient 5.5s silence after candidate's last word (or unlimited in Manual mode)
        scheduleAutoCommit(5500);
    }
}

async function commitStudentTurnNow(skipWhisper = false) {
    if (!sessionStartTime || isCommittingTurn) return;
    isCommittingTurn = true;
    clearTimeout(turnDebounceTimer);

    try {
        if (latestInterimSpeech.trim()) {
            lastFlushedInterim = latestInterimSpeech.trim().toLowerCase();
        }
        let fullTurnText = [pendingStudentBuffer, latestInterimSpeech].filter(Boolean).join(" ").trim();

        if (!fullTurnText) {
            if (currentTaskNumber === 3) {
                const lastStudent = [...conversationHistory].reverse().find(x => x.speaker === 'student');
                if (lastStudent) {
                    triggerExaminerTurn(lastStudent.text, false);
                }
            }
            return;
        }

        pendingStudentBuffer = "";
        latestInterimSpeech = "";

        if (!skipWhisper && whisperEnabled && speechEngine && typeof speechEngine.popTurnAudioBase64 === 'function') {
            document.getElementById('interim-speech-preview').innerText = "...";
            try {
                const turnB64 = await speechEngine.popTurnAudioBase64();
                if (turnB64) {
                    const fetcher = window.apiFetch || fetch;
                    const tRes = await fetcher('/api/speaking/transcribe-turn', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ audio_base64: turnB64 })
                    });
                    if (tRes.ok) {
                        const tData = await tRes.json();
                        if (tData.text && tData.text.trim().length > 2) {
                            fullTurnText = tData.text.trim();
                        }
                    }
                }
            } catch (e) {
                console.warn("Turn Whisper upgrade skipped:", e);
            }
        }

        conversationHistory.push({
            speaker: 'student',
            text: fullTurnText,
            timestamp: Math.round((Date.now() - sessionStartTime) / 1000)
        });

        renderTranscriptFeed();
        document.getElementById('interim-speech-preview').innerText = "✓";
        triggerExaminerTurn(fullTurnText, false);
    } finally {
        isCommittingTurn = false;
    }
}

function handleSilenceRelance() {
    if (pendingStudentBuffer.trim() || latestInterimSpeech.trim()) {
        commitStudentTurnNow(false);
        return;
    }
    console.log("Silence limit triggered. Requesting examiner relance...");
    triggerExaminerTurn("", true);
}

function sendFallbackSpeech() {
    if (!sessionStartTime) return;
    const input = document.getElementById('text-fallback-input');
    const val = input.value.trim();
    if (!val) return;
    input.value = "";
    lastFlushedInterim = "";
    handleStudentSpeech(val);
    // In fallback typing mode, commit right away without overwriting with mic Whisper audio
    if (currentTaskNumber !== 3) {
        commitStudentTurnNow(true);
    }
}

function renderTranscriptFeed() {
    const feed = document.getElementById('transcript-feed');
    document.getElementById('turn-counter').innerText = `${conversationHistory.length} ${window.t('spk_turns_suffix')}`;

    feed.innerHTML = conversationHistory.map(item => {
        const isAI = item.speaker === 'ai';
        const safeText = window.escapeHtml(item.text);
        return `
            <div class="flex items-start space-x-2 ${isAI ? '' : 'justify-end'}">
                <div class="max-w-[85%] p-3 rounded-2xl ${isAI ? 'bg-blue-50/90 text-brand-950 border border-blue-100' : 'bg-brand-600 text-white'}">
                    <div class="text-[10px] font-bold uppercase tracking-wider mb-0.5 opacity-70">
                        ${isAI ? '👨‍🏫 Examinateur' : '👤 Vous'}
                    </div>
                    <div class="text-xs leading-relaxed font-medium">${safeText}</div>
                </div>
            </div>
        `;
    }).join('');

    feed.scrollTop = feed.scrollHeight;
}

function updateAIStatus(label, dotClass) {
    document.getElementById('ai-status-label').innerText = label;
    document.getElementById('ai-status-dot').className = `absolute -bottom-1 -right-1 w-4 h-4 border-2 border-white rounded-full ${dotClass}`;
}

function togglePauseSpeaking() {
    if (!speechEngine || !sessionStartTime) return;
    isPaused = !isPaused;
    const pauseBtnText = document.getElementById('pause-text');
    if (isPaused) {
        pauseBtnText.innerText = window.t('btn_resume');
        speechEngine.pause();
        updateAIStatus(window.t('spk_status_paused'), "bg-amber-500");
        document.getElementById('waveform-overlay').classList.remove('hidden');
    } else {
        pauseBtnText.innerText = window.t('btn_pause');
        speechEngine.resume();
        updateAIStatus(window.t('spk_status_listening'), "bg-emerald-500 animate-ping");
        document.getElementById('waveform-overlay').classList.add('hidden');
    }
}

async function finishSpeakingSession() {
    if (!sessionStartTime || isSubmittingSpeaking) return;
    isSubmittingSpeaking = true;

    const btnFinish = document.getElementById('btn-finish');
    const btnPause = document.getElementById('btn-pause');
    btnFinish.disabled = true;
    btnPause.disabled = true;

    clearInterval(examTimerInterval);
    clearInterval(prepTimerInterval);
    clearTimeout(turnDebounceTimer);

    // Flush any remaining buffered/interim speech into transcript
    const remainingText = [pendingStudentBuffer, latestInterimSpeech].filter(Boolean).join(" ").trim();
    if (remainingText) {
        conversationHistory.push({
            speaker: 'student',
            text: remainingText,
            timestamp: Math.round((Date.now() - sessionStartTime) / 1000)
        });
        pendingStudentBuffer = "";
        latestInterimSpeech = "";
        renderTranscriptFeed();
    }

    const audioBlob = speechEngine ? await speechEngine.stopAudio() : null;
    const duration = Math.max(1, Math.round((Date.now() - sessionStartTime) / 1000));

    let audioBase64 = null;
    if (audioBlob) {
        audioBase64 = await blobToBase64(audioBlob);
    }

    updateAIStatus(window.t('spk_status_saving'), "bg-purple-500 animate-spin");

    try {
        const fetcher = window.apiFetch || fetch;
        const res = await fetcher('/api/speaking/finish', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                topic_id: currentTopic ? currentTopic.id : 1,
                task_number: currentTaskNumber,
                mode: currentMode,
                duration_seconds: duration,
                transcript: conversationHistory,
                audio_base64: audioBase64
            })
        });

        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `HTTP ${res.status}`);
        }

        const data = await res.json();
        window.location.href = `/report?session_id=${data.session_id}`;
    } catch (err) {
        console.error("Evaluation error:", err);
        isSubmittingSpeaking = false;
        btnFinish.disabled = false;
        updateAIStatus("Erreur d'enregistrement", "bg-red-500");
        if (window.showToast) showToast("Erreur lors de l'évaluation : " + (err.message || ""), "error");
        else alert("Une erreur est survenue lors de l'évaluation.");
    }
}

function blobToBase64(blob) {
    return new Promise((resolve) => {
        const reader = new FileReader();
        reader.onloadend = () => resolve(reader.result);
        reader.readAsDataURL(blob);
    });
}
