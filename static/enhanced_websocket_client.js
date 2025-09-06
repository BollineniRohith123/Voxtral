// ENHANCED VOXTRAL REAL-TIME SPEECH UNDERSTANDING CLIENT
// Ultra-Low Latency with Comprehensive Logging and One-Click Experience

class EnhancedVoxtralClient {
    constructor() {
        // Core state
        this.websocket = null;
        this.isActive = false;
        this.mediaRecorder = null;
        this.audioStream = null;
        this.audioContext = null;
        this.analyser = null;
        
        // Session management
        this.sessionId = this.generateSessionId();
        this.sessionStartTime = null;
        this.totalExchanges = 0;
        
        // Enhanced audio configuration for ultra-low latency
        this.audioConfig = {
            sampleRate: 16000,
            channels: 1,
            mimeType: 'audio/webm;codecs=opus',
            chunkSize: 250, // 250ms chunks for better real-time performance
            vadThreshold: 0.01, // Sensitive VAD threshold
            silenceThreshold: 300, // 300ms silence detection
            maxRecordingTime: 30000 // 30 seconds max per segment
        };
        
        // Advanced VAD state
        this.vadState = {
            isEnabled: false,
            speechDetected: false,
            silenceStart: null,
            speechStart: null,
            audioLevel: 0,
            speechFrames: 0,
            silenceFrames: 0,
            energyHistory: [],
            spectralCentroid: 0
        };
        
        // Performance tracking
        this.performance = {
            latencyHistory: [],
            audioProcessingTimes: [],
            modelInferenceTimes: [],
            totalLatencies: [],
            averageLatency: 0,
            sub200msCount: 0,
            totalResponses: 0
        };
        
        // Logging system
        this.logger = new EnhancedLogger(this.sessionId);
        
        // Permission state
        this.permissionState = {
            granted: false,
            denied: false,
            checking: false
        };
        
        // Initialize
        this.initializeUI();
        this.loadSystemInfo();
        this.startSessionTimer();
        
        this.logger.info('Enhanced Voxtral Client initialized', {
            sessionId: this.sessionId,
            audioConfig: this.audioConfig
        });
    }
    
    generateSessionId() {
        return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }
    
    initializeUI() {
        // Get DOM elements
        this.elements = {
            // Main controls
            callBtn: document.getElementById('call-btn'),
            disconnectBtn: document.getElementById('disconnect-btn'),
            clearSession: document.getElementById('clear-session'),
            testAudio: document.getElementById('test-audio'),
            advancedToggle: document.getElementById('advanced-toggle'),
            advancedPanel: document.getElementById('advanced-panel'),
            
            // Status indicators
            connectionStatus: document.getElementById('connection-status'),
            modelStatus: document.getElementById('model-status'),
            audioStatus: document.getElementById('audio-status'),
            speechStatus: document.getElementById('speech-status'),
            latencyStatus: document.getElementById('latency-status'),
            
            // Audio visualization
            audioLevelFill: document.getElementById('audio-level-fill'),
            audioLevelText: document.getElementById('audio-level-text'),
            speechIndicatorLight: document.getElementById('speech-indicator-light'),
            speechIndicatorText: document.getElementById('speech-indicator-text'),
            vadStatusText: document.getElementById('vad-status-text'),
            
            // Performance metrics
            currentLatency: document.getElementById('current-latency'),
            avgLatency: document.getElementById('avg-latency'),
            audioProcessingTime: document.getElementById('audio-processing-time'),
            modelInferenceTime: document.getElementById('model-inference-time'),
            contextMetric: document.getElementById('context-metric'),
            speedMetric: document.getElementById('speed-metric'),
            
            // Response display
            currentResponse: document.getElementById('current-response'),
            conversationHistory: document.getElementById('conversation-history'),
            clearConversation: document.getElementById('clear-conversation'),
            exportConversation: document.getElementById('export-conversation'),
            
            // Logging
            logsContainer: document.getElementById('logs-container'),
            logLevelFilter: document.getElementById('log-level-filter'),
            clearLogs: document.getElementById('clear-logs'),
            exportLogs: document.getElementById('export-logs'),
            
            // Session info
            sessionId: document.getElementById('session-id'),
            sessionStart: document.getElementById('session-start'),
            sessionDuration: document.getElementById('session-duration'),
            totalExchanges: document.getElementById('total-exchanges'),
            
            // Permission status
            permissionStatus: document.getElementById('permission-status'),
            
            // System info
            systemInfo: document.getElementById('system-info')
        };
        
        // Bind event listeners
        this.bindEventListeners();
        
        // Initialize UI state
        this.updateSessionInfo();
        this.updatePermissionStatus();
        this.updateCallButton();
        
        this.logger.debug('UI initialized', { elements: Object.keys(this.elements).length });
    }
    
