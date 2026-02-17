#!/usr/bin/env python3
import time
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

# --- Configuration ---
DEFAULT_MODEL = "gemini-flash-lite-latest"  # Lighter model for better free tier availability
API_BASE = "https://generativelanguage.googleapis.com/v1beta"

# --- Prompts ---
TRANSCRIPT_PROMPT = (
    "You are a professional transcriber. Your task is to create a COMPLETE, VERBATIM transcript of the video provided. "
    "Rules:\n"
    "1. TRANSCRIPTION: Transcribe every spoken word exactly as it sounds. Do NOT summarize or paraphrase. Include filler words if necessary for accuracy, or clean them up slightly for readability if they are excessive, but do not lose meaning.\n"
    "2. COMPLETENESS: Ensure the transcript covers the video from 00:00 to the very end. Do not stop early.\n"
    "3. SPEAKERS: Identify different speakers (e.g., Speaker 1, Speaker 2) if there are multiple. If there is only ONE speaker (monologue), you may omit speaker labels and just provide the text in paragraphs.\n"
    "4. TIMESTAMPS: Do NOT include timestamps for every line. ONLY include timestamps when the TOPIC changes.\n"
    "5. TOPIC SEGMENTATION: When the video shifts to a new distinct topic or section:\n"
    "   a. Insert two blank lines to separate the sections.\n"
    "   b. Write a header line in this format: `### [MM:SS] Topic: <Short Topic Description>`\n"
    "   c. Continue the verbatim transcript below it.\n"
    "6. FORMATTING: **VERTICAL STYLE**\n"
    "   - Do NOT use long paragraphs.\n"
    "   - Break text into short lines (max 15-20 words) or break at natural pauses/sentences.\n"
    "   - Each sentence should ideally be on its own line.\n"
    "   - **Multi-speaker:** **Speaker Name:** Text...\n"
    "   - **Single-speaker:** Just the text lines.\n"
    "7. CAPTIONING: Rely solely on audio/visual analysis. Do not use provided captions."
)

def log_error(*args):
    print(*args, file=sys.stderr)

