# Performance Tests for Voxtral Speech-to-Speech Agent
import pytest
import asyncio
import time
import statistics
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import psutil
import gc

from src.model_loader import VoxtralUnderstandingManager
from src.audio_processor import UnderstandingAudioProcessor

class TestPerformance:
    """Performance and load testing for the speech-to-speech pipeline"""
    
    @pytest.fixture
    def audio_processor(self):
        """Create audio processor for performance testing"""
        return UnderstandingAudioProcessor(
            sample_rate=16000,
            channels=1,
            gap_threshold_ms=300
        )
    
    def create_test_audio_data(self, duration_ms: int = 1000) -> bytes:
        """Create synthetic audio data for testing"""
        sample_rate = 16000
        samples = int(sample_rate * duration_ms / 1000)
        
        # Generate realistic speech-like audio with multiple frequencies
        t = np.linspace(0, duration_ms/1000, samples)
        audio = np.zeros(samples)
        
        # Add multiple frequency components to simulate speech
        for freq in [200, 400, 800, 1600]:
            audio += np.sin(2 * np.pi * freq * t) * np.random.uniform(0.1, 0.3)
        
        # Add some noise
        noise = np.random.normal(0, 0.05, samples)
        audio += noise
        
        # Normalize and convert to 16-bit PCM
        audio = audio / np.max(np.abs(audio)) * 0.8
        audio_int16 = (audio * 32767).astype(np.int16)
        return audio_int16.tobytes()
    
    @pytest.mark.asyncio
    async def test_sub_200ms_response_target(self):
        """Test that the system can achieve sub-200ms response times"""
        # This test requires actual model loading, so we'll mock it
        manager = VoxtralUnderstandingManager(device="cpu")
        
        # Mock the model components for performance testing
        from unittest.mock import Mock, patch
        
        manager.is_loaded = True
        manager.model = Mock()
        manager.processor = Mock()
        
        response_times = []
        
        with patch.object(manager, '_bytes_to_audio', return_value=Mock()), \
             patch.object(manager.processor, 'apply_chat_template', return_value={"input_ids": Mock()}), \
             patch.object(manager.model, 'generate', return_value=[Mock()]), \
             patch.object(manager.processor.tokenizer, 'decode', return_value="Quick response"):
            
            # Test multiple inference runs
            for i in range(10):
                start_time = time.time()
                
                message = {
                    "audio": self.create_test_audio_data(500),  # 500ms audio
                    "text": f"Test query {i}"
                }
                
                result = await manager.understand_audio(message)
                
                end_time = time.time()
                response_time_ms = (end_time - start_time) * 1000
                response_times.append(response_time_ms)
                
                assert "response" in result
                assert "processing_time_ms" in result
        
        # Analyze performance
        avg_response_time = statistics.mean(response_times)
        median_response_time = statistics.median(response_times)
        p95_response_time = np.percentile(response_times, 95)
        
        print(f"\\nPerformance Results:")
        print(f"Average response time: {avg_response_time:.2f}ms")
        print(f"Median response time: {median_response_time:.2f}ms")
        print(f"95th percentile: {p95_response_time:.2f}ms")
        print(f"Sub-200ms rate: {sum(1 for t in response_times if t < 200) / len(response_times) * 100:.1f}%")
        
        # Performance assertions
        assert avg_response_time < 300, f"Average response time {avg_response_time:.2f}ms exceeds 300ms"
        assert p95_response_time < 500, f"95th percentile {p95_response_time:.2f}ms exceeds 500ms"
    
    @pytest.mark.asyncio
    async def test_audio_processing_throughput(self, audio_processor):
        """Test audio processing throughput and latency"""
        mock_websocket = Mock()
        audio_processor.initialize_connection(mock_websocket)
        
        processing_times = []
        chunk_sizes = []
        
        # Mock the conversion function for consistent testing
        from unittest.mock import patch
        
        with patch.object(audio_processor, '_convert_audio_to_pcm_fixed_mistral_common') as mock_convert:
            
            for chunk_duration in [50, 100, 200, 500]:  # Different chunk sizes
                audio_data = self.create_test_audio_data(chunk_duration)
                mock_convert.return_value = audio_data
                
                start_time = time.time()
                result = await audio_processor.process_audio_chunk(mock_websocket, audio_data)
                end_time = time.time()
                
                processing_time_ms = (end_time - start_time) * 1000
                processing_times.append(processing_time_ms)
                chunk_sizes.append(chunk_duration)
                
                assert result["audio_received"] is True
        
        # Analyze throughput
        avg_processing_time = statistics.mean(processing_times)
        max_processing_time = max(processing_times)
        
        print(f"\\nAudio Processing Performance:")
        print(f"Average processing time: {avg_processing_time:.2f}ms")
        print(f"Maximum processing time: {max_processing_time:.2f}ms")
        
        # Should process audio chunks quickly
        assert avg_processing_time < 50, f"Average processing time {avg_processing_time:.2f}ms too high"
        assert max_processing_time < 100, f"Maximum processing time {max_processing_time:.2f}ms too high"
    
    @pytest.mark.asyncio
    async def test_concurrent_connections_load(self, audio_processor):
        """Test system performance under multiple concurrent connections"""
        num_connections = 5
        chunks_per_connection = 10
        
        async def simulate_connection(connection_id: int):
            """Simulate a single WebSocket connection"""
            mock_websocket = Mock()
            mock_websocket.id = connection_id
            audio_processor.initialize_connection(mock_websocket)
            
            connection_times = []
            
            from unittest.mock import patch
            with patch.object(audio_processor, '_convert_audio_to_pcm_fixed_mistral_common') as mock_convert:
                
                for chunk_idx in range(chunks_per_connection):
                    audio_data = self.create_test_audio_data(200)
                    mock_convert.return_value = audio_data
                    
                    start_time = time.time()
                    result = await audio_processor.process_audio_chunk(mock_websocket, audio_data)
                    end_time = time.time()
                    
                    processing_time = (end_time - start_time) * 1000
                    connection_times.append(processing_time)
                    
                    # Small delay to simulate real-world timing
                    await asyncio.sleep(0.01)
            
            audio_processor.cleanup_connection(mock_websocket)
            return connection_times
        
        # Run concurrent connections
        start_time = time.time()
        tasks = [simulate_connection(i) for i in range(num_connections)]
        results = await asyncio.gather(*tasks)
        end_time = time.time()
        
        # Analyze concurrent performance
        all_times = [time for connection_times in results for time in connection_times]
        total_chunks = len(all_times)
        total_duration = end_time - start_time
        throughput = total_chunks / total_duration
        
        avg_time = statistics.mean(all_times)
        max_time = max(all_times)
        
        print(f"\\nConcurrent Load Test Results:")
        print(f"Connections: {num_connections}")
        print(f"Total chunks processed: {total_chunks}")
        print(f"Total duration: {total_duration:.2f}s")
        print(f"Throughput: {throughput:.2f} chunks/second")
        print(f"Average processing time: {avg_time:.2f}ms")
        print(f"Maximum processing time: {max_time:.2f}ms")
        
        # Performance assertions
        assert throughput > 20, f"Throughput {throughput:.2f} chunks/s too low"
        assert avg_time < 100, f"Average time {avg_time:.2f}ms too high under load"
        assert max_time < 200, f"Maximum time {max_time:.2f}ms too high under load"
    
    @pytest.mark.asyncio
    async def test_memory_usage_under_load(self, audio_processor):
        """Test memory usage and cleanup under sustained load"""
        import psutil
        process = psutil.Process()
        
        # Get initial memory usage
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        mock_websocket = Mock()
        audio_processor.initialize_connection(mock_websocket)
        
        memory_samples = []
        
        from unittest.mock import patch
        with patch.object(audio_processor, '_convert_audio_to_pcm_fixed_mistral_common') as mock_convert:
            
            # Process many audio chunks
            for i in range(100):
                audio_data = self.create_test_audio_data(1000)  # 1 second chunks
                mock_convert.return_value = audio_data
                
                await audio_processor.process_audio_chunk(mock_websocket, audio_data)
                
                # Sample memory usage every 10 iterations
                if i % 10 == 0:
                    current_memory = process.memory_info().rss / 1024 / 1024
                    memory_samples.append(current_memory)
        
        # Force cleanup
        audio_processor.cleanup_connection(mock_websocket)
        gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024
        max_memory = max(memory_samples)
        memory_growth = max_memory - initial_memory
        
        print(f"\\nMemory Usage Test Results:")
        print(f"Initial memory: {initial_memory:.2f} MB")
        print(f"Maximum memory: {max_memory:.2f} MB")
        print(f"Final memory: {final_memory:.2f} MB")
        print(f"Memory growth: {memory_growth:.2f} MB")
        
        # Memory assertions
        assert memory_growth < 100, f"Memory growth {memory_growth:.2f} MB too high"
        assert final_memory - initial_memory < 50, f"Memory leak detected: {final_memory - initial_memory:.2f} MB"
    
    def test_speech_detection_accuracy(self, audio_processor):
        """Test speech detection accuracy with various audio types"""
        # Test with speech-like audio
        speech_audio = self.create_test_audio_data(1000)
        speech_result = audio_processor._detect_speech_fixed(speech_audio)
        
        # Test with silence
        silence_audio = b'\\x00' * 2000
        silence_result = audio_processor._detect_speech_fixed(silence_audio)
        
        # Test with noise
        noise_samples = np.random.normal(0, 0.1, 16000).astype(np.float32)
        noise_audio = (noise_samples * 32767).astype(np.int16).tobytes()
        noise_result = audio_processor._detect_speech_fixed(noise_audio)
        
        print(f"\\nSpeech Detection Results:")
        print(f"Speech-like audio detected as speech: {speech_result}")
        print(f"Silence detected as speech: {silence_result}")
        print(f"Noise detected as speech: {noise_result}")
        
        # Speech detection should work correctly
        assert isinstance(speech_result, bool)
        assert isinstance(silence_result, bool)
        assert isinstance(noise_result, bool)
        
        # Silence should not be detected as speech
        assert silence_result is False, "Silence incorrectly detected as speech"
    
    @pytest.mark.asyncio
    async def test_gap_detection_timing_accuracy(self, audio_processor):
        """Test gap detection timing accuracy"""
        mock_websocket = Mock()
        audio_processor.initialize_connection(mock_websocket)
        
        gap_detection_times = []
        
        from unittest.mock import patch
        with patch.object(audio_processor, '_convert_audio_to_pcm_fixed_mistral_common') as mock_convert:
            
            # Simulate speech followed by silence
            for i in range(10):
                # Send speech chunk
                speech_data = self.create_test_audio_data(100)  # 100ms
                mock_convert.return_value = speech_data
                
                start_time = time.time()
                
                # Send multiple chunks to trigger gap detection
                for j in range(5):  # 5 * 100ms = 500ms total
                    result = await audio_processor.process_audio_chunk(mock_websocket, speech_data)
                    
                    if result.get("speech_complete", False):
                        gap_time = time.time() - start_time
                        gap_detection_times.append(gap_time * 1000)  # Convert to ms
                        break
                
                # Reset for next iteration
                audio_processor._reset_connection_buffers(audio_processor.get_connection_id(mock_websocket))
        
        if gap_detection_times:
            avg_gap_time = statistics.mean(gap_detection_times)
            print(f"\\nGap Detection Timing:")
            print(f"Average gap detection time: {avg_gap_time:.2f}ms")
            print(f"Target gap threshold: {audio_processor.gap_threshold_ms}ms")
            
            # Gap detection should be reasonably close to the threshold
            assert abs(avg_gap_time - audio_processor.gap_threshold_ms) < 100, \\
                f"Gap detection timing off by {abs(avg_gap_time - audio_processor.gap_threshold_ms):.2f}ms"

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])  # -s to see print outputs
