// Web Speech Recognition & Audio Waveform Engine for TCF Canada Examiner
class TCFSpeechEngine {
    constructor(callbacks) {
        this.callbacks = callbacks || {}; // onStudentSpeech, onSilenceTick, onSilenceTriggered
        this.recognition = null;
        this.synth = window.speechSynthesis;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.audioContext = null;
        this.analyser = null;
        this.micStream = null;
        this.canvas = null;
        this.canvasCtx = null;
        this.animationFrameId = null;

        this.silenceSeconds = 0;
        this.maxSilenceSeconds = 26; // More-than-25-seconds rule
        this.silenceInterval = null;
        this.isSpeakingAI = false;
        this.isSessionActive = false;
        this.recordedAudioBlob = null;

        this.initRecognition();
    }

    initRecognition() {
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRec) {
            this.recognition = new SpeechRec();
            this.recognition.lang = 'fr-CA'; // French Canadian / International
            this.recognition.continuous = true;
            this.recognition.interimResults = true;

            this.recognition.onresult = (event) => {
                if (this.isSpeakingAI) return; // Don't transcribe examiner's own voice
                let interim = '';
                let final = '';

                for (let i = event.resultIndex; i < event.results.length; ++i) {
                    if (event.results[i].isFinal) {
                        final += event.results[i][0].transcript;
                    } else {
                        interim += event.results[i][0].transcript;
                    }
                }

                // Reset silence timer on any detected voice
                this.resetSilenceTimer();

                if (this.callbacks.onInterim) {
                    this.callbacks.onInterim(interim || final);
                }

                if (final && final.trim().length > 0) {
                    if (this.callbacks.onStudentSpeech) {
                        this.callbacks.onStudentSpeech(final.trim());
                    }
                }
            };

            this.recognition.onerror = (e) => {
                console.warn("Speech recognition warning/error:", e.error);
            };

            this.recognition.onend = () => {
                // Keep listening if session is still active and AI isn't speaking
                if (this.isSessionActive && !this.isSpeakingAI) {
                    try { this.recognition.start(); } catch (err) {}
                }
            };
        } else {
            console.warn("Web Speech API not supported on this browser.");
        }
    }

    async startAudio(canvasElement) {
        this.isSessionActive = true;
        this.canvas = canvasElement;
        if (this.canvas) {
            this.canvasCtx = this.canvas.getContext('2d');
        }

        try {
            this.micStream = await navigator.mediaDevices.getUserMedia({ audio: true });
            
            // Setup MediaRecorder to save audio
            this.audioChunks = [];
            this.mediaRecorder = new MediaRecorder(this.micStream);
            this.mediaRecorder.ondataavailable = (e) => {
                if (e.data.size > 0) this.audioChunks.push(e.data);
            };
            this.mediaRecorder.start(1000);

            // Setup Waveform Visualizer
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            this.audioContext = new AudioCtx();
            const source = this.audioContext.createMediaStreamSource(this.micStream);
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 256;
            source.connect(this.analyser);

            this.drawWaveform();

            // Start Speech Recognition
            if (this.recognition) {
                try { this.recognition.start(); } catch (e) {}
            }

            // Start 15s Silence Detection Interval
            this.startSilenceCounter();

        } catch (err) {
            console.error("Microphone access denied or error:", err);
            if (this.callbacks.onError) {
                this.callbacks.onError("Microphone non disponible. Vous pouvez utiliser la saisie texte de secours.");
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

            for (let i = 0; i < bufferLength; i++) {
                barHeight = (dataArray[i] / 255) * height;

                // Color gradient (Blue to Crimson)
                if (dataArray[i] > 140) {
                    this.resetSilenceTimer(); // Activity detected
                    this.canvasCtx.fillStyle = '#dc2626'; // Active speaking red
                } else {
                    this.canvasCtx.fillStyle = '#2563eb'; // Blue
                }

                this.canvasCtx.fillRect(x, height - barHeight, barWidth, barHeight);
                x += barWidth + 1;
            }
        };
        render();
    }

    startSilenceCounter() {
        clearInterval(this.silenceInterval);
        this.silenceSeconds = 0;
        this.silenceInterval = setInterval(() => {
            if (!this.isSessionActive || this.isSpeakingAI) return;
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
        if (!this.synth) {
            if (onEndCallback) onEndCallback();
            return;
        }

        this.synth.cancel(); // Stop any pending speech
        this.isSpeakingAI = true;

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = 'fr-CA';
        utterance.rate = 0.95; // Clear examiner pacing
        utterance.pitch = 1.0;

        // Try to find a French voice
        const voices = this.synth.getVoices();
        const frenchVoice = voices.find(v => v.lang.startsWith('fr') || v.name.toLowerCase().includes('french'));
        if (frenchVoice) {
            utterance.voice = frenchVoice;
        }

        utterance.onend = () => {
            this.isSpeakingAI = false;
            this.resetSilenceTimer();
            if (onEndCallback) onEndCallback();
            // Resume recognition after AI finishes speaking
            if (this.recognition && this.isSessionActive) {
                try { this.recognition.start(); } catch (e) {}
            }
        };

        utterance.onerror = () => {
            this.isSpeakingAI = false;
            if (onEndCallback) onEndCallback();
        };

        this.synth.speak(utterance);
    }

    async stopAudio() {
        this.isSessionActive = false;
        clearInterval(this.silenceInterval);
        if (this.synth) this.synth.cancel();
        if (this.recognition) {
            try { this.recognition.stop(); } catch (e) {}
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
