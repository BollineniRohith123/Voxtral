#!/usr/bin/env python3
"""
Debug WebM Conversion Issue
Test what happens when we try to convert WebM chunks with FFmpeg
"""

import subprocess
import tempfile
import os

def test_webm_chunk_conversion():
    """Test FFmpeg conversion of a small WebM chunk"""
    print("🔍 Testing WebM chunk conversion with FFmpeg...")
    
    try:
        # Create a proper WebM file first
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as wav_file:
            wav_path = wav_file.name
        
        # Generate test audio
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-f', 'lavfi',
            '-i', 'sine=frequency=440:duration=1',
            '-ar', '16000',
            '-ac', '1',
            '-c:a', 'pcm_s16le',
            wav_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        if result.returncode != 0:
            print(f"❌ Failed to create test WAV: {result.stderr.decode()}")
            return
        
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
            return
        
        # Read the complete WebM file
        with open(webm_path, 'rb') as f:
            complete_webm = f.read()
        
        print(f"✅ Created complete WebM file: {len(complete_webm)} bytes")
        
        # Test 1: Convert complete WebM file
        print("\n🧪 Test 1: Converting complete WebM file...")
        success = test_ffmpeg_conversion(complete_webm, "complete WebM")
        
        # Test 2: Convert first 1000 bytes (chunk)
        print("\n🧪 Test 2: Converting first 1000 bytes (simulating chunk)...")
        chunk = complete_webm[:1000]
        success = test_ffmpeg_conversion(chunk, "1000-byte chunk")
        
        # Test 3: Convert first 5000 bytes (larger chunk)
        print("\n🧪 Test 3: Converting first 5000 bytes (larger chunk)...")
        if len(complete_webm) >= 5000:
            larger_chunk = complete_webm[:5000]
            success = test_ffmpeg_conversion(larger_chunk, "5000-byte chunk")
        else:
            print("⚠️ WebM file too small for 5000-byte test")
        
        # Test 4: Try to understand WebM structure
        print("\n🔍 WebM file structure analysis:")
        print(f"First 32 bytes (hex): {complete_webm[:32].hex()}")
        print(f"First 32 bytes (ascii): {complete_webm[:32]}")
        
        # Cleanup
        try:
            os.unlink(wav_path)
            os.unlink(webm_path)
        except:
            pass
            
    except Exception as e:
        print(f"❌ Test failed: {e}")

def test_ffmpeg_conversion(webm_data, description):
    """Test FFmpeg conversion of WebM data"""
    try:
        # Write to temporary file
        with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as temp_file:
            temp_file.write(webm_data)
            temp_path = temp_file.name
        
        # Try FFmpeg conversion
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'warning',  # Show warnings
            '-i', temp_path,
            '-acodec', 'pcm_s16le',
            '-ac', '1',
            '-ar', '16000',
            '-f', 's16le',
            '-'
        ]
        
        result = subprocess.run(cmd, capture_output=True, timeout=5)
        
        # Cleanup
        try:
            os.unlink(temp_path)
        except:
            pass
        
        if result.returncode == 0:
            print(f"✅ {description}: SUCCESS - {len(webm_data)} bytes -> {len(result.stdout)} PCM bytes")
            return True
        else:
            print(f"❌ {description}: FAILED")
            print(f"   Return code: {result.returncode}")
            if result.stderr:
                stderr_text = result.stderr.decode().strip()
                if stderr_text:
                    print(f"   Error: {stderr_text}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"⏰ {description}: TIMEOUT")
        return False
    except Exception as e:
        print(f"❌ {description}: EXCEPTION - {e}")
        return False

if __name__ == "__main__":
    test_webm_chunk_conversion()
