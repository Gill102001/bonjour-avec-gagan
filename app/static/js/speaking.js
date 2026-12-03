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

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    const urlParams = new URLSearchParams(window.location.search);
    const taskParam = parseInt(urlParams.get('task')) || 1;
    const modeParam = urlParams.get('mode') || 'practice';

    currentMode = modeParam;
    if (currentMode === 'mock_exam') {
        document.getElementById('mode-text').innerText = 'Mode Examen Blanc (Chronométré)';
        document.getElementById('mode-badge').className = 'px-3 py-1 bg-red-50 border border-red-200 text-red-700 text-xs font-bold rounded-lg flex items-center space-x-1.5';
    }

    selectSpeakingTask(taskParam);
});

async function selectSpeakingTask(taskNum) {
    currentTaskNumber = taskNum;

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
        const res = await fetch(`/api/topics/?module=speaking&task_number=${taskNum}`);
        const data = await res.json();
        if (data.topics && data.topics.length > 0) {
            currentTopic = data.topics[0];
            renderTaskHeader(currentTopic);
        }
    } catch (err) {
        console.error("Failed to load topic:", err);
    }
}

function renderTaskHeader(topic) {
    document.getElementById('task-badge').innerText = `TÂCHE ${topic.task_number}`;
    document.getElementById('task-title').innerText = topic.title;
    document.getElementById('task-instructions').innerText = topic.scenario || "Pratiquez l'épreuve avec l'examinateur IA.";
    
    examTimeRemaining = topic.exam_time_seconds;
    document.getElementById('exam-timer').innerText = formatTimer(examTimeRemaining);

    // If Task 2, show prep timer
    const prepContainer = document.getElementById('prep-timer-container');
    if (topic.prep_time_seconds > 0) {
        prepTimeRemaining = topic.prep_time_seconds;
        document.getElementById('prep-timer').innerText = formatTimer(prepTimeRemaining);
        prepContainer.classList.remove('hidden');
        prepContainer.classList.add('flex');
        document.getElementById('task-timing').innerText = `Préparation : ${Math.floor(topic.prep_time_seconds/60)} min • Échange : ${Math.floor(topic.exam_time_seconds/60)}m${topic.exam_time_seconds%60}s`;
    } else {
        prepContainer.classList.add('hidden');
        prepContainer.classList.remove('flex');
        document.getElementById('task-timing').innerText = `Durée : ${Math.floor(topic.exam_time_seconds/60)} min • Sans préparation`;
    }
}

