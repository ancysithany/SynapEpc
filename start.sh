#!/bin/bash

# EPC Agent Quick Start Script
# This script sets up and runs the EPC document collection agent

echo "=================================================="
echo "EPC Document Collection Agent - Quick Start"
echo "=================================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✓ Python found: $(python3 --version)"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✓ Dependencies installed"
echo ""

# Install Playwright browsers
echo "🌐 Installing Playwright browsers..."
playwright install chromium
echo "✓ Playwright browsers installed"
echo ""

# Setup directories
echo "📁 Setting up directory structure..."
python config.py
echo "✓ Directories created"
echo ""

# Run the agent
echo "=================================================="
echo "🚀 Starting EPC Agent"
echo "=================================================="
echo ""
echo "Press Ctrl+C to stop at any time"
echo ""
sleep 2

python agent.py "$@"