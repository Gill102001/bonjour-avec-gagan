// Web Speech Recognition & Audio Waveform Engine for TCF Canada Examiner
class TCFSpeechEngine {
    constructor(callbacks) {
        this.callbacks = callbacks || {};
        this.recognition = null;
        this.synth = window.speechSynthesis;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.turnRecorder = null;
        this.turnChunks = [];
        this.audioContext = null;
        this.analyser = null;
        this.micStream = null;
        this.canvas = null;
        this.canvasCtx = null;
        this.animationFrameId = null;

        this.silenceSeconds = 0;
        this.maxSilenceSeconds = (callbacks && callbacks.maxSilenceSeconds) ? Number(callbacks.maxSilenceSeconds) : 26;
        this.silenceInterval = null;
        this.isSpeakingAI = false;
        this.isPaused = false;
        this.aiCooldownUntil = 0;
        this.isSessionActive = false;
        this.recordedAudioBlob = null;
        this.cachedFrenchVoice = null;

        this.loadFrenchVoice();
        if (this.synth && typeof this.synth.onvoiceschanged !== 'undefined') {
            this.synth.onvoiceschanged = () => this.loadFrenchVoice();
        }
        this.initRecognition();
    }

    loadFrenchVoice() {
        if (!this.synth) return;
        const voices = this.synth.getVoices() || [];
        this.cachedFrenchVoice =
            voices.find(v => v.lang === 'fr-CA') ||
            voices.find(v => v.lang && v.lang.startsWith('fr')) ||
            voices.find(v => v.name && v.name.toLowerCase().includes('french')) ||
            null;
    }

