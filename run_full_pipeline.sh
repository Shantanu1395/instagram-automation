#!/bin/bash

# Master Script to run the Instagram Automation Pipeline

# 1. Configuration
export IG_USERNAME=${IG_USERNAME:-"moltbot.exe"}
export IG_PASSWORD=${IG_PASSWORD:-"ThisIsTheTechAccount@2026"}
export HEADLESS=false

# Generate a unique RUN_ID for this execution (Timestamp)
export RUN_ID=$(date +"%Y%m%d_%H%M%S")

echo "🚀 Starting Full Instagram Automation Pipeline (Run: $RUN_ID)..."

# 2. Step 1: Fetch recent Reel links
echo -e "\n--- Step 1: Fetching recent posts (last 24h) ---"
./venv/bin/python src/main.py
if [ $? -ne 0 ]; then echo "❌ Step 1 failed!"; exit 1; fi

# 3. Step 2: Extract audio from Reels
echo -e "\n--- Step 2: Extracting audio from Reels ---"
./venv/bin/python run_audio_extraction.py
if [ $? -ne 0 ]; then echo "❌ Step 2 failed!"; exit 1; fi

# 4. Step 3: Transcribe audio to text
echo -e "\n--- Step 3: Transcribing audio using Whisper ---"
./venv/bin/python run_transcription.py
if [ $? -ne 0 ]; then echo "❌ Step 3 failed!"; exit 1; fi

# 5. Step 4: Summarize news using Ollama
echo -e "\n--- Step 4: Summarizing news using Ollama ---"
./venv/bin/python summarize_news.py
if [ $? -ne 0 ]; then echo "❌ Step 4 failed!"; exit 1; fi

echo -e "\n✨ Pipeline Complete! Your Dev Intelligence Report is ready at: dev_news_summary.md"
echo "--------------------------------------------------------------------------------"
cat dev_news_summary.md
