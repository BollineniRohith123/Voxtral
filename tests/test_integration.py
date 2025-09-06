# Comprehensive Integration Tests for Voxtral Speech-to-Speech Agent
import pytest
import asyncio
import json
import time
import tempfile
import os
from unittest.mock import Mock, patch, AsyncMock
import numpy as np

# Import the components to test
from src.model_loader import VoxtralUnderstandingManager
from src.audio_processor import UnderstandingAudioProcessor
from src.conversation_manager import ConversationManager
from src.websocket_handler import WebSocketManager

class TestVoxtralIntegration:
    """Integration tests for the complete ASR+LLM pipeline"""
    
    @pytest.fixture
    async def model_manager(self):
        """Create a mock model manager for testing"""
        manager = VoxtralUnderstandingManager(device="cpu")
        # Mock the model loading to avoid actual model download
        manager.is_loaded = True
        manager.model = Mock()
        manager.processor = Mock()
        return manager
    
    @pytest.fixture
    def audio_processor(self):
        """Create audio processor for testing"""
        return UnderstandingAudioProcessor(
            sample_rate=16000,
            channels=1,
            gap_threshold_ms=300
        )
    
    @pytest.fixture
    def conversation_manager(self):
        """Create conversation manager for testing"""
        return ConversationManager(max_turns=10, context_window_minutes=5)
    
    @pytest.fixture
    def websocket_manager(self):
        """Create WebSocket manager for testing"""
        return WebSocketManager()
    
    def create_test_audio_data(self, duration_ms: int = 1000) -> bytes:
        """Create synthetic audio data for testing"""
        sample_rate = 16000
        samples = int(sample_rate * duration_ms / 1000)
        
        # Generate sine wave audio
        t = np.linspace(0, duration_ms/1000, samples)
        frequency = 440  # A4 note
        audio = np.sin(2 * np.pi * frequency * t)
        
        # Convert to 16-bit PCM
        audio_int16 = (audio * 32767).astype(np.int16)
        return audio_int16.tobytes()
    
    def create_test_webm_data(self) -> bytes:
        """Create minimal WebM data for testing"""
        # This is a minimal WebM header for testing
        webm_header = b'\x1a\x45\xdf\xa3'  # EBML header
        return webm_header + b'\x00' * 100  # Minimal content
    
    @pytest.mark.asyncio
    async def test_audio_format_conversion(self, audio_processor):
        """Test WebM to PCM conversion pipeline"""
        # Create test WebM data
        webm_data = self.create_test_webm_data()
        
        # Mock FFmpeg conversion
        with patch('subprocess.run') as mock_run:
            # Mock successful conversion
            mock_process = Mock()
            mock_process.returncode = 0
            mock_process.stdout = self.create_test_audio_data()
            mock_run.return_value = mock_process
            
            # Test conversion
            pcm_data = await audio_processor._convert_audio_to_pcm_fixed_mistral_common(webm_data)
            
            assert pcm_data is not None
            assert len(pcm_data) > 0
            assert len(pcm_data) % 2 == 0  # Should be 16-bit samples
    
    @pytest.mark.asyncio
    async def test_speech_detection(self, audio_processor):
        """Test speech detection algorithms"""
        # Test with speech-like audio
        speech_audio = self.create_test_audio_data(1000)
        is_speech = audio_processor._detect_speech_fixed(speech_audio)
        assert isinstance(is_speech, bool)
        
        # Test with silence (zeros)
        silence_audio = b'\x00' * 1000
        is_silence = audio_processor._detect_speech_fixed(silence_audio)
        assert isinstance(is_silence, bool)
    
    @pytest.mark.asyncio
    async def test_gap_detection_pipeline(self, audio_processor):
        """Test the complete gap detection pipeline"""
        # Initialize connection
        mock_websocket = Mock()
        conn_id = audio_processor.get_connection_id(mock_websocket)
        audio_processor.initialize_connection(mock_websocket)
        
        # Process multiple audio chunks
        results = []
        for i in range(5):
            audio_data = self.create_test_audio_data(200)  # 200ms chunks
            
            with patch.object(audio_processor, '_convert_audio_to_pcm_fixed_mistral_common', 
                            return_value=audio_data):
                result = await audio_processor.process_audio_chunk(mock_websocket, audio_data)
                results.append(result)
        
        # Check that gap detection is working
        assert len(results) == 5
        for result in results:
            assert "audio_received" in result
            assert "speech_complete" in result
    
    @pytest.mark.asyncio
    async def test_model_inference_pipeline(self, model_manager):
        """Test the model inference pipeline"""
        # Mock the model components
        mock_audio = Mock()
        mock_conversation = [Mock()]
        mock_inputs = {"input_ids": Mock()}
        mock_outputs = [Mock()]
        
        with patch.object(model_manager, '_bytes_to_audio', return_value=mock_audio), \
             patch.object(model_manager.processor, 'apply_chat_template', return_value=mock_inputs), \
             patch.object(model_manager.model, 'generate', return_value=mock_outputs), \
             patch.object(model_manager.processor.tokenizer, 'decode', return_value="Test response"):
            
            # Test understanding
            message = {
                "audio": self.create_test_audio_data(),
                "text": "Test query"
            }
            
            result = await model_manager.understand_audio(message)
            
            assert "response" in result
            assert "processing_time_ms" in result
            assert result["understanding_only"] is True
    
    @pytest.mark.asyncio
    async def test_memory_management(self, audio_processor):
        """Test memory management and cleanup"""
        # Initialize connection
        mock_websocket = Mock()
        audio_processor.initialize_connection(mock_websocket)
        conn_id = audio_processor.get_connection_id(mock_websocket)
        
        # Add large amount of audio data
        large_audio = self.create_test_audio_data(10000)  # 10 seconds
        audio_processor.audio_segments[conn_id] = bytearray(large_audio * 100)  # Very large buffer
        
        # Test memory management
        await audio_processor._manage_memory_usage(conn_id)
        
        # Check that buffer was trimmed
        assert len(audio_processor.audio_segments[conn_id]) <= audio_processor.max_buffer_size_bytes
        
        # Test memory stats
        stats = audio_processor.get_memory_stats()
        assert "total_buffer_size_bytes" in stats
        assert "active_connections" in stats
    
    @pytest.mark.asyncio
    async def test_conversation_context(self, conversation_manager):
        """Test conversation context management"""
        mock_websocket = Mock()
        
        # Start conversation
        conversation_manager.start_conversation(mock_websocket)
        
        # Add multiple turns
        for i in range(3):
            conversation_manager.add_turn(
                mock_websocket,
                transcription=f"User message {i}",
                response=f"Assistant response {i}",
                mode="understand"
            )
        
        # Get context
        context = conversation_manager.get_conversation_context(mock_websocket)
        assert len(context) > 0
        assert "User message" in context
        assert "Assistant response" in context
        
        # Get stats
        stats = conversation_manager.get_conversation_stats(mock_websocket)
        assert stats["turns"] == 3
    
    @pytest.mark.asyncio
    async def test_websocket_connection_management(self, websocket_manager):
        """Test WebSocket connection management"""
        mock_websocket = Mock()
        
        # Test connection
        await websocket_manager.connect(mock_websocket, "understand")
        assert mock_websocket in websocket_manager.active_connections
        assert mock_websocket in websocket_manager.understanding_connections
        
        # Test message sending
        test_message = {"type": "test", "data": "test_data"}
        await websocket_manager.send_personal_message(test_message, mock_websocket)
        
        # Test disconnection
        websocket_manager.disconnect(mock_websocket)
        assert mock_websocket not in websocket_manager.active_connections
    
    @pytest.mark.asyncio
    async def test_performance_optimization(self, model_manager):
        """Test performance optimization features"""
        # Test dynamic token calculation
        start_time = time.time()
        optimal_tokens = model_manager._calculate_optimal_tokens(start_time)
        assert isinstance(optimal_tokens, int)
        assert optimal_tokens > 0
        assert optimal_tokens <= 80  # Should be within reasonable range
        
        # Test performance history tracking
        model_manager._update_performance_history(150.0, 50)
        assert len(model_manager.response_times) == 1
        assert len(model_manager.token_counts) == 1
        
        # Test fallback response generation
        fallback = model_manager._generate_fallback_response(100.0)
        assert isinstance(fallback, str)
        assert len(fallback) > 0
    
    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self, audio_processor):
        """Test error handling and recovery mechanisms"""
        mock_websocket = Mock()
        
        # Test with invalid audio data
        invalid_audio = b"invalid_audio_data"
        
        with patch.object(audio_processor, '_convert_audio_to_pcm_fixed_mistral_common', 
                        return_value=None):
            result = await audio_processor.process_audio_chunk(mock_websocket, invalid_audio)
            assert "conversion_failed" in result
            assert result["conversion_failed"] is True
        
        # Test cleanup after errors
        audio_processor.cleanup_connection(mock_websocket)
        conn_id = audio_processor.get_connection_id(mock_websocket)
        assert conn_id not in audio_processor.audio_segments
    
    def test_pcm_data_validation(self, audio_processor):
        """Test PCM data validation"""
        # Valid PCM data
        valid_pcm = self.create_test_audio_data(1000)
        assert audio_processor._validate_pcm_data(valid_pcm) is True
        
        # Invalid PCM data (too short)
        invalid_pcm = b'\x00\x01'
        assert audio_processor._validate_pcm_data(invalid_pcm) is False
        
        # Invalid PCM data (odd length)
        odd_length_pcm = b'\x00\x01\x02'
        assert audio_processor._validate_pcm_data(odd_length_pcm) is False
        
        # Silent audio
        silent_pcm = b'\x00' * 1000
        assert audio_processor._validate_pcm_data(silent_pcm) is False

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