    bindEventListeners() {
        // Main call button - one-click experience
        this.elements.callBtn?.addEventListener('click', () => this.handleCallButtonClick());
        
        // Advanced controls
        this.elements.disconnectBtn?.addEventListener('click', () => this.forceDisconnect());
        this.elements.clearSession?.addEventListener('click', () => this.clearSession());
        this.elements.testAudio?.addEventListener('click', () => this.testAudioSystem());
        this.elements.advancedToggle?.addEventListener('click', () => this.toggleAdvancedPanel());
        
        // Response controls
        this.elements.clearConversation?.addEventListener('click', () => this.clearConversation());
        this.elements.exportConversation?.addEventListener('click', () => this.exportConversation());
        
        // Log controls
        this.elements.logLevelFilter?.addEventListener('change', (e) => this.filterLogs(e.target.value));
        this.elements.clearLogs?.addEventListener('click', () => this.clearLogs());
        this.elements.exportLogs?.addEventListener('click', () => this.exportLogs());
        
        // Window events
        window.addEventListener('beforeunload', () => this.cleanup());
        window.addEventListener('online', () => this.handleNetworkChange(true));
        window.addEventListener('offline', () => this.handleNetworkChange(false));
        
        this.logger.debug('Event listeners bound');
    }
    
    async handleCallButtonClick() {
        this.logger.info('Call button clicked', { 
            currentState: this.isActive,
            permissionGranted: this.permissionState.granted 
        });
        
        if (this.isActive) {
            await this.endCall();
        } else {
            await this.startCall();
        }
    }
    
    async startCall() {
        try {
            this.logger.info('Starting call sequence');
            this.updateCallButton('connecting');
            
            // Step 1: Check and request microphone permission
            if (!await this.requestMicrophonePermission()) {
                this.logger.error('Microphone permission denied');
                this.updateCallButton('permission-denied');
                return;
            }
            
            // Step 2: Connect to WebSocket
            if (!await this.connectWebSocket()) {
                this.logger.error('WebSocket connection failed');
                this.updateCallButton('connection-failed');
                return;
            }
            
            // Step 3: Initialize audio system
            if (!await this.initializeAudioSystem()) {
                this.logger.error('Audio system initialization failed');
                this.updateCallButton('audio-failed');
                return;
            }
            
            // Step 4: Start recording
            if (!await this.startRecording()) {
                this.logger.error('Recording start failed');
                this.updateCallButton('recording-failed');
                return;
            }
            
            // Success - call is active
            this.isActive = true;
            this.sessionStartTime = new Date();
            this.updateCallButton('active');
            this.updateSessionInfo();
            
            this.logger.info('Call started successfully', {
                sessionId: this.sessionId,
                startTime: this.sessionStartTime
            });
            
        } catch (error) {
            this.logger.error('Call start failed', { error: error.message, stack: error.stack });
            this.updateCallButton('error');
            this.showErrorMessage('Failed to start call: ' + error.message);
        }
    }
    
    async endCall() {
        try {
            this.logger.info('Ending call');
            this.updateCallButton('disconnecting');
            
            // Stop recording
            await this.stopRecording();
            
            // Disconnect WebSocket
            await this.disconnectWebSocket();
            
            // Cleanup audio resources
            this.cleanupAudioResources();
            
            // Update state
            this.isActive = false;
            this.updateCallButton('idle');
            this.updateSessionInfo();
            
            this.logger.info('Call ended successfully');
            
        } catch (error) {
            this.logger.error('Call end failed', { error: error.message });
            this.updateCallButton('error');
        }
    }

    async requestMicrophonePermission() {
        if (this.permissionState.granted) {
            return true;
        }

        if (this.permissionState.checking) {
            return false;
        }

        this.permissionState.checking = true;
        this.updatePermissionStatus('requesting');

        try {
            this.logger.info('Requesting microphone permission');

            const stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    sampleRate: this.audioConfig.sampleRate,
                    channelCount: this.audioConfig.channels,
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            // Permission granted - clean up test stream
            stream.getTracks().forEach(track => track.stop());

            this.permissionState.granted = true;
            this.permissionState.denied = false;
            this.updatePermissionStatus('granted');

            this.logger.info('Microphone permission granted');
            return true;

        } catch (error) {
            this.permissionState.granted = false;
            this.permissionState.denied = true;
            this.updatePermissionStatus('denied');

            this.logger.error('Microphone permission denied', { error: error.message });
            this.showPermissionHelp();
            return false;

        } finally {
            this.permissionState.checking = false;
        }
    }

