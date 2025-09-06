#!/usr/bin/env python3
"""
Test script to send WAV audio directly to the backend and verify processing
"""
import asyncio
import websockets
import json
import time
import os

async def test_audio_processing():
    """Test sending WAV audio to backend"""
    
    # Test files to try
    test_files = [
        "test_speech_like.wav",
        "test_tone.wav", 
        "test_audio.wav"
    ]
    
    # Find available test file
    test_file = None
    for file in test_files:
        if os.path.exists(file):
            test_file = file
            break
    
    if not test_file:
        print("❌ No test audio file found!")
        return
    
    # Get file info
    file_size = os.path.getsize(test_file)
    print(f"📁 Using test file: {test_file} ({file_size} bytes)")
    
    try:
        # Connect to WebSocket - FIXED: Use correct endpoint
        print("🔌 Connecting to WebSocket...")
        uri = "ws://localhost:8000/ws/understand"
        
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected!")
            
            # Read audio file
            with open(test_file, 'rb') as f:
                audio_data = f.read()
            
            print(f"📤 Sending audio data: {len(audio_data)} bytes")
            
            # Send audio data
            await websocket.send(audio_data)
            print("✅ Audio data sent!")
            
            # Wait for response
            print("⏳ Waiting for backend response...")
            
            try:
                # Wait for response with timeout
                response = await asyncio.wait_for(websocket.recv(), timeout=60.0)
                
                # Try to parse as JSON
                try:
                    response_data = json.loads(response)
                    print("📥 Received JSON response:")
                    print(json.dumps(response_data, indent=2))
                    
                    # Check for transcription
                    if 'transcription' in response_data:
                        print(f"🎯 TRANSCRIPTION: {response_data['transcription']}")
                    
                    # Check for understanding
                    if 'understanding' in response_data:
                        print(f"🧠 UNDERSTANDING: {response_data['understanding']}")
                        
                    return True
                    
                except json.JSONDecodeError:
                    print(f"📥 Received text response: {response}")
                    return True
                    
            except asyncio.TimeoutError:
                print("⏰ Timeout waiting for response")
                return False
                
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

async def main():
    """Main test function"""
    print("🧪 Testing Backend Audio Processing")
    print("=" * 50)
    
    # Test multiple times
    for i in range(3):
        print(f"\n🔄 Test attempt {i+1}/3")
        success = await test_audio_processing()
        
        if success:
            print("✅ Test successful!")
            break
        else:
            print("❌ Test failed!")
            if i < 2:
                print("⏳ Waiting 5 seconds before retry...")
                await asyncio.sleep(5)
    
    print("\n🏁 Test completed!")

if __name__ == "__main__":
    asyncio.run(main())
