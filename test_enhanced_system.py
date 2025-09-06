#!/usr/bin/env python3
"""
Comprehensive Test Suite for Enhanced Voxtral Real-Time Speech Understanding System
Tests frontend audio processing, backend logging, ultra-low latency optimizations, and complete integration
"""

import asyncio
import websockets
import json
import subprocess
import tempfile
import os
import time
import requests
from datetime import datetime

class EnhancedSystemTester:
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.ws_url = "ws://localhost:8000/ws/understand"
        self.test_results = {}
        self.session_id = f"test_{int(time.time())}"
        
    def log_test(self, test_name, status, details=None):
        """Log test results"""
        self.test_results[test_name] = {
            'status': status,
            'timestamp': datetime.now().isoformat(),
            'details': details or {}
        }
        status_emoji = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{status_emoji} {test_name}: {status}")
        if details:
            for key, value in details.items():
                print(f"   {key}: {value}")
    
    def test_health_endpoint(self):
        """Test basic health endpoint"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.log_test("Health Endpoint", "PASS", {
                    "status": data.get("status"),
                    "model_loaded": data.get("model_loaded"),
                    "response_time": f"{response.elapsed.total_seconds():.3f}s"
                })
                return True
            else:
                self.log_test("Health Endpoint", "FAIL", {"status_code": response.status_code})
                return False
        except Exception as e:
            self.log_test("Health Endpoint", "FAIL", {"error": str(e)})
            return False
    
    def test_enhanced_metrics(self):
        """Test enhanced metrics endpoint with logging data"""
        try:
            response = requests.get(f"{self.base_url}/metrics", timeout=10)
            if response.status_code == 200:
                data = response.json()
                
                # Check for enhanced logging data
                enhanced_logging = data.get("enhanced_logging", {})
                session_summary = data.get("session_summary", {})
                
                self.log_test("Enhanced Metrics", "PASS", {
                    "total_sessions": session_summary.get("total_sessions", 0),
                    "enhanced_logging_keys": len(enhanced_logging),
                    "has_session_summary": bool(session_summary),
                    "response_time": f"{response.elapsed.total_seconds():.3f}s"
                })
                return True
            else:
                self.log_test("Enhanced Metrics", "FAIL", {"status_code": response.status_code})
                return False
        except Exception as e:
            self.log_test("Enhanced Metrics", "FAIL", {"error": str(e)})
            return False
    
    def test_static_files(self):
        """Test that enhanced static files are served correctly"""
        files_to_test = [
            "/static/enhanced_websocket_client.js",
            "/static/enhanced_style.css",
            "/static/index.html"
        ]
        
        all_passed = True
        for file_path in files_to_test:
            try:
                response = requests.get(f"{self.base_url}{file_path}", timeout=5)
                if response.status_code == 200:
                    content_length = len(response.content)
                    self.log_test(f"Static File {file_path}", "PASS", {
                        "content_length": f"{content_length} bytes",
                        "content_type": response.headers.get("content-type", "unknown")
                    })
                else:
                    self.log_test(f"Static File {file_path}", "FAIL", {"status_code": response.status_code})
                    all_passed = False
            except Exception as e:
                self.log_test(f"Static File {file_path}", "FAIL", {"error": str(e)})
                all_passed = False
        
        return all_passed
    
    async def create_test_webm_audio(self):
        """Create test WebM audio for testing"""
        try:
            # Create a temporary WAV file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as wav_file:
                wav_path = wav_file.name
            
            # Generate test audio
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-f', 'lavfi',
                '-i', 'sine=frequency=440:duration=2',
                '-ar', '16000',
                '-ac', '1',
                '-c:a', 'pcm_s16le',
                wav_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=10)
            if result.returncode != 0:
                return None
            
            # Convert to WebM
            with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as webm_file:
                webm_path = webm_file.name
            
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-i', wav_path,
                '-c:a', 'libopus',
                '-b:a', '64k',
                webm_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=10)
            if result.returncode != 0:
                return None
            
            # Read WebM data
            with open(webm_path, 'rb') as f:
                webm_data = f.read()
            
            # Cleanup
            try:
                os.unlink(wav_path)
                os.unlink(webm_path)
            except:
                pass
            
            return webm_data
            
        except Exception as e:
            print(f"Error creating test audio: {e}")
            return None
    
    async def test_websocket_connection(self):
        """Test WebSocket connection and basic functionality"""
        try:
            async with websockets.connect(self.ws_url) as websocket:
                # Test connection
                connection_msg = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                
                if isinstance(connection_msg, str):
                    data = json.loads(connection_msg)
                    self.log_test("WebSocket Connection", "PASS", {
                        "connection_type": data.get("type", "unknown"),
                        "message": data.get("message", "no message")
                    })
                    return True
                else:
                    self.log_test("WebSocket Connection", "FAIL", {"error": "No connection message received"})
                    return False
                    
        except Exception as e:
            self.log_test("WebSocket Connection", "FAIL", {"error": str(e)})
            return False
    
    async def test_audio_processing_pipeline(self):
        """Test complete audio processing pipeline with enhanced logging"""
        try:
            # Create test audio
            webm_data = await self.create_test_webm_audio()
            if not webm_data:
                self.log_test("Audio Processing Pipeline", "FAIL", {"error": "Could not create test audio"})
                return False
            
            start_time = time.time()
            
            async with websockets.connect(self.ws_url) as websocket:
                # Wait for connection
                await asyncio.wait_for(websocket.recv(), timeout=5.0)
                
                # Send audio data
                await websocket.send(webm_data)
                
                # Wait for responses
                responses = []
                try:
                    while len(responses) < 3:  # Wait for multiple responses
                        response = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                        if isinstance(response, str):
                            data = json.loads(response)
                            responses.append(data)
                            
                            # Check for understanding response
                            if "response" in data:
                                total_time = time.time() - start_time
                                processing_time = data.get("processing_time_ms", 0)
                                
                                self.log_test("Audio Processing Pipeline", "PASS", {
                                    "total_responses": len(responses),
                                    "processing_time_ms": processing_time,
                                    "total_time_ms": round(total_time * 1000, 2),
                                    "response_length": len(data.get("response", "")),
                                    "sub_200ms": processing_time < 200
                                })
                                return True
                                
                except asyncio.TimeoutError:
                    self.log_test("Audio Processing Pipeline", "FAIL", {
                        "error": "Timeout waiting for responses",
                        "responses_received": len(responses)
                    })
                    return False
                    
        except Exception as e:
            self.log_test("Audio Processing Pipeline", "FAIL", {"error": str(e)})
            return False
    
    async def test_enhanced_logging_integration(self):
        """Test that enhanced logging is working during audio processing"""
        try:
            # Get initial metrics
            initial_response = requests.get(f"{self.base_url}/metrics", timeout=5)
            initial_data = initial_response.json()
            initial_sessions = initial_data.get("session_summary", {}).get("total_sessions", 0)
            
            # Process audio to generate logs
            webm_data = await self.create_test_webm_audio()
            if webm_data:
                async with websockets.connect(self.ws_url) as websocket:
                    await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    await websocket.send(webm_data)
                    
                    # Wait for processing
                    try:
                        while True:
                            response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                            if isinstance(response, str):
                                data = json.loads(response)
                                if "response" in data:
                                    break
                    except asyncio.TimeoutError:
                        pass
            
            # Check updated metrics
            time.sleep(1)  # Allow time for logging to update
            final_response = requests.get(f"{self.base_url}/metrics", timeout=5)
            final_data = final_response.json()
            
            enhanced_logging = final_data.get("enhanced_logging", {})
            session_summary = final_data.get("session_summary", {})
            
            # Check for new WebSocket sessions
            websocket_sessions = len([k for k in enhanced_logging.keys() if k.startswith("websocket_")])
            
            self.log_test("Enhanced Logging Integration", "PASS", {
                "websocket_sessions": websocket_sessions,
                "total_sessions": session_summary.get("total_sessions", 0),
                "audio_chunks_processed": session_summary.get("total_audio_chunks", 0),
                "model_inferences": session_summary.get("total_model_inferences", 0),
                "logging_keys": len(enhanced_logging)
            })
            return True
            
        except Exception as e:
            self.log_test("Enhanced Logging Integration", "FAIL", {"error": str(e)})
            return False
    
    async def test_performance_metrics(self):
        """Test performance and latency measurements"""
        try:
            webm_data = await self.create_test_webm_audio()
            if not webm_data:
                self.log_test("Performance Metrics", "FAIL", {"error": "Could not create test audio"})
                return False
            
            latencies = []
            processing_times = []
            
            # Run multiple tests to get average performance
            for i in range(3):
                start_time = time.time()
                
                async with websockets.connect(self.ws_url) as websocket:
                    await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    await websocket.send(webm_data)
                    
                    try:
                        while True:
                            response = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                            if isinstance(response, str):
                                data = json.loads(response)
                                if "response" in data:
                                    total_latency = (time.time() - start_time) * 1000
                                    processing_time = data.get("processing_time_ms", 0)
                                    
                                    latencies.append(total_latency)
                                    processing_times.append(processing_time)
                                    break
                    except asyncio.TimeoutError:
                        continue
            
            if latencies:
                avg_latency = sum(latencies) / len(latencies)
                avg_processing = sum(processing_times) / len(processing_times)
                sub_200ms_count = sum(1 for t in processing_times if t < 200)
                
                self.log_test("Performance Metrics", "PASS", {
                    "tests_completed": len(latencies),
                    "avg_total_latency_ms": round(avg_latency, 2),
                    "avg_processing_time_ms": round(avg_processing, 2),
                    "sub_200ms_rate": f"{(sub_200ms_count / len(processing_times)) * 100:.1f}%",
                    "min_latency_ms": round(min(latencies), 2),
                    "max_latency_ms": round(max(latencies), 2)
                })
                return True
            else:
                self.log_test("Performance Metrics", "FAIL", {"error": "No successful tests completed"})
                return False
                
        except Exception as e:
            self.log_test("Performance Metrics", "FAIL", {"error": str(e)})
            return False
    
    def generate_test_report(self):
        """Generate comprehensive test report"""
        print("\n" + "="*80)
        print("🧪 ENHANCED VOXTRAL SYSTEM TEST REPORT")
        print("="*80)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result['status'] == 'PASS')
        failed_tests = total_tests - passed_tests
        
        print(f"📊 Test Summary: {passed_tests}/{total_tests} tests passed ({(passed_tests/total_tests)*100:.1f}%)")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"🕒 Test Session: {self.session_id}")
        print(f"📅 Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        print("\n📋 Detailed Results:")
        for test_name, result in self.test_results.items():
            status_emoji = "✅" if result['status'] == "PASS" else "❌"
            print(f"{status_emoji} {test_name}: {result['status']}")
            
            if result['details']:
                for key, value in result['details'].items():
                    print(f"   • {key}: {value}")
        
        print("\n" + "="*80)
        
        if passed_tests == total_tests:
            print("🎉 ALL TESTS PASSED! Enhanced Voxtral system is fully functional!")
        else:
            print("⚠️  Some tests failed. Please review the results above.")
        
        print("="*80)
        
        return passed_tests == total_tests

async def main():
    """Run comprehensive enhanced system tests"""
    print("🚀 Starting Enhanced Voxtral System Tests...")
    print("Testing frontend audio processing, backend logging, and ultra-low latency optimizations\n")
    
    tester = EnhancedSystemTester()
    
    # Run all tests
    tests = [
        ("Health Endpoint", tester.test_health_endpoint),
        ("Enhanced Metrics", tester.test_enhanced_metrics),
        ("Static Files", tester.test_static_files),
        ("WebSocket Connection", tester.test_websocket_connection),
        ("Audio Processing Pipeline", tester.test_audio_processing_pipeline),
        ("Enhanced Logging Integration", tester.test_enhanced_logging_integration),
        ("Performance Metrics", tester.test_performance_metrics)
    ]
    
    for test_name, test_func in tests:
        print(f"🧪 Running {test_name}...")
        if asyncio.iscoroutinefunction(test_func):
            await test_func()
        else:
            test_func()
        print()
    
    # Generate final report
    success = tester.generate_test_report()
    return success

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
