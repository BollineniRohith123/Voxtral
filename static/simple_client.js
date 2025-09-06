class SimpleVoxtralClient {
    constructor() {
        this.websocket = null;
        this.isActive = false;
        this.mediaRecorder = null;
        this.audioStream = null;
        this.audioContext = null;
        this.analyser = null;
        this.sessionStartTime = null;
        
        // FIXED: WAV audio configuration that works with backend
        this.audioConfig = {
            sampleRate: 16000,
            channels: 1,
            mimeType: 'audio/wav',  // FIXED: Use WAV format
            chunkSize: 2000, // 2000ms chunks for complete WAV files
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true
        };

        // Track recording state
        this.isRecording = false;
        this.audioChunks = [];
        this.recordingStartTime = null;
        
        // UI elements
        this.elements = {
            callButton: document.getElementById('call-button'),
            statusText: document.getElementById('status-text'),
            responseText: document.getElementById('response-text'),
            audioLevelFill: document.getElementById('audio-level-fill'),
            connectionIndicator: document.getElementById('connection-indicator'),
            errorMessage: document.getElementById('error-message'),
            responseTime: document.getElementById('response-time'),
            audioQuality: document.getElementById('audio-quality'),
            sessionTime: document.getElementById('session-time')
        };
        
        this.initializeEventListeners();
        this.startSessionTimer();
    }
    
    initializeEventListeners() {
        this.elements.callButton.addEventListener('click', () => {
            if (this.isActive) {
                this.stopCall();
            } else {
                this.startCall();
            }
        });
    }
    
    async startCall() {
        try {
            this.updateStatus('Connecting...', 'connecting');
            this.hideError();
            
            // Request microphone permission
            if (!await this.requestMicrophonePermission()) {
                this.showError('Microphone permission denied');
                this.updateStatus('Click the button to start talking', 'idle');
                return;
            }
            
            // Connect to WebSocket
            if (!await this.connectWebSocket()) {
                this.showError('Failed to connect to server');
                this.updateStatus('Click the button to start talking', 'idle');
                return;
            }
            
            // Initialize audio system
            if (!await this.initializeAudioSystem()) {
                this.showError('Failed to initialize audio system');
                this.updateStatus('Click the button to start talking', 'idle');
                return;
            }
            
            // Start recording
            if (!await this.startRecording()) {
                this.showError('Failed to start recording');
                this.updateStatus('Click the button to start talking', 'idle');
                return;
            }
            
            this.isActive = true;
            this.sessionStartTime = Date.now();
            this.updateStatus('Listening... Speak now', 'recording');
            this.elements.connectionIndicator.classList.add('connected');
            
        } catch (error) {
            console.error('Start call error:', error);
            this.showError('Failed to start call: ' + error.message);
            this.updateStatus('Click the button to start talking', 'idle');
        }
    }
    
    async stopCall() {
        try {
            this.isActive = false;

            // Stop recording
            if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
                this.mediaRecorder.stop();
            }

            // Stop audio stream
            if (this.audioStream) {
                this.audioStream.getTracks().forEach(track => track.stop());
                this.audioStream = null;
            }

            // Close WebSocket
            if (this.websocket) {
                this.websocket.close();
                this.websocket = null;
            }

            // Close audio context
            if (this.audioContext) {
                await this.audioContext.close();
                this.audioContext = null;
            }

            this.updateStatus('Click the button to start talking', 'idle');
            this.elements.connectionIndicator.classList.remove('connected');
            this.elements.audioLevelFill.style.width = '0%';

        } catch (error) {
            console.error('Stop call error:', error);
        }
    }
    
    async requestMicrophonePermission() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            stream.getTracks().forEach(track => track.stop());
            return true;
        } catch (error) {
            console.error('Microphone permission error:', error);
            return false;
        }
    }
    
    async connectWebSocket() {
        return new Promise((resolve) => {
            try {
                const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
                const host = window.location.host;
                const wsUrl = `${protocol}//${host}/ws/understand`;
                
                this.websocket = new WebSocket(wsUrl);
                
                this.websocket.onopen = () => {
                    console.log('WebSocket connected');
                    resolve(true);
                };
                
                this.websocket.onmessage = (event) => {
                    this.handleWebSocketMessage(event);
                };
                
                this.websocket.onerror = (error) => {
                    console.error('WebSocket error:', error);
                    resolve(false);
                };
                
                this.websocket.onclose = () => {
                    console.log('WebSocket disconnected');
                    this.elements.connectionIndicator.classList.remove('connected');
                };
                
                // Timeout after 5 seconds
                setTimeout(() => resolve(false), 5000);
                
            } catch (error) {
                console.error('WebSocket connection error:', error);
                resolve(false);
            }
        });
    }
    
    async initializeAudioSystem() {
        try {
            // WebRTC-optimized audio constraints
            const audioConstraints = {
                audio: {
                    sampleRate: this.audioConfig.sampleRate,
                    channelCount: this.audioConfig.channels,
                    echoCancellation: this.audioConfig.echoCancellation,
                    noiseSuppression: this.audioConfig.noiseSuppression,
                    autoGainControl: this.audioConfig.autoGainControl,
                    latency: this.audioConfig.latency,
                    // Additional WebRTC optimizations
                    googEchoCancellation: true,
                    googAutoGainControl: true,
                    googNoiseSuppression: true,
                    googHighpassFilter: true,
                    googTypingNoiseDetection: true,
                    googAudioMirroring: false
                }
            };

            // Get optimized audio stream
            this.audioStream = await navigator.mediaDevices.getUserMedia(audioConstraints);

            // Initialize audio context with optimal settings
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: this.audioConfig.sampleRate,
                latencyHint: 'interactive' // Optimize for low latency
            });

            // Create audio processing chain
            const source = this.audioContext.createMediaStreamSource(this.audioStream);
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 256;
            this.analyser.smoothingTimeConstant = 0.3; // Responsive but stable
            source.connect(this.analyser);

            // Start audio level monitoring
            this.startAudioLevelMonitoring();

            return true;

        } catch (error) {
            console.error('Audio system initialization error:', error);
            return false;
        }
    }
    
    async startRecording() {
        try {
            // Determine best MIME type that backend can handle
            const mimeType = this.getBestMimeType();
            console.log('Using MIME type:', mimeType);

            // COMPLETELY FIXED: Configuration for complete audio files
            const recorderOptions = {
                mimeType: mimeType
            };

            // Create MediaRecorder with working settings
            this.mediaRecorder = new MediaRecorder(this.audioStream, recorderOptions);

            // FIXED: Simple direct audio sending that works
            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data && event.data.size > 0) {
                    console.log(`🎤 Audio chunk captured: ${event.data.size} bytes`);
                    this.sendAudioChunk(event.data);
                }
            };

            this.mediaRecorder.onstop = () => {
                console.log('Recording stopped');
            };

            // Error handling
            this.mediaRecorder.onerror = (error) => {
                console.error('MediaRecorder error:', error);
                this.showError('Recording error: ' + error.error);
            };

            // Handle recording state changes
            this.mediaRecorder.onstart = () => {
                console.log('Recording started successfully');
            };

            // FIXED: Start simple chunk-based recording
            this.mediaRecorder.start(this.audioConfig.chunkSize);
            console.log(`🎤 Started recording with ${this.audioConfig.chunkSize}ms chunks`);

            return true;

        } catch (error) {
            console.error('Recording start error:', error);
            return false;
        }
    }
    
    getBestMimeType() {
        // FIXED: Use WebM since MediaRecorder doesn't support WAV
        const candidates = [
            'audio/webm;codecs=opus',  // Best supported format
            'audio/webm',              // Fallback WebM
            'audio/ogg;codecs=opus',   // Alternative Opus
            'audio/mp4'                // Last resort
        ];

        for (const mimeType of candidates) {
            if (MediaRecorder.isTypeSupported(mimeType)) {
                console.log(`✅ Selected MIME type: ${mimeType}`);
                return mimeType;
            }
        }

        console.warn('⚠️ No supported MIME type found, using WebM fallback');
        return 'audio/webm';
    }
    


    sendAudioChunk(audioBlob) {
        if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) {
            console.warn('⚠️ WebSocket not ready, dropping audio chunk');
            return;
        }

        // Send audio chunk directly to server
        try {
            this.websocket.send(audioBlob);
            console.log(`📤 Sent audio chunk: ${audioBlob.size} bytes`);

        } catch (error) {
            console.error('❌ Failed to send audio chunk:', error);
            this.showError('Failed to send audio data');
        }
    }
    
    handleWebSocketMessage(event) {
        try {
            if (typeof event.data === 'string') {
                const data = JSON.parse(event.data);
                console.log('Received message:', data.type, data);

                switch (data.type) {
                    case 'connection_established':
                    case 'connection':
                        console.log('Connected to Voxtral service');
                        this.elements.statusText.textContent = 'Connected! Start speaking...';
                        break;

                    case 'audio_feedback':
                        console.log('Audio feedback:', data);
                        // Update audio quality indicator
                        if (data.speech_detected) {
                            this.elements.audioQuality.textContent = 'Speech';
                            this.elements.audioQuality.className = 'metric-value fast';
                            this.elements.statusText.textContent = 'Speech detected - processing...';
                        } else if (data.audio_received) {
                            this.elements.audioQuality.textContent = 'Received';
                            this.elements.audioQuality.className = 'metric-value';
                        }
                        break;

                    case 'understanding_response':
                    case 'understanding':
                        console.log('Understanding response:', data);
                        this.handleUnderstandingResponse(data);
                        break;

                    case 'error':
                        console.error('Server error:', data);
                        this.showError('Server error: ' + data.error);
                        break;

                    default:
                        console.warn('Unknown message type:', data.type);
                }
            }
        } catch (error) {
            console.error('Message handling error:', error);
        }
    }
    
    handleUnderstandingResponse(data) {
        console.log('Processing understanding response:', data);

        // Update response text - THIS IS THE MAIN FUNCTIONALITY
        if (data.response) {
            this.elements.responseText.textContent = data.response;
            this.elements.responseText.classList.remove('empty');
            this.elements.statusText.textContent = 'Response received! Keep speaking...';
            console.log('✅ RESPONSE DISPLAYED:', data.response);
        }

        // Show transcription if available
        if (data.transcription) {
            console.log('Transcription:', data.transcription);
        }

        // Update response time
        if (data.response_time_ms) {
            const responseTime = Math.round(data.response_time_ms);
            this.elements.responseTime.textContent = responseTime + 'ms';

            if (responseTime < 200) {
                this.elements.responseTime.className = 'metric-value fast';
            } else if (responseTime < 500) {
                this.elements.responseTime.className = 'metric-value';
            } else {
                this.elements.responseTime.className = 'metric-value slow';
            }
        }

        // Update audio quality
        if (data.speech_quality !== undefined) {
            const quality = Math.round(data.speech_quality * 100);
            this.elements.audioQuality.textContent = quality + '%';

            if (quality > 70) {
                this.elements.audioQuality.className = 'metric-value fast';
            } else if (quality > 40) {
                this.elements.audioQuality.className = 'metric-value';
            } else {
                this.elements.audioQuality.className = 'metric-value slow';
            }
        }
    }
    
    startAudioLevelMonitoring() {
        let speechDetectionBuffer = [];
        const speechThreshold = 30; // Minimum level for speech detection
        const bufferSize = 10; // Number of samples to average

        const monitor = () => {
            if (!this.analyser || !this.isActive) {
                return;
            }

            const bufferLength = this.analyser.frequencyBinCount;
            const dataArray = new Uint8Array(bufferLength);
            this.analyser.getByteFrequencyData(dataArray);

            // Calculate audio level with better algorithm
            const sum = dataArray.reduce((a, b) => a + b, 0);
            const average = sum / bufferLength;
            const level = Math.min(100, (average / 128) * 100);

            // Smooth the audio level display
            speechDetectionBuffer.push(level);
            if (speechDetectionBuffer.length > bufferSize) {
                speechDetectionBuffer.shift();
            }

            const smoothedLevel = speechDetectionBuffer.reduce((a, b) => a + b, 0) / speechDetectionBuffer.length;

            // Update audio level display with smoothed value
            this.elements.audioLevelFill.style.width = smoothedLevel + '%';

            // Update status based on speech detection
            if (smoothedLevel > speechThreshold) {
                this.elements.statusText.textContent = 'Listening... Speech detected';
                this.elements.audioQuality.textContent = 'Active';
                this.elements.audioQuality.className = 'metric-value fast';
            } else {
                this.elements.statusText.textContent = 'Listening... Waiting for speech';
                this.elements.audioQuality.textContent = 'Quiet';
                this.elements.audioQuality.className = 'metric-value';
            }

            requestAnimationFrame(monitor);
        };

        monitor();
    }
    
    startSessionTimer() {
        setInterval(() => {
            if (this.sessionStartTime) {
                const elapsed = Date.now() - this.sessionStartTime;
                const minutes = Math.floor(elapsed / 60000);
                const seconds = Math.floor((elapsed % 60000) / 1000);
                this.elements.sessionTime.textContent = 
                    `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
            }
        }, 1000);
    }
    
    updateStatus(text, state) {
        this.elements.statusText.textContent = text;
        this.elements.callButton.className = `call-button ${state}`;
        
        // Update button icon
        switch (state) {
            case 'idle':
                this.elements.callButton.textContent = '📞';
                break;
            case 'connecting':
                this.elements.callButton.textContent = '⏳';
                break;
            case 'recording':
                this.elements.callButton.textContent = '🛑';
                break;
        }
    }
    
    showError(message) {
        this.elements.errorMessage.textContent = message;
        this.elements.errorMessage.style.display = 'block';
    }
    
    hideError() {
        this.elements.errorMessage.style.display = 'none';
    }
}

// Initialize client when page loads
document.addEventListener('DOMContentLoaded', () => {
    try {
        window.voxtralClient = new SimpleVoxtralClient();
        console.log('Simple Voxtral client initialized');
    } catch (error) {
        console.error('Failed to initialize Voxtral client:', error);
    }
});
