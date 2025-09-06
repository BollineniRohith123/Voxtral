#!/usr/bin/env python3
"""
Test WebM Buffering Fix for Real-time Audio Chunks
Simulates the frontend sending small WebM chunks and validates the buffering system works
"""

import asyncio
import websockets
import json
import time
import subprocess
import tempfile
import os

async def create_test_webm_chunks():
    """Create small WebM chunks similar to what the frontend sends"""
    try:
        # Create a longer test audio file first
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as wav_file:
            wav_path = wav_file.name
        
        # Generate 3 seconds of test audio
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-f', 'lavfi',
            '-i', 'sine=frequency=440:duration=3',
            '-ar', '16000',
            '-ac', '1',
            '-c:a', 'pcm_s16le',
            wav_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        if result.returncode != 0:
            print(f"❌ Failed to create test WAV: {result.stderr.decode()}")
            return []
        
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
            print(f"❌ Failed to create test WebM: {result.stderr.decode()}")
            return []
        
        # Read the WebM file and split into small chunks
        with open(webm_path, 'rb') as f:
            webm_data = f.read()
        
        # Split into chunks similar to frontend (around 1KB each)
        chunk_size = 1000
        chunks = []
        for i in range(0, len(webm_data), chunk_size):
            chunk = webm_data[i:i + chunk_size]
            chunks.append(chunk)
        
        # Cleanup
        try:
            os.unlink(wav_path)
            os.unlink(webm_path)
        except:
            pass
        
        print(f"✅ Created {len(chunks)} WebM chunks, total size: {len(webm_data)} bytes")
        return chunks
        
    except Exception as e:
        print(f"❌ Error creating test chunks: {e}")
        return []

async def test_webm_buffering():
    """Test the WebM buffering system with real-time chunks"""
    print("🧪 Testing WebM Buffering System...")
    
    # Create test chunks
    chunks = await create_test_webm_chunks()
    if not chunks:
        print("❌ Failed to create test chunks")
        return False
    
    try:
        # Connect to WebSocket
        uri = "ws://localhost:8000/ws/understand"
        async with websockets.connect(uri) as websocket:
            print("✅ Connected to WebSocket")
            
            # Wait for connection message
            connection_msg = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            print(f"📨 Connection message: {json.loads(connection_msg)['type']}")
            
            # Send chunks with realistic timing (25ms intervals like frontend)
            responses_received = []
            start_time = time.time()
            
            for i, chunk in enumerate(chunks):
                # Send chunk
                await websocket.send(chunk)
                print(f"📤 Sent chunk {i+1}/{len(chunks)} ({len(chunk)} bytes)")
                
                # Check for responses (non-blocking)
                try:
                    while True:
                        response = await asyncio.wait_for(websocket.recv(), timeout=0.1)
                        if isinstance(response, str):
                            data = json.loads(response)
                            responses_received.append(data)
                            print(f"📥 Response: {data.get('type', 'unknown')}")
                            
                            # Check for successful understanding response
                            if "response" in data:
                                total_time = time.time() - start_time
                                print(f"🎉 SUCCESS! Got understanding response in {total_time:.2f}s")
                                print(f"📝 Response: {data['response'][:100]}...")
                                return True
                                
                except asyncio.TimeoutError:
                    # No response yet, continue
                    pass
                
                # Simulate real-time timing (25ms between chunks)
                await asyncio.sleep(0.025)
            
            # Wait a bit more for final processing
            print("⏳ Waiting for final processing...")
            try:
                while True:
                    response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    if isinstance(response, str):
                        data = json.loads(response)
                        responses_received.append(data)
                        print(f"📥 Final response: {data.get('type', 'unknown')}")
                        
                        if "response" in data:
                            total_time = time.time() - start_time
                            print(f"🎉 SUCCESS! Got understanding response in {total_time:.2f}s")
                            print(f"📝 Response: {data['response'][:100]}...")
                            return True
                            
            except asyncio.TimeoutError:
                print("⏰ Timeout waiting for final response")
            
            total_time = time.time() - start_time
            print(f"📊 Test completed in {total_time:.2f}s")
            print(f"📊 Chunks sent: {len(chunks)}")
            print(f"📊 Responses received: {len(responses_received)}")
            
            # Check if we got buffering responses
            buffering_responses = [r for r in responses_received if r.get('buffering')]
            if buffering_responses:
                print(f"✅ Buffering system working: {len(buffering_responses)} buffering responses")
                return True
            else:
                print("❌ No buffering responses received")
                return False
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

async def main():
    """Run the WebM buffering test"""
    print("🚀 Starting WebM Buffering Test")
    print("Testing the fix for small real-time audio chunks")
    print("=" * 60)
    
    success = await test_webm_buffering()
    
    print("=" * 60)
    if success:
        print("✅ WebM Buffering Test PASSED!")
        print("🎉 The fix is working - small chunks are being buffered and processed!")
    else:
        print("❌ WebM Buffering Test FAILED!")
        print("🔧 The buffering system needs further debugging")
    
    return success

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