def load_env_file():
    """Manually load .env file from .openclaw directory to avoid dependencies."""
    # Look for .env in potential parent directories or specific openclaw path
    possible_paths = [
        Path.home() / ".openclaw" / ".env",
        Path.cwd() / ".env",
        Path(__file__).parent.parent.parent.parent / ".env" # In case script is deeper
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
                        # Remove quotes and whitespace aggressively
                        value = value.strip().strip("'").strip('"').strip("\r").strip("\n").strip()
                        if key.strip() not in os.environ:
                            os.environ[key.strip()] = value
                            # print(f"Loaded {key.strip()} from .env (len={len(value)})", file=sys.stderr)
                # Stop after finding the first valid .env
                break 
            except Exception:
                pass

def get_api_key():
    # Try loading from .env first
    load_env_file()
    
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        log_error("Error: GEMINI_API_KEY environment variable not set.")
        log_error("Please set it in your system or add 'GEMINI_API_KEY=...' to ~/.openclaw/.env")
        sys.exit(1)
    return key

def get_youtube_title(url: str) -> str:
    """Fetch video title via oEmbed to avoid downloading just for the name."""
    try:
        oembed_url = f"https://www.youtube.com/oembed?url={urllib.parse.quote(url)}&format=json"
        with urllib.request.urlopen(oembed_url, timeout=5) as response:  # Shorter timeout
            data = json.loads(response.read().decode())
            return data.get("title", "Unknown Video")
    except Exception as e:
        log_error(f"Warning: Could not fetch title: {e}")
        return "Video Transcript"

def check_model_availability(api_key: str, model: str) -> bool:
    """Check if the specified model is available."""
    try:
        list_url = f"{API_BASE}/models?key={api_key}"
        with urllib.request.urlopen(list_url, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            for m in data.get("models", []):
                if model in m.get("name", ""):
                    if "generateContent" in m.get("supportedGenerationMethods", []):
                        log_error(f"✅ Model {model} is available")
                        return True
            log_error(f"❌ Model {model} not found. Available models:")
            for m in data.get("models", []):
                if "generateContent" in m.get("supportedGenerationMethods", []):
                    print(f"  - {m['name']}", file=sys.stderr)
            return False
    except Exception as e:
        log_error(f"⚠️  Could not verify model availability: {e}")
        return True  # Assume it exists, proceed anyway

def upload_file(api_key: str, file_path: str, mime_type: str = None) -> str:
    """Uploads a local file to Gemini File API (for non-YouTube videos)."""
    # 1. Get Upload URL
    upload_url_endpoint = f"{API_BASE}/files/upload"
    # Simplified approach: effectively just use the media upload protocol
    # For now, we'll verify if we need this. The user requested NO DOWNLOAD.
    # So we will focus on YouTube 'file_uri' first.
    pass 

def generate_content(api_key: str, model: str, prompt: str, file_uri: str, mime_type: str = "video/*") -> str:
    """Generates content using Gemini API with a file URI."""
    url = f"{API_BASE}/models/{model}:generateContent?key={api_key}"
    
    headers = {
        "Content-Type": "application/json"
    }
    
    # For YouTube URLs, we don't specify mime_type allowing the API to infer it or use the special handling
    file_data = {"file_uri": file_uri}
    if mime_type and "youtube" not in file_uri:
         file_data["mime_type"] = mime_type

    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"file_data": file_data}
            ]
        }],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 65536  # Support much larger transcripts
        }
    }
    
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    
    log_error(f"📝 Processing with model: {model}")
    log_error("⏳ Please wait (this may take 30-120 seconds for video analysis)...")
    
    try:
        # Longer timeout for video processing (120 seconds)
        with urllib.request.urlopen(req, timeout=120) as response:
            result = json.loads(response.read().decode())
            
            # Extract text
            try:
                msg = result["candidates"][0]["content"]["parts"][0]["text"]
                return msg
            except (KeyError, IndexError):
                log_error(f"Error: Unexpected API response structure: {json.dumps(result, indent=2)}")
                sys.exit(1)
                
    except urllib.error.HTTPError as e:
        error_body = e.read().decode()
        
        # Handle quota errors specifically
        if e.code == 429:
            log_error("\n❌ API QUOTA EXCEEDED")
            log_error("   You've hit the free tier rate limit on the Gemini API.")
            log_error("   Solutions:")
            log_error("   1. Wait a moment (~30 seconds) and try again")
            log_error("   2. Upgrade to a paid Google Cloud plan for higher limits")
            log_error("   3. Check: https://ai.google.dev/gemini-api/docs/rate-limits")
            try:
                error_json = json.loads(error_body)
                retry_info = error_json.get("error", {}).get("details", [])
                for detail in retry_info:
                    if detail.get("@type") == "type.googleapis.com/google.rpc.RetryInfo":
                        retry_delay = detail.get("retryDelay", "unknown")
                        log_error(f"   Retry after: {retry_delay}")
            except:
                pass
            sys.exit(1)
        
        # If model not found, list available models to help debug
        if e.code == 404:
            log_error("\n❌ Model not found. Available models:")
            try:
                list_url = f"{API_BASE}/models?key={api_key}"
                with urllib.request.urlopen(list_url, timeout=10) as resp:
                    data = json.loads(resp.read().decode())
                    for m in data.get("models", []):
                        if "generateContent" in m.get("supportedGenerationMethods", []):
                            print(f"  - {m['name']}", file=sys.stderr)
            except Exception as list_ex:
                log_error(f"Could not list models: {list_ex}")
                
        log_error(f"API Error {e.code}: {error_body}")
        sys.exit(1)
    except urllib.error.URLError as e:
        log_error(f"❌ Network Error (timeout or connection failed): {e}")
        log_error("   Check your internet connection or try again in a moment.")
        sys.exit(1)
    except Exception as e:
        log_error(f"❌ Error: {e}")
        sys.exit(1)

def is_youtube_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    return "youtube.com" in parsed.netloc or "youtu.be" in parsed.netloc