function formatTimer(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

let timerStarted = false;
let isInPrepPhase = false;

async function startSpeakingSession() {
    conversationHistory = [];
    sessionStartTime = Date.now();
    isPaused = false;
    timerStarted = false;
    isInPrepPhase = false;
    document.getElementById('thirty-sec-banner').classList.add('hidden');

    document.getElementById('btn-start').disabled = true;
    document.getElementById('btn-pause').disabled = false;
    document.getElementById('btn-finish').disabled = false;
    document.getElementById('waveform-overlay').classList.add('hidden');

    // Initialize speech engine with callbacks
    speechEngine = new TCFSpeechEngine({
        onStudentSpeech: (text) => handleStudentSpeech(text),
        onInterim: (text) => {
            latestInterimSpeech = text || "";
            const combined = [pendingStudentBuffer, latestInterimSpeech].filter(Boolean).join(" ").trim();
            if (combined) {
                document.getElementById('interim-speech-preview').innerText = combined;
                // Keep resetting debounce while user is actively speaking interim words!
                if (currentTaskNumber !== 3 && latestInterimSpeech.trim()) {
                    clearTimeout(turnDebounceTimer);
                    turnDebounceTimer = setTimeout(() => commitStudentTurnNow(), 2200);
                }
            }
        },
        onSilenceTick: (sec, max) => {
            if (isInPrepPhase) return;
            const displaySec = Math.min(sec, 25);
            document.getElementById('silence-counter').innerText = `${displaySec}s`;
            const pct = Math.min(100, (sec / max) * 100);
            const bar = document.getElementById('silence-bar');
            bar.style.width = `${pct}%`;
            if (sec > 18) {
                bar.className = "bg-red-500 h-2 rounded-full transition-all duration-300";
            } else {
                bar.className = "bg-amber-500 h-2 rounded-full transition-all duration-300";
            }
        },
        onSilenceTriggered: () => {
            if (!isInPrepPhase) handleSilenceRelance();
        },
        onError: (msg) => alert(msg)
    });

    const canvas = document.getElementById('waveform-canvas');
    await speechEngine.startAudio(canvas);

    // Trigger Examiner's opening greeting / instructions first; timer starts AFTER spoken instructions
    triggerExaminerTurn("", false);
}

function startPrepTimer() {
    isInPrepPhase = true;
    clearInterval(prepTimerInterval);
    updateAIStatus("Temps de préparation (2 min - silence)", "bg-amber-500");
    document.getElementById('current-speaker-tag').innerText = "Préparation (2 minutes)";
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
                updateAIStatus("À votre tour de commencer le dialogue", "bg-emerald-500 animate-ping");
                document.getElementById('current-speaker-tag').innerText = "Candidat (Vous)";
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
    updateAIStatus("L'examinateur réfléchit...", "bg-amber-400 animate-ping");

    try {
        const res = await fetch('/api/speaking/turn', {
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
        document.getElementById('current-speaker-tag').innerText = "Examinateur IA (Écoute)";
        document.getElementById('current-speech-text').innerText = `« ${reply} »`;
        updateAIStatus("L'examinateur parle...", "bg-blue-500 animate-pulse");

        speechEngine.speakFrench(reply, () => {
            if (data.status === "prep" && currentTaskNumber === 2 && prepTimeRemaining > 0) {
                startPrepTimer();
                return;
            }
            if (!timerStarted) {
                startExamTimer();
                timerStarted = true;
            }
            updateAIStatus("À votre tour de parler (Micro en écoute)", "bg-emerald-500 animate-ping");
            document.getElementById('current-speaker-tag').innerText = "Candidat (Vous)";
            document.getElementById('current-speech-text').innerText = "Parlez maintenant dans le micro...";
        });

    } catch (err) {
        console.error("Examiner turn error:", err);
        updateAIStatus("Erreur de connexion", "bg-red-500");
    }
}

let pendingStudentBuffer = "";
let latestInterimSpeech = "";
let turnDebounceTimer = null;

function handleStudentSpeech(text) {
    if (!text || text.trim().length === 0) return;

    latestInterimSpeech = "";
    pendingStudentBuffer = pendingStudentBuffer
        ? `${pendingStudentBuffer} ${text.trim()}`
        : text.trim();

    document.getElementById('interim-speech-preview').innerText = pendingStudentBuffer;
    updateAIStatus("Je vous écoute... (Continuez à parler)", "bg-emerald-500 animate-pulse");

    clearTimeout(turnDebounceTimer);

    if (currentTaskNumber === 3) {
        turnDebounceTimer = setTimeout(() => {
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
                document.getElementById('interim-speech-preview').innerText = "Je vous écoute... (Continuez votre exposé)";
            }
        }, 2500);
    } else {
        // Task 1 & Task 2: Wait 2.2 seconds of silence after candidate's last word before AI responds
        turnDebounceTimer = setTimeout(() => {
            commitStudentTurnNow();
        }, 2200);
    }
}

function commitStudentTurnNow() {
    clearTimeout(turnDebounceTimer);
    const fullTurnText = [pendingStudentBuffer, latestInterimSpeech].filter(Boolean).join(" ").trim();
    if (!fullTurnText) return;

    pendingStudentBuffer = "";
    latestInterimSpeech = "";
    conversationHistory.push({
        speaker: 'student',
        text: fullTurnText,
        timestamp: Math.round((Date.now() - sessionStartTime) / 1000)
    });

    renderTranscriptFeed();
    document.getElementById('interim-speech-preview').innerText = "Réponse enregistrée.";
    triggerExaminerTurn(fullTurnText, false);
}

function handleSilenceRelance() {
    // If there is any buffered speech not yet committed, commit it first
    if (pendingStudentBuffer.trim()) {
        commitStudentTurnNow();
        return;
    }
    console.log(">25s silence triggered. Requesting examiner relance...");
    triggerExaminerTurn("", true);
}

function sendFallbackSpeech() {
    const input = document.getElementById('text-fallback-input');
    const val = input.value.trim();
    if (!val) return;
    input.value = "";
    handleStudentSpeech(val);
}

function renderTranscriptFeed() {
    const feed = document.getElementById('transcript-feed');
    document.getElementById('turn-counter').innerText = `${conversationHistory.length} échange(s)`;

    feed.innerHTML = conversationHistory.map(item => {
        const isAI = item.speaker === 'ai';
        return `
            <div class="flex items-start space-x-2 ${isAI ? '' : 'justify-end'}">
                <div class="max-w-[85%] p-3 rounded-2xl ${isAI ? 'bg-blue-50/90 text-brand-950 border border-blue-100' : 'bg-brand-600 text-white'}">
                    <div class="text-[10px] font-bold uppercase tracking-wider mb-0.5 opacity-70">
                        ${isAI ? '👨‍🏫 Examinateur' : '👤 Vous'}
                    </div>
                    <div class="text-xs leading-relaxed font-medium">${item.text}</div>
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
    isPaused = !isPaused;
    const pauseBtnText = document.getElementById('pause-text');
    if (isPaused) {
        pauseBtnText.innerText = "Reprendre";
        speechEngine.synth.pause();
        document.getElementById('waveform-overlay').classList.remove('hidden');
    } else {
        pauseBtnText.innerText = "Pause";
        speechEngine.synth.resume();
        document.getElementById('waveform-overlay').classList.add('hidden');
    }
}

async function finishSpeakingSession() {
    clearInterval(examTimerInterval);
    clearInterval(prepTimerInterval);
    clearTimeout(turnDebounceTimer);

    // Flush any remaining buffered speech into transcript
    if (pendingStudentBuffer.trim()) {
        conversationHistory.push({
            speaker: 'student',
            text: pendingStudentBuffer.trim(),
            timestamp: Math.round((Date.now() - sessionStartTime) / 1000)
        });
        pendingStudentBuffer = "";
        renderTranscriptFeed();
    }

    const audioBlob = await speechEngine.stopAudio();
    const duration = Math.round((Date.now() - sessionStartTime) / 1000);

    let audioBase64 = null;
    if (audioBlob) {
        audioBase64 = await blobToBase64(audioBlob);
    }

    updateAIStatus("Évaluation officielle en cours...", "bg-purple-500 animate-spin");

    try {
        const res = await fetch('/api/speaking/finish', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: 2, // Hitesh Sharma
                topic_id: currentTopic ? currentTopic.id : 1,
                task_number: currentTaskNumber,
                mode: currentMode,
                duration_seconds: duration,
                transcript: conversationHistory,
                audio_base64: audioBase64
            })
        });

        const data = await res.json();
        // Redirect to report view
        window.location.href = `/report?session_id=${data.session_id}`;
    } catch (err) {
        console.error("Evaluation error:", err);
        alert("Une erreur est survenue lors de l'évaluation.");
    }
}

function blobToBase64(blob) {
    return new Promise((resolve) => {
        const reader = new FileReader();
        reader.onloadend = () => resolve(reader.result);
        reader.readAsDataURL(blob);
    });
}
