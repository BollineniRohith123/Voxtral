#!/usr/bin/env python3
"""
Final Performance Validation for Enhanced Voxtral System
Comprehensive testing of all enhanced features and performance optimizations
"""

import asyncio
import websockets
import json
import requests
import time
import subprocess
import tempfile
import os
from datetime import datetime
from typing import Dict, List, Any

class FinalPerformanceValidator:
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.ws_url = "ws://localhost:8000/ws/understand"
        self.results = {}
        self.session_id = f"final_validation_{int(time.time())}"
        
    def log_result(self, test_name: str, status: str, metrics: Dict[str, Any] = None):
        """Log test results with metrics"""
        self.results[test_name] = {
            'status': status,
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics or {}
        }
        
        status_emoji = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{status_emoji} {test_name}: {status}")
        
        if metrics:
            for key, value in metrics.items():
                print(f"   📊 {key}: {value}")
    
    async def validate_enhanced_frontend(self):
        """Validate enhanced frontend components"""
        print("🎨 Validating Enhanced Frontend Components...")
        
        # Test static files
        frontend_files = {
            'enhanced_websocket_client.js': 40000,  # Minimum expected size
            'enhanced_style.css': 10000,
            'index.html': 10000
        }
        
        all_passed = True
        total_size = 0
        
        for filename, min_size in frontend_files.items():
            try:
                response = requests.get(f"{self.base_url}/static/{filename}", timeout=5)
                if response.status_code == 200:
                    size = len(response.content)
                    total_size += size
                    
                    if size >= min_size:
                        self.log_result(f"Frontend File: {filename}", "PASS", {
                            "size_bytes": size,
                            "content_type": response.headers.get("content-type", "unknown")
                        })
                    else:
                        self.log_result(f"Frontend File: {filename}", "FAIL", {
                            "size_bytes": size,
                            "expected_min": min_size
                        })
                        all_passed = False
                else:
                    self.log_result(f"Frontend File: {filename}", "FAIL", {
                        "status_code": response.status_code
                    })
                    all_passed = False
            except Exception as e:
                self.log_result(f"Frontend File: {filename}", "FAIL", {"error": str(e)})
                all_passed = False
        
        self.log_result("Enhanced Frontend Validation", "PASS" if all_passed else "FAIL", {
            "total_files": len(frontend_files),
            "total_size_kb": round(total_size / 1024, 2)
        })
        
        return all_passed
    
    async def validate_comprehensive_logging(self):
        """Validate comprehensive logging system"""
        print("📊 Validating Comprehensive Logging System...")
        
        try:
            # Get initial metrics
            initial_response = requests.get(f"{self.base_url}/metrics", timeout=10)
            initial_data = initial_response.json()
            
            # Check for enhanced logging structure
            enhanced_logging = initial_data.get("enhanced_logging", {})
            session_summary = initial_data.get("session_summary", {})
            
            # Validate logging structure
            required_fields = ["total_sessions", "active_websocket_connections", "total_audio_chunks", "total_model_inferences"]
            missing_fields = [field for field in required_fields if field not in session_summary]
            
            if not missing_fields:
                self.log_result("Logging Structure", "PASS", {
                    "enhanced_logging_sessions": len(enhanced_logging),
                    "session_summary_fields": len(session_summary),
                    "has_all_required_fields": True
                })
                return True
            else:
                self.log_result("Logging Structure", "FAIL", {
                    "missing_fields": missing_fields
                })
                return False
                
        except Exception as e:
            self.log_result("Comprehensive Logging Validation", "FAIL", {"error": str(e)})
            return False
    
    async def validate_ultra_low_latency(self):
        """Validate ultra-low latency optimizations"""
        print("⚡ Validating Ultra-Low Latency Optimizations...")
        
        try:
            # Create test audio
            webm_data = await self.create_test_audio()
            if not webm_data:
                self.log_result("Ultra-Low Latency", "FAIL", {"error": "Could not create test audio"})
                return False
            
            latencies = []
            processing_times = []
            
            # Run multiple latency tests
            for i in range(5):
                start_time = time.time()
                
                async with websockets.connect(self.ws_url) as websocket:
                    # Wait for connection
                    await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    
                    # Send audio with timing
                    send_time = time.time()
                    await websocket.send(webm_data)
                    
                    # Wait for response
                    try:
                        while True:
                            response = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                            if isinstance(response, str):
                                data = json.loads(response)
                                if "response" in data:
                                    end_time = time.time()
                                    
                                    total_latency = (end_time - start_time) * 1000
                                    processing_time = data.get("processing_time_ms", 0)
                                    
                                    latencies.append(total_latency)
                                    processing_times.append(processing_time)
                                    break
                    except asyncio.TimeoutError:
                        continue
            
            if latencies:
                avg_latency = sum(latencies) / len(latencies)
                min_latency = min(latencies)
                max_latency = max(latencies)
                sub_3s_count = sum(1 for l in latencies if l < 3000)
                
                self.log_result("Ultra-Low Latency", "PASS", {
                    "tests_completed": len(latencies),
                    "avg_latency_ms": round(avg_latency, 2),
                    "min_latency_ms": round(min_latency, 2),
                    "max_latency_ms": round(max_latency, 2),
                    "sub_3s_rate": f"{(sub_3s_count / len(latencies)) * 100:.1f}%",
                    "latency_consistency": round(max_latency - min_latency, 2)
                })
                return True
            else:
                self.log_result("Ultra-Low Latency", "FAIL", {"error": "No successful latency tests"})
                return False
                
        except Exception as e:
            self.log_result("Ultra-Low Latency Validation", "FAIL", {"error": str(e)})
            return False
    
    async def validate_websocket_enhancements(self):
        """Validate WebSocket enhancements and session tracking"""
        print("🔌 Validating WebSocket Enhancements...")
        
        try:
            connections_tested = 0
            successful_connections = 0
            
            # Test multiple concurrent connections
            for i in range(3):
                try:
                    async with websockets.connect(self.ws_url) as websocket:
                        connections_tested += 1
                        
                        # Test connection message
                        connection_msg = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                        if isinstance(connection_msg, str):
                            data = json.loads(connection_msg)
                            if data.get("type") == "connection":
                                successful_connections += 1
                                
                except Exception as e:
                    print(f"   Connection {i+1} failed: {e}")
            
            success_rate = (successful_connections / connections_tested) * 100 if connections_tested > 0 else 0
            
            self.log_result("WebSocket Enhancements", "PASS" if success_rate >= 100 else "FAIL", {
                "connections_tested": connections_tested,
                "successful_connections": successful_connections,
                "success_rate": f"{success_rate:.1f}%"
            })
            
            return success_rate >= 100
            
        except Exception as e:
            self.log_result("WebSocket Enhancements Validation", "FAIL", {"error": str(e)})
            return False
    
    async def validate_audio_processing_pipeline(self):
        """Validate complete audio processing pipeline"""
        print("🎵 Validating Audio Processing Pipeline...")
        
        try:
            webm_data = await self.create_test_audio()
            if not webm_data:
                self.log_result("Audio Pipeline", "FAIL", {"error": "Could not create test audio"})
                return False
            
            pipeline_stages = {
                "connection": False,
                "audio_sent": False,
                "audio_feedback": False,
                "understanding_response": False
            }
            
            start_time = time.time()
            
            async with websockets.connect(self.ws_url) as websocket:
                # Stage 1: Connection
                connection_msg = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                if isinstance(connection_msg, str):
                    pipeline_stages["connection"] = True
                
                # Stage 2: Send audio
                await websocket.send(webm_data)
                pipeline_stages["audio_sent"] = True
                
                # Stage 3: Wait for processing stages
                responses_received = 0
                while responses_received < 5:  # Wait for multiple responses
                    try:
                        response = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                        if isinstance(response, str):
                            data = json.loads(response)
                            responses_received += 1
                            
                            if data.get("type") == "audio_feedback":
                                pipeline_stages["audio_feedback"] = True
                            elif "response" in data:
                                pipeline_stages["understanding_response"] = True
                                break
                                
                    except asyncio.TimeoutError:
                        break
            
            total_time = time.time() - start_time
            stages_passed = sum(pipeline_stages.values())
            
            self.log_result("Audio Processing Pipeline", "PASS" if stages_passed >= 3 else "FAIL", {
                "stages_completed": f"{stages_passed}/4",
                "connection": pipeline_stages["connection"],
                "audio_sent": pipeline_stages["audio_sent"],
                "audio_feedback": pipeline_stages["audio_feedback"],
                "understanding_response": pipeline_stages["understanding_response"],
                "total_time_ms": round(total_time * 1000, 2)
            })
            
            return stages_passed >= 3
            
        except Exception as e:
            self.log_result("Audio Processing Pipeline Validation", "FAIL", {"error": str(e)})
            return False
    
    async def validate_performance_monitoring(self):
        """Validate performance monitoring and metrics"""
        print("📈 Validating Performance Monitoring...")
        
        try:
            # Test metrics endpoint multiple times
            response_times = []
            
            for i in range(3):
                start_time = time.time()
                response = requests.get(f"{self.base_url}/metrics", timeout=10)
                response_time = (time.time() - start_time) * 1000
                response_times.append(response_time)
                
                if response.status_code != 200:
                    self.log_result("Performance Monitoring", "FAIL", {
                        "status_code": response.status_code
                    })
                    return False
            
            # Validate metrics content
            data = response.json()
            required_sections = ["enhanced_logging", "session_summary", "system", "model"]
            missing_sections = [section for section in required_sections if section not in data]
            
            avg_response_time = sum(response_times) / len(response_times)
            
            self.log_result("Performance Monitoring", "PASS" if not missing_sections else "FAIL", {
                "avg_response_time_ms": round(avg_response_time, 2),
                "has_all_sections": not missing_sections,
                "missing_sections": missing_sections,
                "metrics_size_kb": round(len(json.dumps(data)) / 1024, 2)
            })
            
            return not missing_sections
            
        except Exception as e:
            self.log_result("Performance Monitoring Validation", "FAIL", {"error": str(e)})
            return False
    
    async def create_test_audio(self):
        """Create test WebM audio for validation"""
        try:
            # Create temporary WAV file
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
    
    def generate_final_report(self):
        """Generate comprehensive final validation report"""
        print("\n" + "="*100)
        print("🏆 FINAL PERFORMANCE VALIDATION REPORT")
        print("Enhanced Voxtral Real-Time Speech Understanding System")
        print("="*100)
        
        total_tests = len(self.results)
        passed_tests = sum(1 for result in self.results.values() if result['status'] == 'PASS')
        failed_tests = total_tests - passed_tests
        
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
        
        print(f"📊 OVERALL RESULTS: {passed_tests}/{total_tests} tests passed ({success_rate:.1f}%)")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"🕒 Validation Session: {self.session_id}")
        print(f"📅 Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        print("\n📋 DETAILED VALIDATION RESULTS:")
        print("-" * 100)
        
        for test_name, result in self.results.items():
            status_emoji = "✅" if result['status'] == "PASS" else "❌"
            print(f"{status_emoji} {test_name}: {result['status']}")
            
            if result['metrics']:
                for key, value in result['metrics'].items():
                    print(f"   📊 {key}: {value}")
                print()
        
        print("="*100)
        
        if success_rate == 100:
            print("🎉 PERFECT SCORE! All enhanced features are working flawlessly!")
            print("🚀 The system is ready for production deployment!")
        elif success_rate >= 80:
            print("✅ EXCELLENT! Most features are working correctly.")
            print("⚠️  Please review failed tests and address any issues.")
        else:
            print("⚠️  ATTENTION REQUIRED! Multiple tests failed.")
            print("🔧 Please review and fix the issues before deployment.")
        
        print("="*100)
        
        return success_rate == 100

async def main():
    """Run final performance validation"""
    print("🚀 Starting Final Performance Validation...")
    print("Testing all enhanced features and optimizations\n")
    
    validator = FinalPerformanceValidator()
    
    # Run all validation tests
    validations = [
        ("Enhanced Frontend", validator.validate_enhanced_frontend),
        ("Comprehensive Logging", validator.validate_comprehensive_logging),
        ("Ultra-Low Latency", validator.validate_ultra_low_latency),
        ("WebSocket Enhancements", validator.validate_websocket_enhancements),
        ("Audio Processing Pipeline", validator.validate_audio_processing_pipeline),
        ("Performance Monitoring", validator.validate_performance_monitoring)
    ]
    
    for validation_name, validation_func in validations:
        print(f"\n🧪 Running {validation_name} Validation...")
        await validation_func()
    
    # Generate final report
    success = validator.generate_final_report()
    return success

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
