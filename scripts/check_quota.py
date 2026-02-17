#!/usr/bin/env python3
"""Check Gemini API quota and available models without consuming quota."""
import os
import sys
import json
import urllib.request
from pathlib import Path

API_BASE = "https://generativelanguage.googleapis.com/v1beta"

def load_env_file():
    """Load .env file."""
    possible_paths = [
        Path.home() / ".openclaw" / ".env",
        Path.cwd() / ".env",
        Path(__file__).parent.parent.parent.parent / ".env"
    ]
    
    for env_path in possible_paths:
        if env_path.exists():
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#") or "=" not in line:
                            continue
                        key, value = line.split("=", 1)
                        value = value.strip().strip("'").strip('"').strip()
                        if key.strip() not in os.environ:
                            os.environ[key.strip()] = value
                break
            except Exception:
                pass

def get_api_key():
    load_env_file()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        print("❌ Error: GEMINI_API_KEY not found in environment or ~/.openclaw/.env")
        sys.exit(1)
    return key

def check_models():
    """List available models."""
    api_key = get_api_key()
    try:
        list_url = f"{API_BASE}/models?key={api_key}"
        print("📋 Fetching available models...\n")
        with urllib.request.urlopen(list_url, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            video_models = [m for m in data.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
            
            print(f"✅ Found {len(video_models)} available models:\n")
            for m in video_models:
                name = m.get("name", "").replace("models/", "")
                print(f"  • {name}")
            
            print("\n📌 Recommended for video transcription: gemini-2.0-flash or gemini-1.5-flash")
            return True
    except urllib.error.HTTPError as e:
        if e.code == 429:
            print("❌ API Quota Exceeded - You've hit the free tier limit")
            print("   Wait ~30 seconds and try again, or upgrade to paid plan")
            print("   See: https://ai.google.dev/gemini-api/docs/rate-limits")
        else:
            print(f"❌ API Error {e.code}: {e.read().decode()}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    check_models()