    async connectWebSocket() {
        return new Promise((resolve, reject) => {
            try {
                const wsUrl = this.getWebSocketURL();
                this.logger.info('Connecting to WebSocket', { url: wsUrl });

                this.websocket = new WebSocket(wsUrl);

                const timeout = setTimeout(() => {
                    this.logger.error('WebSocket connection timeout');
                    reject(new Error('Connection timeout'));
                }, 10000);

                this.websocket.onopen = () => {
                    clearTimeout(timeout);
                    this.logger.info('WebSocket connected successfully');
                    this.updateStatus('connection', 'connected', 'Connected');
                    resolve(true);
                };

                this.websocket.onmessage = (event) => {
                    this.handleWebSocketMessage(event);
                };

                this.websocket.onerror = (error) => {
                    clearTimeout(timeout);
                    this.logger.error('WebSocket error', { error });
                    reject(new Error('WebSocket connection failed'));
                };

                this.websocket.onclose = (event) => {
                    this.logger.info('WebSocket closed', {
                        code: event.code,
                        reason: event.reason,
                        wasClean: event.wasClean
                    });
                    this.handleWebSocketClose(event);
                };

            } catch (error) {
                this.logger.error('WebSocket setup failed', { error: error.message });
                reject(error);
            }
        });
    }

    async initializeAudioSystem() {
        try {
            this.logger.info('Initializing audio system');

            // Get audio stream
            this.audioStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    sampleRate: this.audioConfig.sampleRate,
                    channelCount: this.audioConfig.channels,
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            // Initialize audio context for VAD
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: this.audioConfig.sampleRate
            });

            // Create analyser for real-time audio analysis
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 256;
            this.analyser.smoothingTimeConstant = 0.3;

            // Connect audio stream to analyser
            const source = this.audioContext.createMediaStreamSource(this.audioStream);
            source.connect(this.analyser);

            // Start VAD monitoring
            this.vadState.isEnabled = true;
            this.startVADMonitoring();

            this.logger.info('Audio system initialized successfully');
            this.updateStatus('audio', 'ready', 'Ready');
            this.updateVADStatus('active');

