#!/bin/bash

# AWS Documentation & Diagram Agent - Streamlit Interface
# Quick start script for local development

set -e

echo "🚀 Starting AWS Documentation & Diagram Agent..."
echo "================================================"

# Check if we're in the right directory
if [ ! -f "app.py" ]; then
    echo "❌ Error: app.py not found. Please run this script from the streamlit_agent directory."
    exit 1
fi

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed or not in PATH."
    exit 1
fi

# Check if Streamlit is installed
if ! python3 -c "import streamlit" &> /dev/null; then
    echo "⚠️  Streamlit not found. Installing dependencies..."
    pip install -r requirements.txt
fi

# Check AWS credentials
echo "🔍 Checking AWS configuration..."
if ! aws sts get-caller-identity &> /dev/null; then
    echo "⚠️  Warning: AWS credentials not configured or invalid."
    echo "   Please run 'aws configure' or set environment variables."
    echo "   The application may not work properly without valid AWS credentials."
    echo ""
fi

# Check MCP configuration
if [ -f "../.kiro/settings/mcp.json" ]; then
    echo "✅ MCP configuration found"
else
    echo "⚠️  Warning: MCP configuration not found at .kiro/settings/mcp.json"
    echo "   The application may not work properly without MCP server configuration."
    echo ""
fi

echo "🌐 Starting Streamlit application..."
echo "   Open your browser to: http://localhost:8501"
echo "   Press Ctrl+C to stop the application"
echo ""

# Start the Streamlit application
streamlit run app.py \
    --server.port 8501 \
    --server.address localhost \
    --server.headless false \
    --browser.gatherUsageStats false \
    --theme.base light