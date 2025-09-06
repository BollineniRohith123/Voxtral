#!/usr/bin/env python3
"""
WebSocket test with real audio file for Voxtral Understanding service
"""
import asyncio
import websockets
import json
import subprocess
import tempfile
import os

async def create_test_webm_audio():
    """Create a test WebM audio file with speech-like content"""
    try:
        # Create a temporary WAV file first
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as wav_file:
            wav_path = wav_file.name
        
        # Generate a test audio file using FFmpeg (sine wave that sounds like speech)
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-f', 'lavfi',
            '-i', 'sine=frequency=440:duration=2',  # 2 seconds of 440Hz tone
            '-ar', '16000',  # 16kHz sample rate
            '-ac', '1',      # Mono
            '-c:a', 'pcm_s16le',
            wav_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        if result.returncode != 0:
            print(f"Failed to create WAV: {result.stderr.decode()}")
            return None
        
        # Convert WAV to WebM
        with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as webm_file:
            webm_path = webm_file.name
        
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-i', wav_path,
            '-c:a', 'libopus',  # Opus codec for WebM
            '-b:a', '64k',      # Bitrate
            webm_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        if result.returncode != 0:
            print(f"Failed to create WebM: {result.stderr.decode()}")
            return None
        
        # Read the WebM file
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

async def test_websocket_with_real_audio():
    """Test WebSocket connection with real WebM audio"""
    uri = "ws://localhost:8000/ws/understand"
    
    try:
        print("🔌 Connecting to WebSocket...")
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected successfully!")
            
            # Wait for connection message
            connection_msg = await websocket.recv()
            if isinstance(connection_msg, str):
                data = json.loads(connection_msg)
                print("📥 Connection message:")
                print(json.dumps(data, indent=2))
            
            # Create test WebM audio
            print("🎵 Creating test WebM audio...")
            webm_data = await create_test_webm_audio()
            
            if not webm_data:
                print("❌ Failed to create test audio")
                return
            
            print(f"📤 Sending WebM audio data ({len(webm_data)} bytes)...")
            
            # Send the WebM audio data
            await websocket.send(webm_data)
            
            print("⏳ Waiting for responses...")
            
            # Wait for multiple responses
            responses_received = 0
            max_responses = 10
            
            while responses_received < max_responses:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                    responses_received += 1
                    
                    if isinstance(response, str):
                        # JSON response
                        data = json.loads(response)
                        print(f"📥 Response {responses_received}:")
                        print(json.dumps(data, indent=2))
                        
                        if "response" in data:
                            print(f"🧠 Understanding: {data['response']}")
                        if "processing_time_ms" in data:
                            print(f"⏱️  Processing time: {data['processing_time_ms']:.0f}ms")
                        if "sub_200ms" in data:
                            print(f"🎯 Sub-200ms target: {'✅' if data['sub_200ms'] else '❌'}")
                        
                        # If we got a final understanding response, we can stop
                        if "response" in data and data.get("type") != "audio_feedback":
                            print("✅ Received final understanding response!")
                            break
                            
                    else:
                        print(f"📥 Received binary response: {len(response)} bytes")
                        
                except asyncio.TimeoutError:
                    print("⏰ Timeout waiting for more responses")
                    break
                
            print("✅ WebSocket test with real audio completed!")
            
    except websockets.exceptions.ConnectionRefused:
        print("❌ Connection refused - is the server running on port 8000?")
    except Exception as e:
        print(f"❌ WebSocket test failed: {e}")

if __name__ == "__main__":
    print("🧪 Testing Voxtral WebSocket with real WebM audio...")
    asyncio.run(test_websocket_with_real_audio())
