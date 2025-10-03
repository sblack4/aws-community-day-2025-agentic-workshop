#!/usr/bin/env python3
"""
AWS Documentation & Diagram Agent - Streamlit Interface
Simple Python runner script for local development
"""

import os
import sys
import subprocess
import importlib.util

def check_dependencies():
    """Check if required dependencies are installed"""
    try:
        import streamlit
        print("✅ Streamlit is installed")
        return True
    except ImportError:
        print("❌ Streamlit not found. Please install dependencies:")
        print("   pip install -r requirements.txt")
        return False

def check_aws_config():
    """Check AWS configuration"""
    try:
        result = subprocess.run(['aws', 'sts', 'get-caller-identity'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✅ AWS credentials configured")
            return True
        else:
            print("⚠️  Warning: AWS credentials not configured properly")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("⚠️  Warning: AWS CLI not found or not responding")
        return False

def check_mcp_config():
    """Check MCP configuration"""
    mcp_config_path = os.path.join("..", ".kiro", "settings", "mcp.json")
    if os.path.exists(mcp_config_path):
        print("✅ MCP configuration found")
        return True
    else:
        print("⚠️  Warning: MCP configuration not found")
        return False

def main():
    """Main runner function"""
    print("🚀 Starting AWS Documentation & Diagram Agent...")
    print("=" * 50)
    
    # Change to the script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    # Check if app.py exists
    if not os.path.exists("app.py"):
        print("❌ Error: app.py not found in current directory")
        sys.exit(1)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check configurations (warnings only)
    check_aws_config()
    check_mcp_config()
    
    print("\n🌐 Starting Streamlit application...")
    print("   Open your browser to: http://localhost:8501")
    print("   Press Ctrl+C to stop the application")
    print()
    
    # Start Streamlit
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.port", "8501",
            "--server.address", "localhost",
            "--server.headless", "false",
            "--browser.gatherUsageStats", "false",
            "--theme.base", "light"
        ])
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()