    initRecognition() {
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRec) {
            this.recognition = new SpeechRec();
            this.recognition.lang = 'fr-FR'; // Fastest & most accurate French STT model in Chrome/Edge
            this.recognition.continuous = true;
            this.recognition.interimResults = true;
            this.recognition.maxAlternatives = 1;

            this.recognition.onstart = () => {
                if (this.callbacks.onMicStateChange) {
                    this.callbacks.onMicStateChange(true);
                }
            };

            this.recognition.onresult = (event) => {
                // Strictly ignore any audio while AI is speaking, paused, or within 220ms echo cooldown
                if (this.isSpeakingAI || this.isPaused || Date.now() < this.aiCooldownUntil) return;

                let interim = '';
                let final = '';

                for (let i = event.resultIndex; i < event.results.length; ++i) {
                    const transcriptChunk = event.results[i][0].transcript;
                    if (event.results[i].isFinal) {
                        final += transcriptChunk + ' ';
                    } else {
                        interim += transcriptChunk;
                    }
                }

                this.resetSilenceTimer();

                if (this.callbacks.onInterim) {
                    this.callbacks.onInterim((final + interim).trim());
                }

                if (final && final.trim().length > 0) {
                    if (this.callbacks.onStudentSpeech) {
                        this.callbacks.onStudentSpeech(final.trim());
                    }
                }
            };

            this.recognition.onerror = (e) => {
                if (e.error !== 'aborted' && e.error !== 'no-speech') {
                    console.warn("Speech recognition warning/error:", e.error);
                }
            };

            this.recognition.onend = () => {
                if (this.callbacks.onMicStateChange) {
                    this.callbacks.onMicStateChange(false);
                }
                // Restart recognition ONLY when session is active, unpaused, and AI is NOT speaking
                if (this.isSessionActive && !this.isPaused && !this.isSpeakingAI && Date.now() >= this.aiCooldownUntil) {
                    try { this.recognition.start(); } catch (err) {}
                }
            };
        } else {
            console.warn("Web Speech API not supported on this browser.");
        }
    }

    pause() {
        this.isPaused = true;
        if (this.synth) {
            try { this.synth.pause(); } catch (e) {}
        }
        if (this.recognition) {
            try { this.recognition.abort(); } catch (e) {}
        }
        if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
            try { this.mediaRecorder.pause(); } catch (e) {}
        }
        if (this.turnRecorder && this.turnRecorder.state === 'recording') {
            try { this.turnRecorder.pause(); } catch (e) {}
        }
    }

    resume() {
        this.isPaused = false;
        if (this.synth) {
            try { this.synth.resume(); } catch (e) {}
        }
        if (this.mediaRecorder && this.mediaRecorder.state === 'paused' && !this.isSpeakingAI) {
            try { this.mediaRecorder.resume(); } catch (e) {}
        }
        if (this.turnRecorder && this.turnRecorder.state === 'paused' && !this.isSpeakingAI) {
            try { this.turnRecorder.resume(); } catch (e) {}
        }
        if (this.recognition && this.isSessionActive && !this.isSpeakingAI && Date.now() >= this.aiCooldownUntil) {
            try { this.recognition.start(); } catch (e) {}
        }
    }

    startTurnRecorder() {
        if (!this.micStream || !this.isSessionActive || this.isPaused || this.isSpeakingAI) return;
        if (this.turnRecorder && this.turnRecorder.state === 'recording') return;
        try {
            this.turnChunks = [];
            this.turnRecorder = new MediaRecorder(this.micStream);
            this.turnRecorder.ondataavailable = (e) => {
                if (e.data && e.data.size > 0 && !this.isSpeakingAI) {
                    this.turnChunks.push(e.data);
                }
            };
            this.turnRecorder.start(500);
        } catch (e) {
            this.turnRecorder = null;
        }
    }

    async popTurnAudioBase64() {
        if (!this.turnRecorder || this.turnRecorder.state === 'inactive') {
            this.turnChunks = [];
            return null;
        }
        const rec = this.turnRecorder;
        this.turnRecorder = null;
        const blob = await new Promise((resolve) => {
            rec.onstop = () => {
                const chunks = this.turnChunks.slice();
                this.turnChunks = [];
                resolve(chunks.length ? new Blob(chunks, { type: 'audio/webm' }) : null);
            };
            try {
                rec.stop();
            } catch (e) {
                this.turnChunks = [];
                resolve(null);
            }
        });
        if (!blob || blob.size < 400) return null;
        return new Promise((resolve) => {
            const reader = new FileReader();
            reader.onloadend = () => resolve(reader.result);
            reader.onerror = () => resolve(null);
            reader.readAsDataURL(blob);
        });
    }

    async startAudio(canvasElement) {
        this.isSessionActive = true;
        this.isPaused = false;
        this.canvas = canvasElement;
        if (this.canvas) {
            this.canvasCtx = this.canvas.getContext('2d');
        }

        try {
            // Enable hardware echoCancellation + noiseSuppression so speaker audio does not echo into mic
            this.micStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            this.audioChunks = [];
            this.mediaRecorder = new MediaRecorder(this.micStream);
            this.mediaRecorder.ondataavailable = (e) => {
                if (e.data.size > 0 && !this.isSpeakingAI) this.audioChunks.push(e.data);
            };
            this.mediaRecorder.start(1000);

            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            this.audioContext = new AudioCtx();
            const source = this.audioContext.createMediaStreamSource(this.micStream);
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 256;
            source.connect(this.analyser);

            this.drawWaveform();
            this.startSilenceCounter();
        } catch (err) {
            console.error("Microphone access denied or error:", err);
            this.startSilenceCounter();
            if (this.callbacks.onError) {
                const msg = (typeof window.t === 'function')
                    ? window.t('spk_mic_error')
                    : "Microphone non disponible. Vous pouvez utiliser la saisie texte de secours.";
                this.callbacks.onError(msg);
            }
        }
    }

    drawWaveform() {
        if (!this.analyser || !this.canvasCtx || !this.canvas) return;
        const bufferLength = this.analyser.frequencyBinCount;
        const dataArray = new Uint8Array(bufferLength);

        const render = () => {
            if (!this.isSessionActive) return;
            this.animationFrameId = requestAnimationFrame(render);
            this.analyser.getByteFrequencyData(dataArray);

            const width = this.canvas.width;
            const height = this.canvas.height;
            this.canvasCtx.fillStyle = '#020617';
            this.canvasCtx.fillRect(0, 0, width, height);

            const barWidth = (width / bufferLength) * 2.2;
            let barHeight;
            let x = 0;
            let maxBin = 0;

            for (let i = 0; i < bufferLength; i++) {
                if (dataArray[i] > maxBin) maxBin = dataArray[i];
                barHeight = (dataArray[i] / 255) * height;
                if (!this.isSpeakingAI && !this.isPaused && dataArray[i] > 125) {
                    this.resetSilenceTimer();
                    this.canvasCtx.fillStyle = '#dc2626';
                } else {
                    this.canvasCtx.fillStyle = '#2563eb';
                }
                this.canvasCtx.fillRect(x, height - barHeight, barWidth, barHeight);
                x += barWidth + 1;
            }

            // Notify active vocal energy so AI never interrupts mid-sentence
            if (!this.isSpeakingAI && !this.isPaused && maxBin > 130 && this.callbacks.onVoiceActivity) {
                this.callbacks.onVoiceActivity();
            }
        };
        render();
    }

    startSilenceCounter() {
        clearInterval(this.silenceInterval);
        this.silenceSeconds = 0;
        this.silenceInterval = setInterval(() => {
            if (!this.isSessionActive || this.isSpeakingAI || this.isPaused) return;
            this.silenceSeconds += 1;

            if (this.callbacks.onSilenceTick) {
                this.callbacks.onSilenceTick(this.silenceSeconds, this.maxSilenceSeconds);
            }

            if (this.silenceSeconds >= this.maxSilenceSeconds) {
                this.silenceSeconds = 0;
                if (this.callbacks.onSilenceTriggered) {
                    this.callbacks.onSilenceTriggered();
                }
            }
        }, 1000);
    }

    resetSilenceTimer() {
        this.silenceSeconds = 0;
        if (this.callbacks.onSilenceTick) {
            this.callbacks.onSilenceTick(0, this.maxSilenceSeconds);
        }
    }

    speakFrench(text, onEndCallback) {
        // CRITICAL: Abort mic SpeechRecognition + pause recorders BEFORE AI speaks so AI's own voice is NEVER captured!
        this.isSpeakingAI = true;
        if (this.currentTtsAudio) {
            try { this.currentTtsAudio.pause(); this.currentTtsAudio.src = ''; } catch (e) {}
            this.currentTtsAudio = null;
        }
        if (this.recognition) {
            try { this.recognition.abort(); } catch (e) {}
        }
        if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
            try { this.mediaRecorder.pause(); } catch (e) {}
        }
        if (this.turnRecorder && this.turnRecorder.state !== 'inactive') {
            try { this.turnRecorder.stop(); } catch (e) {}
            this.turnRecorder = null;
        }
        this.turnChunks = [];
        if (this.callbacks.onMicStateChange) {
            this.callbacks.onMicStateChange(false);
        }

        let finished = false;
        const finishAISpeech = () => {
            if (finished) return;
            finished = true;
            this.currentTtsAudio = null;
            // Short 220ms cooldown (hardware echoCancellation handles tail) so candidate's opening words aren't lost
            this.aiCooldownUntil = Date.now() + 220;
            setTimeout(() => {
                this.isSpeakingAI = false;
                this.resetSilenceTimer();
                if (this.mediaRecorder && this.mediaRecorder.state === 'paused' && !this.isPaused) {
                    try { this.mediaRecorder.resume(); } catch (e) {}
                }
                this.startTurnRecorder();
                if (onEndCallback) onEndCallback();
                if (this.recognition && this.isSessionActive && !this.isPaused) {
                    try { this.recognition.start(); } catch (e) {}
                }
            }, 220);
        };

        const speakBrowserFallback = () => {
            if (!this.synth) {
                finishAISpeech();
                return;
            }
            this.synth.cancel();
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = 'fr-FR';
            utterance.rate = 0.96;
            utterance.pitch = 1.0;

            if (!this.cachedFrenchVoice) this.loadFrenchVoice();
            if (this.cachedFrenchVoice) {
                utterance.voice = this.cachedFrenchVoice;
            }
            utterance.onend = finishAISpeech;
            utterance.onerror = finishAISpeech;
            this.synth.speak(utterance);
        };

        // Try natural Neural French TTS from backend first; fall back seamlessly to browser voice
        const ttsUrl = `/api/speaking/tts?text=${encodeURIComponent((text || '').slice(0, 600))}`;
        fetch(ttsUrl)
            .then(res => {
                if (!res.ok) throw new Error('TTS unavailable');
                return res.blob();
            })
            .then(blob => {
                if (!this.isSessionActive) { finishAISpeech(); return; }
                const objUrl = URL.createObjectURL(blob);
                const audio = new Audio(objUrl);
                this.currentTtsAudio = audio;
                audio.onended = () => {
                    URL.revokeObjectURL(objUrl);
                    finishAISpeech();
                };
                audio.onerror = () => {
                    URL.revokeObjectURL(objUrl);
                    speakBrowserFallback();
                };
                audio.play().catch(() => {
                    URL.revokeObjectURL(objUrl);
                    speakBrowserFallback();
                });
            })
            .catch(() => speakBrowserFallback());
    }

    async stopAudio() {
        this.isSessionActive = false;
        clearInterval(this.silenceInterval);
        if (this.currentTtsAudio) {
            try { this.currentTtsAudio.pause(); this.currentTtsAudio.src = ''; } catch (e) {}
            this.currentTtsAudio = null;
        }
        if (this.synth) this.synth.cancel();
        if (this.recognition) {
            try { this.recognition.abort(); } catch (e) {}
        }
        if (this.turnRecorder && this.turnRecorder.state !== 'inactive') {
            try { this.turnRecorder.stop(); } catch (e) {}
            this.turnRecorder = null;
        }
        if (this.animationFrameId) cancelAnimationFrame(this.animationFrameId);

        if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
            return new Promise((resolve) => {
                this.mediaRecorder.onstop = () => {
                    this.recordedAudioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
                    if (this.micStream) {
                        this.micStream.getTracks().forEach(t => t.stop());
                    }
                    resolve(this.recordedAudioBlob);
                };
                this.mediaRecorder.stop();
            });
        }
        return null;
    }
}