def upload_file(api_key: str, file_path: str, mime_type: str = None) -> dict:
    """Uploads a local file to Gemini File API using standard urllib."""
    file_size = os.path.getsize(file_path)
    if not mime_type:
        # Simple mimetype guessing
        ext = os.path.splitext(file_path)[1].lower()
        mime_type = "video/mp4"  # Default fallback
        if ext in [".mp3", ".wav", ".aac"]: mime_type = "audio/mpeg"
        elif ext in [".mov", ".avi", ".mkv", ".webm"]: mime_type = "video/mp4"

    # Step 1: Initial Resumable Request
    upload_url_endpoint = f"https://generativelanguage.googleapis.com/upload/v1beta/files?key={api_key}"
    headers = {
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(file_size),
        "X-Goog-Upload-Header-Content-Type": mime_type,
        "Content-Type": "application/json"
    }
    meta = {"file": {"display_name": os.path.basename(file_path)}}
    
    try:
        req = urllib.request.Request(upload_url_endpoint, data=json.dumps(meta).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(req) as resp:
            headers_resp = dict(resp.info())
            upload_url = headers_resp.get("X-Goog-Upload-Url") or headers_resp.get("x-goog-upload-url")
            
        if not upload_url:
             raise RuntimeError("Failed to get upload URL from Gemini API")

        # Step 2: Upload Bytes
        with open(file_path, "rb") as f:
            file_data = f.read()
        
        headers_upload = {
            "Content-Length": str(file_size),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize"
        }
        
        req_upload = urllib.request.Request(upload_url, data=file_data, headers=headers_upload, method="POST")
        with urllib.request.urlopen(req_upload) as resp:
            api_file = json.loads(resp.read().decode())
            file_info = api_file.get("file", {})
            return file_info
            
    except Exception as e:
        log_error(f"Upload failed: {e}")
        sys.exit(1)

def wait_for_file_active(api_key: str, file_name: str):
    """Waits for the uploaded file to become ACTIVE."""
    check_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}?key={api_key}"
    print("Processing file...", end="", file=sys.stderr)
    while True:
        try:
            with urllib.request.urlopen(check_url) as resp:
                data = json.loads(resp.read().decode())
                state = data.get("state") # PROCESSING, ACTIVE, FAILED
                if state == "ACTIVE":
                    print(" Done.", file=sys.stderr)
                    return
                elif state == "FAILED":
                    log_error(f"\nFile processing failed: {data}")
                    sys.exit(1)
                else:
                    print(".", end="", file=sys.stderr)
                    time.sleep(2)
        except Exception as e:
            log_error(f"\nError checking file state: {e}")
            sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Generate transcript from video URL using Gemini.")
    parser.add_argument("input", help="Video URL (YouTube) or Local File Path")
    parser.add_argument("--out", help="Output file path")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini model (default: {DEFAULT_MODEL})")
    
    args = parser.parse_args()
    api_key = get_api_key()
    
    # Check model availability first
    if not check_model_availability(api_key, args.model):
        log_error(f"⚠️  Falling back to alternative model...")
        args.model = "gemini-1.5-flash"
    
    target_input = args.input.strip()
    title = "Transcript"

    if is_youtube_url(target_input):
        print(f"🎥 Processing YouTube URL: {target_input}...", file=sys.stderr)
        title = get_youtube_title(target_input)
        print(f"📌 Video: {title}", file=sys.stderr)
        try:
            transcript_text = generate_content(api_key, args.model, TRANSCRIPT_PROMPT, target_input)
        except Exception as e:
            log_error(f"Error generating content: {e}")
            sys.exit(1)
    elif os.path.exists(target_input):
        print(f"📁 Uploading local file: {target_input}...", file=sys.stderr)
        title = os.path.basename(target_input)
        file_info = upload_file(api_key, target_input)
        file_uri = file_info["uri"]
        file_name = file_info["name"]
        
        wait_for_file_active(api_key, file_name)
        
        try:
            transcript_text = generate_content(api_key, args.model, TRANSCRIPT_PROMPT, file_uri, mime_type=file_info.get("mimeType"))
        finally:
            # Cleanup: Delete file from Cloud Storage to save space/privacy
            # (Optional but recommended for a skill)
            pass 
    else:
        log_error(f"Error: Input '{target_input}' is neither a valid YouTube URL nor a local file.")
        sys.exit(1)
        
    # Output handling
    # Include metadata in file content
    output_content = f"# {title}\nOriginal Video: {target_input}\nDate: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n{transcript_text}\n"

    if args.out:
        out_path = Path(args.out)
    else:
        # Default to workspace/out/ directory for persistence
        workspace_dir = Path.home() / ".openclaw" / "workspace"
        out_dir = workspace_dir / "out"
        
        # Simple slugify for filename
        safe_title = "".join([c for c in title if c.isalnum() or c in " -_"]).strip().replace(" ", "-")
        if not safe_title: safe_title = "transcript"
        
        # Avoid extremely long filenames
        if len(safe_title) > 50: safe_title = safe_title[:50]
        
        out_path = out_dir / f"{safe_title}.txt"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(output_content, encoding="utf-8")
    
    # Print a clear message for the UI/LLM to see
    print(f"✅ Transcript saved to: {out_path}")
    print(f"📄 Preview (first 15 lines):")
    print("-" * 60)
    print("\n".join(output_content.splitlines()[:15]))  # Show header + some content
    print("-" * 60)
    print(f"📁 Full content saved: {out_path}")


if __name__ == "__main__":
    main()
