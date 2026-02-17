# Universal Transcriptor 🎥

A robust OpenClaw skill that generates verbatim transcripts for YouTube videos using Google Gemini 1.5 Flash. It works directly from URLs (no downloading required) and produces clean, formatted text files.

![Universal Transcriptor](https://img.shields.io/badge/OpenClaw-Skill-blue) ![Python](https://img.shields.io/badge/Language-Python-green) ![License](https://img.shields.io/badge/License-MIT-yellow)

## Features

- **No Downloads:** Directly processes YouTube URLs via Gemini API.
- **Verbatim Output:** Captures every word. No summaries.
- **Topic Segmentation:** Automatically inserts `### [MM:SS] Topic: ...` headers.
- **Vertical Formatting:** Easy-to-read, short lines (optimized for LLM reading).
- **Metadata:** Include original URL and date in the file header.
- **Auto-Save:** Saves all transcripts to your `workspace/out/` folder.

## Installation

1.  Clone this repository into your OpenClaw `skills` folder:
    ```bash
    cd ~/.openclaw/workspace/skills
    git clone https://github.com/Start-Automating/universal-transcriptor.git
    ```

2.  **Add your Gemini API Key:**
    Open your `~/.openclaw/.env` file and add:
    ```env
    GEMINI_API_KEY=AI...your_key_here...
    ```

## Usage

### 1. Transcribe a YouTube Video
Just ask your OpenClaw agent:
> "Transcibe this video: https://youtu.be/..."

Or run manually:
```bash
python skills/universal-transcriptor/scripts/universal_transcript.py "https://youtu.be/..."
```

### 2. Transcribe a Local File
```bash
python scripts/universal_transcript.py "C:\Path\To\MyRecording.mp4"
```

## How It Works
The script uses Google's specialized `1.5 Flash` model (via free tier API) which can "watch" videos directly via URL. This is faster and more reliable than traditional audio-to-text libraries.

## Contributing
Pull requests are welcome!

## License
MIT License
