#!/usr/bin/env python3
"""
Validation Script for Voxtral Speech-to-Speech Agent
Tests the complete ASR+LLM pipeline end-to-end
"""

import asyncio
import sys
import os
import time
import json
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.model_loader import VoxtralUnderstandingManager
from src.audio_processor import UnderstandingAudioProcessor
from src.conversation_manager import ConversationManager
from src.websocket_handler import WebSocketManager
from config.settings import Settings

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PipelineValidator:
    """Validates the complete speech-to-speech pipeline"""
    
    def __init__(self):
        self.settings = Settings()
        self.model_manager = None
        self.audio_processor = None
        self.conversation_manager = None
        self.ws_manager = None
        
    async def initialize_components(self):
        """Initialize all pipeline components"""
        logger.info("🔧 Initializing pipeline components...")
        
        try:
            # Initialize WebSocket manager
            self.ws_manager = WebSocketManager()
            logger.info("✅ WebSocket manager initialized")
            
            # Initialize conversation manager
            self.conversation_manager = ConversationManager(
                max_turns=self.settings.MAX_CONVERSATION_TURNS,
                context_window_minutes=self.settings.CONTEXT_WINDOW_MINUTES
            )
            logger.info("✅ Conversation manager initialized")
            
            # Initialize audio processor
            self.audio_processor = UnderstandingAudioProcessor(
                sample_rate=self.settings.AUDIO_SAMPLE_RATE,
                channels=self.settings.AUDIO_CHANNELS,
                gap_threshold_ms=self.settings.GAP_THRESHOLD_MS,
                conversation_manager=self.conversation_manager
            )
            logger.info("✅ Audio processor initialized")
            
            # Initialize model manager (this will take time)
            logger.info("📥 Loading Voxtral model... (this may take a few minutes)")
            self.model_manager = VoxtralUnderstandingManager(
                model_name=self.settings.MODEL_NAME,
                device=self.settings.DEVICE,
                torch_dtype=self.settings.TORCH_DTYPE
            )
            
            await self.model_manager.load_model()
            logger.info("✅ Model manager initialized and loaded")
            
        except Exception as e:
            logger.error(f"❌ Component initialization failed: {e}")
            raise
    
    def create_test_audio_data(self, duration_ms: int = 1000) -> bytes:
        """Create synthetic audio data for testing"""
        import numpy as np
        
        sample_rate = 16000
        samples = int(sample_rate * duration_ms / 1000)
        
        # Generate realistic speech-like audio
        t = np.linspace(0, duration_ms/1000, samples)
        audio = np.zeros(samples)
        
        # Add multiple frequency components to simulate speech
        for freq in [200, 400, 800, 1600]:
            audio += np.sin(2 * np.pi * freq * t) * np.random.uniform(0.1, 0.3)
        
        # Add some noise for realism
        noise = np.random.normal(0, 0.05, samples)
        audio += noise
        
        # Normalize and convert to 16-bit PCM
        audio = audio / np.max(np.abs(audio)) * 0.8
        audio_int16 = (audio * 32767).astype(np.int16)
        return audio_int16.tobytes()
    
    async def test_audio_processing(self):
        """Test audio processing pipeline"""
        logger.info("🎤 Testing audio processing pipeline...")
        
        try:
            # Create mock WebSocket
            class MockWebSocket:
                def __init__(self):
                    self.id = "test_websocket"
            
            mock_ws = MockWebSocket()
            
            # Initialize connection
            self.audio_processor.initialize_connection(mock_ws)
            
            # Test audio chunk processing
            test_audio = self.create_test_audio_data(500)  # 500ms
            
            start_time = time.time()
            result = await self.audio_processor.process_audio_chunk(mock_ws, test_audio)
            processing_time = (time.time() - start_time) * 1000
            
            logger.info(f"✅ Audio processing completed in {processing_time:.2f}ms")
            logger.info(f"   Result: {json.dumps(result, indent=2)}")
            
            # Test memory stats
            memory_stats = self.audio_processor.get_memory_stats()
            logger.info(f"   Memory stats: {json.dumps(memory_stats, indent=2)}")
            
            # Cleanup
            self.audio_processor.cleanup_connection(mock_ws)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Audio processing test failed: {e}")
            return False
    
    async def test_model_inference(self):
        """Test model inference pipeline"""
        logger.info("🧠 Testing model inference pipeline...")
        
        try:
            # Create test message
            test_audio = self.create_test_audio_data(1000)  # 1 second
            message = {
                "audio": test_audio,
                "text": "Please understand and respond to this test audio."
            }
            
            start_time = time.time()
            result = await self.model_manager.understand_audio(message)
            inference_time = (time.time() - start_time) * 1000
            
            logger.info(f"✅ Model inference completed in {inference_time:.2f}ms")
            logger.info(f"   Response: {result.get('response', 'No response')}")
            logger.info(f"   Sub-200ms target met: {result.get('sub_200ms', False)}")
            logger.info(f"   Token count: {result.get('token_count', 'Unknown')}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Model inference test failed: {e}")
            return False
    
    async def test_conversation_management(self):
        """Test conversation management"""
        logger.info("💬 Testing conversation management...")
        
        try:
            class MockWebSocket:
                def __init__(self):
                    self.id = "test_conversation"
            
            mock_ws = MockWebSocket()
            
            # Start conversation
            self.conversation_manager.start_conversation(mock_ws)
            
            # Add test turns
            for i in range(3):
                self.conversation_manager.add_turn(
                    mock_ws,
                    transcription=f"Test user message {i+1}",
                    response=f"Test assistant response {i+1}",
                    mode="understand"
                )
            
            # Get context and stats
            context = self.conversation_manager.get_conversation_context(mock_ws)
            stats = self.conversation_manager.get_conversation_stats(mock_ws)
            
            logger.info(f"✅ Conversation management working")
            logger.info(f"   Context length: {len(context)} characters")
            logger.info(f"   Stats: {json.dumps(stats, indent=2)}")
            
            # Cleanup
            self.conversation_manager.cleanup_conversation(mock_ws)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Conversation management test failed: {e}")
            return False
    
    async def test_websocket_management(self):
        """Test WebSocket management"""
        logger.info("🌐 Testing WebSocket management...")
        
        try:
            class MockWebSocket:
                def __init__(self):
                    self.id = "test_ws"
                    self.messages = []
                
                async def accept(self):
                    pass
                
                async def send_json(self, data):
                    self.messages.append(data)
            
            mock_ws = MockWebSocket()
            
            # Test connection
            await self.ws_manager.connect(mock_ws, "understand")
            
            # Test message sending
            test_message = {"type": "test", "data": "validation"}
            await self.ws_manager.send_personal_message(test_message, mock_ws)
            
            # Check connection stats
            stats = self.ws_manager.get_connection_stats()
            
            logger.info(f"✅ WebSocket management working")
            logger.info(f"   Active connections: {len(self.ws_manager.active_connections)}")
            logger.info(f"   Messages sent: {len(mock_ws.messages)}")
            
            # Cleanup
            self.ws_manager.disconnect(mock_ws)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ WebSocket management test failed: {e}")
            return False
    
    async def test_end_to_end_pipeline(self):
        """Test the complete end-to-end pipeline"""
        logger.info("🔄 Testing end-to-end pipeline...")
        
        try:
            class MockWebSocket:
                def __init__(self):
                    self.id = "e2e_test"
                    self.messages = []
                
                async def accept(self):
                    pass
                
                async def send_json(self, data):
                    self.messages.append(data)
                    logger.info(f"   WebSocket message: {data.get('type', 'unknown')}")
            
            mock_ws = MockWebSocket()
            
            # Initialize full pipeline
            await self.ws_manager.connect(mock_ws, "understand")
            self.conversation_manager.start_conversation(mock_ws)
            self.audio_processor.initialize_connection(mock_ws)
            
            # Simulate audio processing and understanding
            test_audio = self.create_test_audio_data(1000)
            
            # Process audio
            audio_result = await self.audio_processor.process_audio_chunk(mock_ws, test_audio)
            
            # If speech is complete, process with model
            if audio_result.get("speech_complete", False):
                message = {
                    "audio": test_audio,
                    "text": "This is an end-to-end test of the speech understanding pipeline."
                }
                
                model_result = await self.model_manager.understand_audio(message)
                
                # Add to conversation
                self.conversation_manager.add_turn(
                    mock_ws,
                    transcription="[Audio processed for understanding]",
                    response=model_result.get("response", "No response"),
                    mode="understand"
                )
                
                logger.info(f"✅ End-to-end pipeline completed successfully")
                logger.info(f"   Audio processing: {audio_result.get('audio_received', False)}")
                logger.info(f"   Model response: {model_result.get('response', 'No response')[:100]}...")
                logger.info(f"   Processing time: {model_result.get('processing_time_ms', 0):.2f}ms")
                
                return True
            else:
                logger.info("✅ End-to-end pipeline working (speech not complete yet)")
                return True
            
        except Exception as e:
            logger.error(f"❌ End-to-end pipeline test failed: {e}")
            return False
    
    async def run_validation(self):
        """Run complete validation suite"""
        logger.info("🚀 Starting Voxtral Speech-to-Speech Pipeline Validation")
        logger.info("=" * 60)
        
        try:
            # Initialize components
            await self.initialize_components()
            
            # Run tests
            tests = [
                ("Audio Processing", self.test_audio_processing),
                ("Model Inference", self.test_model_inference),
                ("Conversation Management", self.test_conversation_management),
                ("WebSocket Management", self.test_websocket_management),
                ("End-to-End Pipeline", self.test_end_to_end_pipeline)
            ]
            
            results = {}
            for test_name, test_func in tests:
                logger.info(f"\\n📋 Running {test_name} test...")
                try:
                    result = await test_func()
                    results[test_name] = result
                    status = "✅ PASSED" if result else "❌ FAILED"
                    logger.info(f"   {status}")
                except Exception as e:
                    results[test_name] = False
                    logger.error(f"   ❌ FAILED: {e}")
            
            # Summary
            logger.info("\\n" + "=" * 60)
            logger.info("📊 VALIDATION SUMMARY")
            logger.info("=" * 60)
            
            passed = sum(results.values())
            total = len(results)
            
            for test_name, result in results.items():
                status = "✅ PASSED" if result else "❌ FAILED"
                logger.info(f"   {test_name}: {status}")
            
            logger.info(f"\\n🎯 Overall Result: {passed}/{total} tests passed")
            
            if passed == total:
                logger.info("🎉 ALL TESTS PASSED! Pipeline is ready for deployment.")
                return True
            else:
                logger.error(f"⚠️  {total - passed} tests failed. Please review and fix issues.")
                return False
                
        except Exception as e:
            logger.error(f"❌ Validation failed: {e}")
            return False
        finally:
            # Cleanup
            if self.model_manager:
                await self.model_manager.cleanup()
            if self.audio_processor:
                await self.audio_processor.cleanup()

async def main():
    """Main validation function"""
    validator = PipelineValidator()
    success = await validator.run_validation()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    asyncio.run(main())
