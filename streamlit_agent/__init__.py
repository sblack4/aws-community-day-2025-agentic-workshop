"""
Streamlit Agent Interface

A web-based interface for the AWS documentation and diagram generation agent.
This module provides a Streamlit application that wraps the existing MCP-powered
agent functionality in a user-friendly web interface.
"""

__version__ = "1.0.0"
__author__ = "Streamlit Agent Interface"

# Main components
from .app import main
from .agent_wrapper import AgentWrapper
from .ui_components import display_message, display_diagram, show_loading_spinner, format_response

__all__ = [
    "main",
    "AgentWrapper", 
    "display_message",
    "display_diagram",
    "show_loading_spinner",
    "format_response"
]