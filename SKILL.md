---
name: universal-transcriptor
description: "Generate a verbatim transcript for YouTube videos using Google Gemini 1.5 Flash."
version: 1.0.0
homepage: https://github.com/prayag001/Universal-Transcription
tools:
  universal_transcribe:
    description: "Generate a full verbatim transcript for a YouTube video URL. Returns the text content path."
    command: python
    args:
      - "scripts/universal_transcript.py"
      - "{{url}}"
    env:
      GEMINI_API_KEY: "${GEMINI_API_KEY}"
    input:
      url:
        type: string
        description: "The full YouTube video URL (e.g., https://youtu.be/...)."
---

# Universal Transcriptor

Generate accurate, verbatim transcripts for YouTube videos using Google Gemini 1.5 Flash.

## Usage

This skill provides the tool `universal_transcribe(url)`.
Example:
> "Transcribe https://youtu.be/..."

## Requirements
- `GEMINI_API_KEY` in environment.


