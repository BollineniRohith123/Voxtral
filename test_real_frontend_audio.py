#!/usr/bin/env python3
"""
Test Real Frontend Audio Processing
Create a test that more accurately simulates the frontend MediaRecorder behavior
"""

import asyncio
import websockets
import json
import time
import subprocess
import tempfile
import os

async def test_real_frontend_simulation():
    """Test with audio that simulates real frontend MediaRecorder chunks"""
    print("🎤 Testing Real Frontend Audio Simulation...")
    
    try:
        # Create a longer audio file to simulate real speech
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as wav_file:
            wav_path = wav_file.name
        
        # Generate 3 seconds of varied audio (simulating speech)
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-f', 'lavfi',
            '-i', 'sine=frequency=440:duration=3',
            '-ar', '48000',  # Use 48kHz like browser audio
            '-ac', '1',
            '-c:a', 'pcm_s16le',
            wav_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=15)
        if result.returncode != 0:
            print(f"❌ Failed to create test audio: {result.stderr.decode()}")
            return False
        
        print("✅ Created test audio file")
        
        # Test different WebM encoding strategies that match frontend behavior
        strategies = [
            {
                'name': 'Frontend-like (Opus 48kHz)',
                'codec': 'libopus',
                'sample_rate': '48000',
                'bitrate': '64k'
            },
            {
                'name': 'Backend-optimized (Opus 16kHz)', 
                'codec': 'libopus',
                'sample_rate': '16000',
                'bitrate': '32k'
            }
        ]
        
        for strategy in strategies:
            print(f"\n🧪 Testing {strategy['name']}...")
            success = await test_webm_strategy(wav_path, strategy)
            if success:
                print(f"✅ {strategy['name']} worked!")
                return True
            else:
                print(f"❌ {strategy['name']} failed")
        
        # Cleanup
        try:
            os.unlink(wav_path)
        except:
            pass
        
        return False
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

async def test_webm_strategy(wav_path, strategy):
    """Test a specific WebM encoding strategy"""
    try:
        # Create WebM with the specified strategy
        with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as webm_file:
            webm_path = webm_file.name
        
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-i', wav_path,
            '-c:a', strategy['codec'],
            '-ar', strategy['sample_rate'],
            '-b:a', strategy['bitrate'],
            '-ac', '1',
            webm_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        if result.returncode != 0:
            print(f"   ❌ Failed to create WebM: {result.stderr.decode()}")
            return False
        
        # Read WebM and create realistic chunks
        with open(webm_path, 'rb') as f:
            webm_data = f.read()
        
        print(f"   📁 Created WebM: {len(webm_data)} bytes")
        
        # Create chunks that simulate 25ms intervals (like frontend)
        # For 48kHz audio, 25ms = ~1200 samples = ~2400 bytes raw
        # But WebM chunks will be smaller due to compression
        chunk_size = 800  # Realistic size for 25ms compressed audio
        chunks = []
        
        for i in range(0, len(webm_data), chunk_size):
            chunk = webm_data[i:i + chunk_size]
            chunks.append(chunk)
        
        print(f"   📦 Created {len(chunks)} chunks of ~{chunk_size} bytes each")
        
        # Test with the backend
        success = await test_chunks_with_backend(chunks, strategy['name'])
        
        # Cleanup
        try:
            os.unlink(webm_path)
        except:
            pass
        
        return success
        
    except Exception as e:
        print(f"   ❌ Strategy failed: {e}")
        return False

async def test_chunks_with_backend(chunks, strategy_name):
    """Test chunks with the actual backend"""
    try:
        uri = "ws://localhost:8000/ws/understand"
        async with websockets.connect(uri) as websocket:
            print(f"   🔌 Connected to backend")
            
            # Wait for connection message
            connection_msg = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            
            # Send chunks with realistic timing
            start_time = time.time()
            responses_received = []
            
            for i, chunk in enumerate(chunks[:20]):  # Send first 20 chunks (500ms of audio)
                await websocket.send(chunk)
                print(f"   📤 Sent chunk {i+1}/20 ({len(chunk)} bytes)")
                
                # Check for responses
                try:
                    while True:
                        response = await asyncio.wait_for(websocket.recv(), timeout=0.05)
                        if isinstance(response, str):
                            data = json.loads(response)
                            responses_received.append(data)
                            
                            response_type = data.get('type', 'unknown')
                            print(f"   📥 Response: {response_type}")
                            
                            # Check for successful understanding
                            if "response" in data:
                                total_time = time.time() - start_time
                                print(f"   🎉 SUCCESS! Got understanding response in {total_time:.2f}s")
                                print(f"   📝 Response preview: {data['response'][:50]}...")
                                return True
                                
                except asyncio.TimeoutError:
                    pass
                
                # Realistic timing (25ms between chunks)
                await asyncio.sleep(0.025)
            
            # Wait for final processing
            print(f"   ⏳ Waiting for final processing...")
            try:
                while True:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    if isinstance(response, str):
                        data = json.loads(response)
                        responses_received.append(data)
                        
                        response_type = data.get('type', 'unknown')
                        print(f"   📥 Final response: {response_type}")
                        
                        if "response" in data:
                            total_time = time.time() - start_time
                            print(f"   🎉 SUCCESS! Got understanding response in {total_time:.2f}s")
                            print(f"   📝 Response preview: {data['response'][:50]}...")
                            return True
                            
            except asyncio.TimeoutError:
                print(f"   ⏰ Timeout waiting for response")
            
            total_time = time.time() - start_time
            print(f"   📊 Test completed in {total_time:.2f}s")
            print(f"   📊 Chunks sent: {len(chunks[:20])}")
            print(f"   📊 Responses received: {len(responses_received)}")
            
            # Check for buffering responses
            buffering_responses = [r for r in responses_received if r.get('buffering')]
            if buffering_responses:
                print(f"   ✅ Buffering working: {len(buffering_responses)} buffering responses")
                return True
            else:
                print(f"   ❌ No buffering responses - system not working")
                return False
                
    except Exception as e:
        print(f"   ❌ Backend test failed: {e}")
        return False

async def main():
    """Run the real frontend simulation test"""
    print("🚀 Starting Real Frontend Audio Simulation")
    print("Testing audio processing that matches browser MediaRecorder behavior")
    print("=" * 70)
    
    success = await test_real_frontend_simulation()
    
    print("=" * 70)
    if success:
        print("✅ Real Frontend Simulation PASSED!")
        print("🎉 Found a working audio strategy!")
    else:
        print("❌ Real Frontend Simulation FAILED!")
        print("🔧 Need to investigate further")
    
    return success

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