            return true;

        } catch (error) {
            this.logger.error('Audio system initialization failed', { error: error.message });
            return false;
        }
    }

    async startRecording() {
        try {
            this.logger.info('Starting recording');

            // Determine best MIME type
            const mimeType = this.getBestMimeType();

            // Create MediaRecorder
            this.mediaRecorder = new MediaRecorder(this.audioStream, {
                mimeType: mimeType
            });

            // Handle data available
            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data && event.data.size > 0) {
                    this.handleAudioData(event.data);
                }
            };

            // Handle errors
            this.mediaRecorder.onerror = (error) => {
                this.logger.error('MediaRecorder error', { error: error.error });
            };

            // Start recording with small chunks for low latency
            this.mediaRecorder.start(this.audioConfig.chunkSize);

            this.updateStatus('audio', 'recording', 'Recording');
            this.logger.info('Recording started successfully', {
                mimeType,
                chunkSize: this.audioConfig.chunkSize
            });

            return true;

        } catch (error) {
            this.logger.error('Recording start failed', { error: error.message });
            return false;
        }
    }

    getBestMimeType() {
        const candidates = [
            'audio/webm;codecs=opus',
            'audio/webm',
            'audio/mp4',
            'audio/ogg;codecs=opus'
        ];

        for (const mimeType of candidates) {
            if (MediaRecorder.isTypeSupported(mimeType)) {
                this.logger.debug('Selected MIME type', { mimeType });
                return mimeType;
            }
        }

        this.logger.warn('No optimal MIME type found, using default');
        return '';
    }

    startVADMonitoring() {
        const monitor = () => {
            if (!this.vadState.isEnabled || !this.analyser) {
                return;
            }

            // Get frequency data
            const bufferLength = this.analyser.frequencyBinCount;
            const dataArray = new Uint8Array(bufferLength);
            this.analyser.getByteFrequencyData(dataArray);

            // Calculate audio level and speech detection
            const audioLevel = this.calculateAudioLevel(dataArray);
            const speechDetected = this.detectSpeech(dataArray, audioLevel);

            // Update VAD state
            this.vadState.audioLevel = audioLevel;
            this.vadState.speechDetected = speechDetected;

            // Update UI
            this.updateAudioVisualization(audioLevel, speechDetected);

            // Continue monitoring
            requestAnimationFrame(monitor);
        };

        monitor();
        this.logger.debug('VAD monitoring started');
    }

    calculateAudioLevel(dataArray) {
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) {
            sum += dataArray[i] * dataArray[i];
        }
        const rms = Math.sqrt(sum / dataArray.length);
        return Math.min(100, (rms / 128) * 100); // Normalize to 0-100%
    }

    detectSpeech(dataArray, audioLevel) {
        // Enhanced speech detection algorithm
        const energyThreshold = 15; // Adjustable threshold
        const spectralCentroid = this.calculateSpectralCentroid(dataArray);

        // Update history
        this.vadState.energyHistory.push(audioLevel);
        if (this.vadState.energyHistory.length > 10) {
            this.vadState.energyHistory.shift();
        }

        // Speech detection logic
        const hasEnergy = audioLevel > energyThreshold;
        const hasSpectralCharacteristics = spectralCentroid > 50 && spectralCentroid < 8000;
        const isConsistent = this.vadState.energyHistory.filter(e => e > energyThreshold).length >= 3;

        const speechDetected = hasEnergy && hasSpectralCharacteristics && isConsistent;

        // Update counters
        if (speechDetected) {
            this.vadState.speechFrames++;
            this.vadState.silenceFrames = 0;
            if (!this.vadState.speechStart) {
                this.vadState.speechStart = Date.now();
            }
        } else {
            this.vadState.silenceFrames++;
            if (this.vadState.speechFrames > 0) {
                this.vadState.speechStart = null;
            }
        }

        return speechDetected;
    }

    calculateSpectralCentroid(dataArray) {
        let numerator = 0;
        let denominator = 0;

        for (let i = 0; i < dataArray.length; i++) {
            const frequency = (i * this.audioConfig.sampleRate) / (2 * dataArray.length);
            const magnitude = dataArray[i];

            numerator += frequency * magnitude;
            denominator += magnitude;
        }

        return denominator > 0 ? numerator / denominator : 0;
    }

    // UI Update Methods
    updateCallButton(state = 'idle') {
        if (!this.elements.callBtn) return;

        const states = {
            idle: {
                text: 'Start Call',
                status: 'Click to begin real-time conversation',
                icon: '📞',
                className: 'btn btn-call',
                disabled: false
            },
            connecting: {
                text: 'Connecting...',
                status: 'Establishing connection',
                icon: '🔄',
                className: 'btn btn-call connecting',
                disabled: true
            },
            active: {
                text: 'End Call',
                status: 'Real-time conversation active',
                icon: '📞',
                className: 'btn btn-call active',
                disabled: false
            },
            disconnecting: {
                text: 'Ending...',
                status: 'Ending conversation',
                icon: '🔄',
                className: 'btn btn-call disconnecting',
                disabled: true
            },
            'permission-denied': {
                text: 'Permission Denied',
                status: 'Microphone access required',
                icon: '🚫',
                className: 'btn btn-call error',
                disabled: false
            },
            error: {
                text: 'Error - Retry',
                status: 'Click to retry connection',
                icon: '⚠️',
                className: 'btn btn-call error',
                disabled: false
            }
        };

        const config = states[state] || states.idle;

        this.elements.callBtn.className = config.className;
        this.elements.callBtn.disabled = config.disabled;

        const iconEl = this.elements.callBtn.querySelector('.call-icon');
        const textEl = this.elements.callBtn.querySelector('.call-text');
        const statusEl = this.elements.callBtn.querySelector('.call-status');

        if (iconEl) iconEl.textContent = config.icon;
        if (textEl) textEl.textContent = config.text;
        if (statusEl) statusEl.textContent = config.status;

        this.logger.debug('Call button updated', { state, config });
    }

    updateStatus(type, className, text) {
        const element = this.elements[type + 'Status'];
        if (element) {
            element.className = 'status ' + className;
            element.textContent = text;
        }
    }

    updatePermissionStatus(state = 'unknown') {
        if (!this.elements.permissionStatus) return;

        const states = {
            unknown: { icon: '🎤', text: 'Microphone access required', className: 'permission-unknown' },
            requesting: { icon: '🔄', text: 'Requesting microphone access...', className: 'permission-requesting' },
            granted: { icon: '✅', text: 'Microphone access granted', className: 'permission-granted' },
            denied: { icon: '❌', text: 'Microphone access denied', className: 'permission-denied' }
        };

        const config = states[state] || states.unknown;

        this.elements.permissionStatus.className = 'permission-status ' + config.className;

        const iconEl = this.elements.permissionStatus.querySelector('.permission-icon');
        const textEl = this.elements.permissionStatus.querySelector('.permission-text');

        if (iconEl) iconEl.textContent = config.icon;
        if (textEl) textEl.textContent = config.text;
    }

    updateAudioVisualization(audioLevel, speechDetected) {
        // Update audio level bar
        if (this.elements.audioLevelFill) {
            this.elements.audioLevelFill.style.width = audioLevel + '%';
            this.elements.audioLevelFill.className = 'audio-level-fill ' +
                (audioLevel > 50 ? 'high' : audioLevel > 20 ? 'medium' : 'low');
        }

        if (this.elements.audioLevelText) {
            this.elements.audioLevelText.textContent = Math.round(audioLevel) + '%';
        }

        // Update speech indicator
        if (this.elements.speechIndicatorLight) {
            this.elements.speechIndicatorLight.className = 'speech-light ' +
                (speechDetected ? 'active' : 'inactive');
        }

        if (this.elements.speechIndicatorText) {
            this.elements.speechIndicatorText.textContent = speechDetected ? 'Speaking...' : 'Listening...';
        }

        // Update status
        this.updateStatus('speech', speechDetected ? 'active' : 'waiting',
                         speechDetected ? 'Speaking' : 'Waiting');
    }

    updateVADStatus(state) {
        if (!this.elements.vadStatusText) return;

        const states = {
            initializing: 'VAD: Initializing...',
            active: 'VAD: Active',
            error: 'VAD: Error',
            disabled: 'VAD: Disabled'
        };

        this.elements.vadStatusText.textContent = states[state] || 'VAD: Unknown';
    }

    updateSessionInfo() {
        if (this.elements.sessionId) {
            this.elements.sessionId.textContent = this.sessionId;
        }

        if (this.elements.sessionStart && this.sessionStartTime) {
            this.elements.sessionStart.textContent = this.sessionStartTime.toLocaleTimeString();
        }

        if (this.elements.totalExchanges) {
            this.elements.totalExchanges.textContent = this.totalExchanges.toString();
        }

        // Update duration if session is active
        if (this.sessionStartTime && this.elements.sessionDuration) {
            const duration = Math.floor((Date.now() - this.sessionStartTime.getTime()) / 1000);
            const minutes = Math.floor(duration / 60);
            const seconds = duration % 60;
            this.elements.sessionDuration.textContent = `${minutes}:${seconds.toString().padStart(2, '0')}`;
        }
    }

    startSessionTimer() {
        setInterval(() => {
            if (this.sessionStartTime) {
                this.updateSessionInfo();
            }
        }, 1000);
    }

    // WebSocket Message Handling
    handleWebSocketMessage(event) {
        try {
            const startTime = performance.now();

            if (typeof event.data === 'string') {
                const data = JSON.parse(event.data);
                this.logger.info('WebSocket message received', { type: data.type || 'unknown', data });

                switch (data.type) {
                    case 'connection_established':
                    case 'connection':  // Backend sends 'connection' type
                        this.handleConnectionEstablished(data);
                        break;
                    case 'audio_feedback':
                        this.handleAudioFeedback(data);
                        break;
                    case 'understanding_response':
                    case 'understanding':  // Backend sends 'understanding' type
                        this.handleUnderstandingResponse(data, startTime);
                        break;
                    case 'error':
                        this.handleError(data);
                        break;
                    default:
                        this.logger.warn('Unknown message type', { data });
                }
            } else {
                this.logger.debug('Binary message received', { size: event.data.size });
            }

        } catch (error) {
            this.logger.error('Message handling failed', { error: error.message });
        }
    }

    handleConnectionEstablished(data) {
        this.logger.info('Connection established', data);
        this.updateStatus('connection', 'connected', 'Connected');

        if (data.model_status) {
            this.updateStatus('model', 'loaded', 'Loaded');
        }
    }

    handleAudioFeedback(data) {
        this.logger.debug('Audio feedback', data);

        // Update audio processing metrics
        if (data.processing_time_ms) {
            this.performance.audioProcessingTimes.push(data.processing_time_ms);
            this.updateMetric('audioProcessingTime', data.processing_time_ms + 'ms');
        }

        // Update speech detection status
        if (data.speech_detected !== undefined) {
            this.updateStatus('speech', data.speech_detected ? 'detected' : 'waiting',
                             data.speech_detected ? 'Speech Detected' : 'Waiting');
        }
    }

    handleUnderstandingResponse(data, startTime) {
        const endTime = performance.now();
        const totalLatency = endTime - startTime;

        this.logger.info('Understanding response received', {
            response: data.response,
            latency: totalLatency,
            processingTime: data.processing_time_ms
        });

        // Update performance metrics
        this.updatePerformanceMetrics(data, totalLatency);

        // Display response
        this.displayResponse(data);

        // Update conversation count
        this.totalExchanges++;
        this.updateSessionInfo();
    }

    handleError(data) {
        this.logger.error('Server error received', data);
        this.showErrorMessage(data.message || 'Unknown server error');
    }

    handleWebSocketClose(event) {
        this.updateStatus('connection', 'disconnected', 'Disconnected');

        if (!event.wasClean) {
            this.logger.warn('WebSocket closed unexpectedly', {
                code: event.code,
                reason: event.reason
            });

            // Attempt reconnection if call was active
            if (this.isActive) {
                this.attemptReconnection();
            }
        }
    }

    // Audio Data Handling
    handleAudioData(audioBlob) {
        if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) {
            this.logger.warn('Cannot send audio - WebSocket not ready');
            return;
        }

        const startTime = performance.now();

        this.logger.debug('Sending audio data', {
            size: audioBlob.size,
            type: audioBlob.type
        });

        // Send audio data to server
        this.websocket.send(audioBlob);

        // Track audio processing time
        const processingTime = performance.now() - startTime;
        this.performance.audioProcessingTimes.push(processingTime);
    }

    // Performance Metrics
    updatePerformanceMetrics(data, totalLatency) {
        // Update latency tracking
        this.performance.totalLatencies.push(totalLatency);
        this.performance.totalResponses++;

        if (totalLatency < 200) {
            this.performance.sub200msCount++;
        }

        // Calculate averages
        this.performance.averageLatency = this.performance.totalLatencies.reduce((a, b) => a + b, 0) / this.performance.totalLatencies.length;

        // Update UI metrics
        this.updateMetric('currentLatency', Math.round(totalLatency) + 'ms');
        this.updateMetric('avgLatency', Math.round(this.performance.averageLatency) + 'ms');

        if (data.processing_time_ms) {
            this.updateMetric('modelInferenceTime', data.processing_time_ms + 'ms');
        }

        const sub200Rate = (this.performance.sub200msCount / this.performance.totalResponses) * 100;
        this.updateMetric('speedMetric', Math.round(sub200Rate) + '%');

        this.updateMetric('contextMetric', this.totalExchanges.toString());

        // Update latency status
        const latencyClass = totalLatency < 200 ? 'excellent' :
                           totalLatency < 500 ? 'good' :
                           totalLatency < 1000 ? 'fair' : 'poor';
        this.updateStatus('latency', latencyClass, Math.round(totalLatency) + 'ms');
    }

    updateMetric(elementId, value) {
        const element = this.elements[elementId];
        if (element) {
            element.textContent = value;
        }
    }

    // Response Display
    displayResponse(data) {
        // Update current response with streaming effect
        this.streamResponse(data.response || 'No response');

        // Add to conversation history
        this.addToConversationHistory(data);
    }

    streamResponse(text) {
        const currentResponse = this.elements.currentResponse;
        if (!currentResponse) return;

        // Clear current response
        currentResponse.innerHTML = '<div class="response-status">Generating response...</div>';

        // Stream text character by character for effect
        let index = 0;
        const responseText = document.createElement('div');
        responseText.className = 'response-text';
        currentResponse.appendChild(responseText);

        const streamInterval = setInterval(() => {
            if (index < text.length) {
                responseText.textContent += text[index];
                index++;
            } else {
                clearInterval(streamInterval);
                currentResponse.innerHTML = `
                    <div class="response-status">Response complete</div>
                    <div class="response-text">${text}</div>
                `;
            }
        }, 20); // 20ms per character for smooth streaming
    }

    addToConversationHistory(data) {
        const history = this.elements.conversationHistory;
        if (!history) return;

        // Remove "no conversation" message if present
        const noConversation = history.querySelector('.no-conversation');
        if (noConversation) {
            noConversation.remove();
        }

        // Create conversation entry
        const entry = document.createElement('div');
        entry.className = 'conversation-entry';

        const timestamp = new Date().toLocaleTimeString();
        const latency = data.processing_time_ms ? `${data.processing_time_ms}ms` : 'N/A';

        entry.innerHTML = `
            <div class="conversation-header">
                <span class="conversation-time">${timestamp}</span>
                <span class="conversation-latency">${latency}</span>
            </div>
            <div class="conversation-response">${data.response || 'No response'}</div>
        `;

        // Add to top of history
        history.insertBefore(entry, history.firstChild);

        // Maintain history limit
        const entries = history.querySelectorAll('.conversation-entry');
        if (entries.length > 50) {
            entries[entries.length - 1].remove();
        }
    }

    // Utility Methods
    getWebSocketURL() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        return `${protocol}//${host}/ws/understand`;
    }

    async loadSystemInfo() {
        try {
            const response = await fetch('/health');
            const data = await response.json();

            this.logger.info('System info loaded', data);

            if (data.model_status === 'loaded') {
                this.updateStatus('model', 'loaded', 'Loaded');
            }

        } catch (error) {
            this.logger.error('Failed to load system info', { error: error.message });
        }
    }

    // Event Handlers
    toggleAdvancedPanel() {
        const panel = this.elements.advancedPanel;
        if (panel) {
            panel.classList.toggle('hidden');
        }
    }

    async forceDisconnect() {
        this.logger.info('Force disconnect requested');
        await this.endCall();
    }

    clearSession() {
        this.logger.info('Session cleared');
        this.sessionId = this.generateSessionId();
        this.sessionStartTime = null;
        this.totalExchanges = 0;
        this.performance = {
            latencyHistory: [],
            audioProcessingTimes: [],
            modelInferenceTimes: [],
            totalLatencies: [],
            averageLatency: 0,
            sub200msCount: 0,
            totalResponses: 0
        };
        this.updateSessionInfo();
        this.clearConversation();
    }

    clearConversation() {
        const history = this.elements.conversationHistory;
        if (history) {
            history.innerHTML = '<p class="no-conversation">Start a call to begin your real-time conversation.</p>';
        }

        const currentResponse = this.elements.currentResponse;
        if (currentResponse) {
            currentResponse.innerHTML = '<div class="response-status">Ready for conversation...</div>';
        }
    }

    exportConversation() {
        const entries = document.querySelectorAll('.conversation-entry');
        const conversationText = Array.from(entries).map(entry => {
            const time = entry.querySelector('.conversation-time')?.textContent || '';
            const latency = entry.querySelector('.conversation-latency')?.textContent || '';
            const response = entry.querySelector('.conversation-response')?.textContent || '';
            return `[${time}] (${latency}) ${response}`;
        }).reverse().join('\n\n');

        const blob = new Blob([conversationText], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `voxtral-conversation-${this.sessionId}.txt`;
        a.click();
        URL.revokeObjectURL(url);
    }

    async testAudioSystem() {
        this.logger.info('Testing audio system');

        try {
            // Test microphone access
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            stream.getTracks().forEach(track => track.stop());

            this.showSuccessMessage('Audio system test passed');
            this.logger.info('Audio system test successful');

        } catch (error) {
            this.showErrorMessage('Audio system test failed: ' + error.message);
            this.logger.error('Audio system test failed', { error: error.message });
        }
    }

    filterLogs(level) {
        this.logger.setFilter(level);
    }

    clearLogs() {
        const container = this.elements.logsContainer;
        if (container) {
            container.innerHTML = '<p class="log-entry info">Logs cleared</p>';
        }
        this.logger.logs = [];
    }

    exportLogs() {
        this.logger.exportLogs();
    }

    // Error and Success Messages
    showErrorMessage(message) {
        this.showMessage(message, 'error');
    }

    showSuccessMessage(message) {
        this.showMessage(message, 'success');
    }

    showMessage(message, type = 'info') {
        // Create toast notification
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;

        document.body.appendChild(toast);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 5000);
    }

    showPermissionHelp() {
        const helpMessage = `
            Microphone permission is required for real-time conversation.

            To enable:
            1. Click the microphone icon in your browser's address bar
            2. Select "Allow" for microphone access
            3. Refresh the page and try again

            Or check your browser settings for microphone permissions.
        `;

        this.showErrorMessage(helpMessage);
    }

    // Network and Reconnection
    handleNetworkChange(isOnline) {
        if (isOnline) {
            this.logger.info('Network connection restored');
            if (this.isActive && (!this.websocket || this.websocket.readyState !== WebSocket.OPEN)) {
                this.attemptReconnection();
            }
        } else {
            this.logger.warn('Network connection lost');
            this.updateStatus('connection', 'disconnected', 'Network Lost');
        }
    }

    async attemptReconnection() {
        this.logger.info('Attempting reconnection');

        try {
            await this.connectWebSocket();
            this.logger.info('Reconnection successful');
        } catch (error) {
            this.logger.error('Reconnection failed', { error: error.message });

            // Retry after delay
            setTimeout(() => {
                if (this.isActive) {
                    this.attemptReconnection();
                }
            }, 5000);
        }
    }

    // Cleanup
    async stopRecording() {
        if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
            this.mediaRecorder.stop();
            this.logger.info('Recording stopped');
        }
    }

    async disconnectWebSocket() {
        if (this.websocket) {
            this.websocket.close();
            this.websocket = null;
            this.logger.info('WebSocket disconnected');
        }
    }

    cleanupAudioResources() {
        // Stop VAD monitoring
        this.vadState.isEnabled = false;

        // Close audio context
        if (this.audioContext && this.audioContext.state !== 'closed') {
            this.audioContext.close();
            this.audioContext = null;
        }

        // Stop audio stream
        if (this.audioStream) {
            this.audioStream.getTracks().forEach(track => track.stop());
            this.audioStream = null;
        }

        this.logger.info('Audio resources cleaned up');
    }

    cleanup() {
        this.logger.info('Cleaning up client');
        this.cleanupAudioResources();
        this.disconnectWebSocket();
    }
}

