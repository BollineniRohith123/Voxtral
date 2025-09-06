#!/usr/bin/env python3
"""
Simple WebSocket test client for Voxtral Understanding service
"""
import asyncio
import websockets
import json
import base64
import numpy as np

async def test_websocket_connection():
    """Test WebSocket connection to the Voxtral service"""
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

            # Create test audio data - longer duration for gap detection
            sample_rate = 16000
            speech_duration = 2.0  # 2 seconds of speech
            silence_duration = 0.5  # 0.5 seconds of silence (> 300ms gap threshold)

            # Generate speech-like audio (multiple sine waves)
            t_speech = np.linspace(0, speech_duration, int(sample_rate * speech_duration), False)
            speech_audio = (
                np.sin(2 * np.pi * 440 * t_speech) * 0.3 +  # 440Hz
                np.sin(2 * np.pi * 880 * t_speech) * 0.2 +  # 880Hz
                np.sin(2 * np.pi * 220 * t_speech) * 0.1    # 220Hz
            )

            # Generate silence
            silence_samples = int(sample_rate * silence_duration)
            silence_audio = np.zeros(silence_samples)

            # Combine speech + silence
            full_audio = np.concatenate([speech_audio, silence_audio])

            # Convert to 16-bit PCM bytes
            audio_bytes = (full_audio * 32767).astype(np.int16).tobytes()

            print(f"📤 Sending test audio: {speech_duration}s speech + {silence_duration}s silence ({len(audio_bytes)} bytes)...")

            # Send audio data in chunks to simulate real-time streaming
            chunk_size = 3200  # 100ms chunks at 16kHz
            for i in range(0, len(audio_bytes), chunk_size):
                chunk = audio_bytes[i:i+chunk_size]
                await websocket.send(chunk)
                await asyncio.sleep(0.1)  # 100ms delay between chunks
                print(f"📤 Sent chunk {i//chunk_size + 1}/{(len(audio_bytes) + chunk_size - 1)//chunk_size}")

            print("⏳ Waiting for responses...")

            # Wait for multiple responses
            responses_received = 0
            max_responses = 5

            while responses_received < max_responses:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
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

            print("✅ WebSocket test completed successfully!")
            
    except websockets.exceptions.ConnectionRefused:
        print("❌ Connection refused - is the server running on port 8000?")
    except Exception as e:
        print(f"❌ WebSocket test failed: {e}")

if __name__ == "__main__":
    print("🧪 Testing Voxtral WebSocket connectivity...")
    asyncio.run(test_websocket_connection())
