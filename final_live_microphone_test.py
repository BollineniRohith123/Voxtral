#!/usr/bin/env python3
"""
Final Live Microphone Integration Test
Comprehensive validation of the complete speech-to-response pipeline
"""

import asyncio
import websockets
import json
import time
import subprocess
import tempfile
import os

async def test_complete_pipeline():
    """Test the complete live microphone simulation pipeline"""
    print("🎤 Testing Complete Live Microphone Pipeline...")
    print("Simulating real browser behavior with 16kHz WebM/Opus audio")
    
    try:
        # Create realistic speech-like audio (3 seconds)
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as wav_file:
            wav_path = wav_file.name
        
        # Generate varied frequency audio to simulate speech
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-f', 'lavfi',
            '-i', 'sine=frequency=300:duration=3',
            '-ar', '16000',  # 16kHz like frontend requests
            '-ac', '1',
            '-c:a', 'pcm_s16le',
            wav_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        if result.returncode != 0:
            print(f"❌ Failed to create test audio: {result.stderr.decode()}")
            return False
        
        # Convert to WebM with 16kHz Opus (matching frontend config)
        with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as webm_file:
            webm_path = webm_file.name
        
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-i', wav_path,
            '-c:a', 'libopus',
            '-ar', '16000',  # Match frontend sample rate
            '-b:a', '32k',   # Reasonable bitrate for speech
            '-ac', '1',
            webm_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        if result.returncode != 0:
            print(f"❌ Failed to create WebM: {result.stderr.decode()}")
            return False
        
        # Read WebM and create realistic chunks
        with open(webm_path, 'rb') as f:
            webm_data = f.read()
        
        print(f"✅ Created 16kHz WebM audio: {len(webm_data)} bytes")
        
        # Create chunks that simulate 25ms intervals (like frontend)
        chunk_size = 600  # Realistic size for 25ms compressed speech
        chunks = []
        
        for i in range(0, len(webm_data), chunk_size):
            chunk = webm_data[i:i + chunk_size]
            chunks.append(chunk)
        
        print(f"📦 Created {len(chunks)} chunks of ~{chunk_size} bytes each")
        
        # Test with the backend
        success = await test_with_backend(chunks)
        
        # Cleanup
        try:
            os.unlink(wav_path)
            os.unlink(webm_path)
        except:
            pass
        
        return success
        
    except Exception as e:
        print(f"❌ Pipeline test failed: {e}")
        return False

async def test_with_backend(chunks):
    """Test chunks with the actual backend"""
    try:
        uri = "ws://localhost:8000/ws/understand"
        async with websockets.connect(uri) as websocket:
            print("🔌 Connected to backend")
            
            # Wait for connection message
            connection_msg = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            print(f"📨 Connection established")
            
            # Send chunks with realistic timing
            start_time = time.time()
            responses_received = []
            understanding_response = None
            
            for i, chunk in enumerate(chunks):
                await websocket.send(chunk)
                print(f"📤 Sent chunk {i+1}/{len(chunks)} ({len(chunk)} bytes)")
                
                # Check for responses (non-blocking)
                try:
                    while True:
                        response = await asyncio.wait_for(websocket.recv(), timeout=0.05)
                        if isinstance(response, str):
                            data = json.loads(response)
                            responses_received.append(data)
                            
                            response_type = data.get('type', 'unknown')
                            
                            if response_type == 'audio_feedback':
                                print(f"   📥 Audio feedback received")
                            elif "response" in data:
                                understanding_response = data
                                total_time = time.time() - start_time
                                print(f"   🎉 Understanding response received in {total_time:.2f}s!")
                                print(f"   📝 Response: {data['response'][:100]}...")
                                break
                            else:
                                print(f"   📥 Response: {response_type}")
                                
                except asyncio.TimeoutError:
                    pass
                
                # Break if we got understanding response
                if understanding_response:
                    break
                
                # Realistic timing (25ms between chunks)
                await asyncio.sleep(0.025)
            
            # If no response yet, wait for final processing
            if not understanding_response:
                print("⏳ Waiting for final processing...")
                try:
                    while True:
                        response = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                        if isinstance(response, str):
                            data = json.loads(response)
                            responses_received.append(data)
                            
                            response_type = data.get('type', 'unknown')
                            print(f"   📥 Final response: {response_type}")
                            
                            if "response" in data:
                                understanding_response = data
                                total_time = time.time() - start_time
                                print(f"   🎉 Understanding response received in {total_time:.2f}s!")
                                print(f"   📝 Response: {data['response'][:100]}...")
                                break
                                
                except asyncio.TimeoutError:
                    print("   ⏰ Timeout waiting for response")
            
            total_time = time.time() - start_time
            
            # Analyze results
            print(f"\n📊 TEST RESULTS:")
            print(f"   ⏱️  Total time: {total_time:.2f}s")
            print(f"   📦 Chunks sent: {len(chunks)}")
            print(f"   📥 Responses received: {len(responses_received)}")
            
            # Check for different response types
            audio_feedback_count = sum(1 for r in responses_received if r.get('type') == 'audio_feedback')
            buffering_count = sum(1 for r in responses_received if r.get('buffering'))
            
            print(f"   🔊 Audio feedback responses: {audio_feedback_count}")
            print(f"   📊 Buffering responses: {buffering_count}")
            
            if understanding_response:
                print(f"   ✅ Understanding response: YES")
                print(f"   📝 Response length: {len(understanding_response.get('response', ''))}")
                return True
            else:
                print(f"   ❌ Understanding response: NO")
                return False
                
    except Exception as e:
        print(f"❌ Backend test failed: {e}")
        return False

async def main():
    """Run the final live microphone integration test"""
    print("🚀 FINAL LIVE MICROPHONE INTEGRATION TEST")
    print("Testing complete speech-to-response pipeline with enhanced WebM buffering")
    print("=" * 80)
    
    success = await test_complete_pipeline()
    
    print("=" * 80)
    if success:
        print("✅ LIVE MICROPHONE INTEGRATION TEST PASSED!")
        print("🎉 The system successfully processes live audio chunks and generates responses!")
        print("🎤 Ready for real microphone input through the web interface!")
    else:
        print("❌ LIVE MICROPHONE INTEGRATION TEST FAILED!")
        print("🔧 The system needs further debugging for live audio processing")
    
    print("=" * 80)
    return success

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