// Enhanced Logger Class
class EnhancedLogger {
    constructor(sessionId) {
        this.sessionId = sessionId;
        this.logs = [];
        this.maxLogs = 1000;
        this.currentFilter = 'all';
    }

    log(level, message, data = null) {
        const timestamp = new Date();
        const logEntry = {
            timestamp,
            level,
            message,
            data,
            sessionId: this.sessionId
        };

        this.logs.push(logEntry);

        // Maintain log limit
        if (this.logs.length > this.maxLogs) {
            this.logs.shift();
        }

        // Display in UI
        this.displayLog(logEntry);

        // Console output
        const consoleMethod = level === 'error' ? 'error' :
                             level === 'warn' ? 'warn' :
                             level === 'debug' ? 'debug' : 'log';

        console[consoleMethod](`[${level.toUpperCase()}] ${message}`, data || '');
    }

    debug(message, data) { this.log('debug', message, data); }
    info(message, data) { this.log('info', message, data); }
    warn(message, data) { this.log('warn', message, data); }
    error(message, data) { this.log('error', message, data); }

    displayLog(logEntry) {
        const container = document.getElementById('logs-container');
        if (!container) return;

        // Check filter
        if (this.currentFilter !== 'all' && this.currentFilter !== logEntry.level) {
            return;
        }

        const logElement = document.createElement('div');
        logElement.className = `log-entry ${logEntry.level}`;

        const timeStr = logEntry.timestamp.toLocaleTimeString();
        const dataStr = logEntry.data ? ` | ${JSON.stringify(logEntry.data)}` : '';

        logElement.innerHTML = `
            <span class="log-time">[${timeStr}]</span>
            <span class="log-level">[${logEntry.level.toUpperCase()}]</span>
            <span class="log-message">${logEntry.message}</span>
            <span class="log-data">${dataStr}</span>
        `;

        container.insertBefore(logElement, container.firstChild);

        // Maintain display limit
        const logElements = container.querySelectorAll('.log-entry');
        if (logElements.length > 100) {
            logElements[logElements.length - 1].remove();
        }
    }

    setFilter(filter) {
        this.currentFilter = filter;
        this.refreshDisplay();
    }

    refreshDisplay() {
        const container = document.getElementById('logs-container');
        if (!container) return;

        container.innerHTML = '';

        // Re-display filtered logs
        this.logs.slice(-100).reverse().forEach(logEntry => {
            if (this.currentFilter === 'all' || this.currentFilter === logEntry.level) {
                this.displayLog(logEntry);
            }
        });
    }

    exportLogs() {
        const logsText = this.logs.map(entry => {
            const timeStr = entry.timestamp.toISOString();
            const dataStr = entry.data ? ` | ${JSON.stringify(entry.data)}` : '';
            return `[${timeStr}] [${entry.level.toUpperCase()}] ${entry.message}${dataStr}`;
        }).join('\n');

        const blob = new Blob([logsText], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `voxtral-logs-${this.sessionId}.txt`;
        a.click();
        URL.revokeObjectURL(url);
    }
}

// Initialize the enhanced client when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.voxtralClient = new EnhancedVoxtralClient();
});
