#!/usr/bin/env python3
"""
Create a test audio file for testing Voxtral backend processing
"""
import wave
import numpy as np
import struct

def create_speech_like_audio():
    """Create a speech-like audio pattern for testing"""
    sample_rate = 16000  # 16kHz as expected by Voxtral
    duration = 5.0  # 5 seconds
    
    # Create time array
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    
    # Create speech-like pattern with multiple frequencies
    # Simulate formants (speech resonances)
    f1 = 800   # First formant
    f2 = 1200  # Second formant
    f3 = 2400  # Third formant
    
    # Create complex waveform that resembles speech
    signal = (
        0.3 * np.sin(2 * np.pi * f1 * t) +
        0.2 * np.sin(2 * np.pi * f2 * t) +
        0.1 * np.sin(2 * np.pi * f3 * t)
    )
    
    # Add some amplitude modulation to simulate speech patterns
    envelope = 0.5 * (1 + np.sin(2 * np.pi * 3 * t))  # 3Hz modulation
    signal = signal * envelope
    
    # Add some noise to make it more realistic
    noise = 0.05 * np.random.normal(0, 1, len(signal))
    signal = signal + noise
    
    # Normalize and convert to 16-bit
    signal = signal / np.max(np.abs(signal)) * 0.8  # Prevent clipping
    signal_16bit = (signal * 32767).astype(np.int16)
    
    return signal_16bit, sample_rate

def save_wav_file(filename, audio_data, sample_rate):
    """Save audio data as WAV file"""
    with wave.open(filename, 'w') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data.tobytes())

def create_simple_tone():
    """Create a simple test tone"""
    sample_rate = 16000
    duration = 3.0
    frequency = 440.0  # A4 note
    
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    signal = 0.3 * np.sin(2 * np.pi * frequency * t)
    signal_16bit = (signal * 32767).astype(np.int16)
    
    return signal_16bit, sample_rate

if __name__ == "__main__":
    print("Creating test audio files...")
    
    # Create speech-like audio
    speech_audio, sr = create_speech_like_audio()
    save_wav_file("test_speech_like.wav", speech_audio, sr)
    print(f"✅ Created test_speech_like.wav ({len(speech_audio)} samples, {sr}Hz)")
    
    # Create simple tone
    tone_audio, sr = create_simple_tone()
    save_wav_file("test_tone.wav", tone_audio, sr)
    print(f"✅ Created test_tone.wav ({len(tone_audio)} samples, {sr}Hz)")
    
    print("Test audio files ready for backend testing!")
