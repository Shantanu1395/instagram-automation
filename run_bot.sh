#!/bin/bash

# Configuration - Replace with your actual credentials or set them in your environment
# export IG_USERNAME="your_username"
# export IG_PASSWORD="your_password"
# export HEADLESS=true

echo "--- Instagram Automation Lifecycle Manager ---"

# 1. Kill any existing instances to free up CPU and prevent "stuck" processes
# Target specifically our script path to avoid killing other Python tasks
echo "[Step 1/3] Cleaning up specific Instagram bot processes..."
pkill -9 -f "python src/main.py" 2>/dev/null || true
# We also want to kill Chromium BUT only those using our specific data directory
pkill -9 -f "chrome_data" 2>/dev/null || true
sleep 1

# 2. Check for Virtual Environment
echo "[Step 2/3] Verifying environment..."
if [ ! -d "venv" ]; then
    echo "Error: Virtual environment 'venv' not found. Please create it first."
    exit 1
fi

# 3. Run the bot
echo "[Step 3/3] Starting Instagram Automation..."
./venv/bin/python src/main.py

echo "--- Job Finished ---"
