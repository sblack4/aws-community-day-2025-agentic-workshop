"""
Unit tests for UI components module

Tests message display, image loading, error scenarios, and utility functions.
"""

import pytest
import streamlit as st
from unittest.mock import Mock, patch, mock_open
from datetime import datetime
import os
from PIL import Image
import io

# Import the module to test
from streamlit_agent.ui_components import (
    display_message,
    display_diagram,
    show_loading_spinner,
    format_response,
    display_conversation_history,
    create_message_dict,
    show_error_message,
    show_success_message,
    show_info_message,
    create_sidebar,
    create_progress_bar
)


class TestDisplayMessage:
    """Test cases for display_message function"""
    
    @patch('streamlit_agent.ui_components.st')
    def test_display_message_user_role(self, mock_st):
        """Test displaying a user message"""
        # Setup
        mock_chat_message = Mock()
        mock_container = Mock()
        mock_st.chat_message.return_value.__enter__ = Mock(return_value=mock_chat_message)
        mock_st.chat_message.return_value.__exit__ = Mock(return_value=None)
        mock_st.container.return_value.__enter__ = Mock(return_value=mock_container)
        mock_st.container.return_value.__exit__ = Mock(return_value=None)
        
        # Execute
        display_message("user", "Hello, agent!")
        
        # Verify
        mock_st.chat_message.assert_called_once_with("user")
        mock_st.markdown.assert_called_once_with("**Hello, agent!**")
    
    @patch('streamlit_agent.ui_components.format_response')
    @patch('streamlit_agent.ui_components.st')
    def test_display_message_assistant_role(self, mock_st, mock_format_response):
        """Test displaying an assistant message with markdown"""
        # Setup
        mock_chat_message = Mock()
        mock_container = Mock()
        mock_st.chat_message.return_value.__enter__ = Mock(return_value=mock_chat_message)
        mock_st.chat_message.return_value.__exit__ = Mock(return_value=None)
        mock_st.container.return_value.__enter__ = Mock(return_value=mock_container)
        mock_st.container.return_value.__exit__ = Mock(return_value=None)
        mock_format_response.return_value = "**Bold text** and *italic*"
        
        # Execute
        display_message("assistant", "**Bold text** and *italic*")
        
        # Verify
        mock_st.chat_message.assert_called_once_with("assistant")
        mock_format_response.assert_called_once_with("**Bold text** and *italic*")
        mock_st.markdown.assert_called_once_with("**Bold text** and *italic*", unsafe_allow_html=False)
    
    @patch('streamlit_agent.ui_components.st')
    def test_display_message_with_timestamp(self, mock_st):
        """Test displaying a message with timestamp"""
        # Setup
        mock_chat_message = Mock()
        mock_container = Mock()
        mock_st.chat_message.return_value.__enter__ = Mock(return_value=mock_chat_message)
        mock_st.chat_message.return_value.__exit__ = Mock(return_value=None)
        mock_st.container.return_value.__enter__ = Mock(return_value=mock_container)
        mock_st.container.return_value.__exit__ = Mock(return_value=None)
        timestamp = datetime(2024, 1, 1, 12, 30, 45)
        
        # Execute
        display_message("user", "Test message", timestamp=timestamp)
        
        # Verify
        mock_st.caption.assert_called_once_with("🙋 *You - 12:30:45 PM*")
    
    @patch('streamlit_agent.ui_components.display_diagram')
    @patch('streamlit_agent.ui_components.st')
    def test_display_message_with_images(self, mock_st, mock_display_diagram):
        """Test displaying a message with images"""
        # Setup
        mock_chat_message = Mock()
        mock_st.chat_message.return_value.__enter__ = Mock(return_value=mock_chat_message)
        mock_st.chat_message.return_value.__exit__ = Mock(return_value=None)
        images = ["diagram1.png", "diagram2.png"]
        
        # Execute
        display_message("assistant", "Here are the diagrams:", images=images)
        
        # Verify
        assert mock_display_diagram.call_count == 2
        mock_display_diagram.assert_any_call("diagram1.png")
        mock_display_diagram.assert_any_call("diagram2.png")


class TestDisplayDiagram:
    """Test cases for display_diagram function"""
    
    @patch('streamlit_agent.ui_components.st')
    @patch('streamlit_agent.ui_components.os.path.exists')
    @patch('streamlit_agent.ui_components.Image.open')
    def test_display_diagram_success(self, mock_image_open, mock_exists, mock_st):
        """Test successful diagram display"""
        # Setup
        mock_exists.return_value = True
        mock_image = Mock()
        mock_image_open.return_value = mock_image
        
        # Execute
        display_diagram("/path/to/diagram.png")
        
        # Verify
        mock_exists.assert_called_once_with("/path/to/diagram.png")
        mock_image_open.assert_called_once_with("/path/to/diagram.png")
        mock_st.image.assert_called_once_with(
            mock_image, 
            caption="Generated diagram: diagram.png", 
            use_column_width=True
        )
    
    @patch('streamlit_agent.ui_components.st')
    @patch('streamlit_agent.ui_components.os.path.exists')
    def test_display_diagram_file_not_found(self, mock_exists, mock_st):
        """Test diagram display when file doesn't exist"""
        # Setup
        mock_exists.return_value = False
        
        # Execute
        display_diagram("/path/to/missing.png")
        
        # Verify
        mock_st.error.assert_called_once_with("Diagram file not found: /path/to/missing.png")
    
    @patch('streamlit_agent.ui_components.st')
    @patch('streamlit_agent.ui_components.os.path.exists')
    @patch('streamlit_agent.ui_components.Image.open')
    def test_display_diagram_image_load_error(self, mock_image_open, mock_exists, mock_st):
        """Test diagram display when image loading fails"""
        # Setup
        mock_exists.return_value = True
        mock_image_open.side_effect = Exception("Corrupted image")
        
        # Execute
        display_diagram("/path/to/corrupted.png")
        
        # Verify
        mock_st.error.assert_called_once_with("Error loading image corrupted.png: Corrupted image")
        mock_st.info.assert_called_once_with("Diagram saved at: /path/to/corrupted.png")
    
    @patch('streamlit_agent.ui_components.st')
    @patch('streamlit_agent.ui_components.os.path.exists')
    def test_display_diagram_general_error(self, mock_exists, mock_st):
        """Test diagram display with general error"""
        # Setup
        mock_exists.side_effect = Exception("File system error")
        
        # Execute
        display_diagram("/path/to/diagram.png")
        
        # Verify
        mock_st.error.assert_called_once_with("Error displaying diagram: File system error")
        mock_st.info.assert_called_once_with("Diagram path: /path/to/diagram.png")


class TestShowLoadingSpinner:
    """Test cases for show_loading_spinner function"""
    
    @patch('streamlit_agent.ui_components.st')
    def test_show_loading_spinner_default_message(self, mock_st):
        """Test loading spinner with default message"""
        # Execute
        result = show_loading_spinner()
        
        # Verify
        mock_st.spinner.assert_called_once_with("Processing your query...")
        assert result == mock_st.spinner.return_value
    
    @patch('streamlit_agent.ui_components.st')
    def test_show_loading_spinner_custom_message(self, mock_st):
        """Test loading spinner with custom message"""
        # Execute
        result = show_loading_spinner("Custom loading message")
        
        # Verify
        mock_st.spinner.assert_called_once_with("Custom loading message")
        assert result == mock_st.spinner.return_value


class TestFormatResponse:
    """Test cases for format_response function"""
    
    def test_format_response_basic_text(self):
        """Test formatting basic text response"""
        # Execute
        result = format_response("  Simple response text  ")
        
        # Verify
        assert result == "Simple response text"
    
    def test_format_response_multiple_newlines(self):
        """Test formatting response with excessive newlines"""
        # Execute
        result = format_response("Line 1\n\n\nLine 2\n\n\nLine 3")
        
        # Verify
        assert result == "Line 1\n\nLine 2\n\nLine 3"
    
    def test_format_response_with_code_blocks(self):
        """Test formatting response with code blocks"""
        # Setup
        response = "Here's some code:\n```python\nprint('hello')\n```\nEnd of code."
        
        # Execute
        result = format_response(response)
        
        # Verify
        assert "```python" in result
        assert "print('hello')" in result
        assert "```" in result
    
    def test_format_response_empty_string(self):
        """Test formatting empty response"""
        # Execute
        result = format_response("")
        
        # Verify
        assert result == ""
    
    def test_format_response_whitespace_only(self):
        """Test formatting whitespace-only response"""
        # Execute
        result = format_response("   \n\n   ")
        
        # Verify
        assert result == ""


class TestErrorAndMessageFunctions:
    """Test cases for error and message display functions"""
    
    @patch('streamlit_agent.ui_components.st')
    def test_show_error_message_default(self, mock_st):
        """Test showing error message with default type"""
        # Execute
        show_error_message("Something went wrong")
        
        # Verify
        mock_st.error.assert_called_once_with("❌ Something went wrong")
        mock_st.expander.assert_called_once_with("Troubleshooting Tips")
    
    @patch('streamlit_agent.ui_components.st')
    def test_show_error_message_warning(self, mock_st):
        """Test showing warning message"""
        # Execute
        show_error_message("This is a warning", "warning")
        
        # Verify
        mock_st.warning.assert_called_once_with("⚠️ This is a warning")
    
    @patch('streamlit_agent.ui_components.st')
    def test_show_success_message(self, mock_st):
        """Test showing success message"""
        # Execute
        show_success_message("Operation completed")
        
        # Verify
        mock_st.success.assert_called_once_with("✅ Operation completed")
    
    @patch('streamlit_agent.ui_components.st')
    def test_show_info_message(self, mock_st):
        """Test showing info message"""
        # Execute
        show_info_message("Information message")
        
        # Verify
        mock_st.info.assert_called_once_with("ℹ️ Information message")


class MockSessionState:
    """Mock class for Streamlit session state"""
    def __init__(self, data):
        self._data = data
    
    def get(self, key, default=None):
        return self._data.get(key, default)
    
    def __contains__(self, key):
        return key in self._data
    
    def __getitem__(self, key):
        return self._data[key]
    
    def __setitem__(self, key, value):
        self._data[key] = value
    
    def __len__(self):
        return len(self._data)
    
    def __getattr__(self, name):
        if name in self._data:
            return self._data[name]
        raise AttributeError(f"'MockSessionState' object has no attribute '{name}'")
    
    def __setattr__(self, name, value):
        if name.startswith('_'):
            super().__setattr__(name, value)
        else:
            if hasattr(self, '_data'):
                self._data[name] = value
            else:
                super().__setattr__(name, value)


class TestCreateSidebar:
    """Test cases for create_sidebar function"""
    
    @patch('streamlit_agent.ui_components.st')
    def test_create_sidebar_agent_ready(self, mock_st):
        """Test sidebar when agent is initialized"""
        # Setup
        mock_session_state = MockSessionState({"agent_initialized": True, "messages": ["msg1", "msg2"]})
        mock_st.session_state = mock_session_state
        
        mock_sidebar = Mock()
        mock_st.sidebar.__enter__ = Mock(return_value=mock_sidebar)
        mock_st.sidebar.__exit__ = Mock(return_value=None)
        mock_st.button.return_value = False  # Button not clicked
        
        # Execute
        create_sidebar()
        
        # Verify
        mock_st.sidebar.__enter__.assert_called_once()
        mock_st.header.assert_called_once_with("🤖 Agent Controls")
        mock_st.success.assert_called_once_with("Agent Ready")
        mock_st.metric.assert_called_once_with("Messages", 2)
    
    @patch('streamlit_agent.ui_components.st')
    def test_create_sidebar_agent_not_ready(self, mock_st):
        """Test sidebar when agent is not initialized"""
        # Setup
        mock_session_state = MockSessionState({"agent_initialized": False})
        mock_st.session_state = mock_session_state
        
        mock_sidebar = Mock()
        mock_st.sidebar.__enter__ = Mock(return_value=mock_sidebar)
        mock_st.sidebar.__exit__ = Mock(return_value=None)
        mock_st.button.return_value = False  # Button not clicked
        
        # Execute
        create_sidebar()
        
        # Verify
        mock_st.warning.assert_called_once_with("Agent Initializing...")
    
    @patch('streamlit_agent.ui_components.st')
    def test_create_sidebar_clear_conversation(self, mock_st):
        """Test sidebar clear conversation functionality"""
        # Setup
        mock_session_state = MockSessionState({"messages": ["msg1", "msg2"]})
        mock_st.session_state = mock_session_state
        mock_st.button.return_value = True  # Simulate button click
        
        mock_sidebar = Mock()
        mock_st.sidebar.__enter__ = Mock(return_value=mock_sidebar)
        mock_st.sidebar.__exit__ = Mock(return_value=None)
        
        # Execute
        create_sidebar()
        
        # Verify
        mock_st.rerun.assert_called_once()
        assert mock_st.session_state["messages"] == []


class TestCreateProgressBar:
    """Test cases for create_progress_bar function"""
    
    @patch('streamlit_agent.ui_components.st')
    def test_create_progress_bar_with_text(self, mock_st):
        """Test progress bar with text"""
        # Execute
        result = create_progress_bar(0.5, "Loading...")
        
        # Verify
        mock_st.text.assert_called_once_with("Loading...")
        mock_st.progress.assert_called_once_with(0.5)
        assert result == mock_st.progress.return_value
    
    @patch('streamlit_agent.ui_components.st')
    def test_create_progress_bar_without_text(self, mock_st):
        """Test progress bar without text"""
        # Execute
        result = create_progress_bar(0.75)
        
        # Verify
        mock_st.text.assert_not_called()
        mock_st.progress.assert_called_once_with(0.75)
        assert result == mock_st.progress.return_value
    
    @patch('streamlit_agent.ui_components.st')
    def test_create_progress_bar_edge_values(self, mock_st):
        """Test progress bar with edge values"""
        # Test minimum value
        create_progress_bar(0.0)
        mock_st.progress.assert_called_with(0.0)
        
        # Test maximum value
        create_progress_bar(1.0)
        mock_st.progress.assert_called_with(1.0)


class TestConversationHistory:
    """Test cases for conversation history functions"""
    
    @patch('streamlit_agent.ui_components.display_message')
    @patch('streamlit_agent.ui_components.st')
    def test_display_conversation_history_empty(self, mock_st, mock_display_message):
        """Test displaying empty conversation history"""
        display_conversation_history([])
        
        mock_st.info.assert_called_once_with("💬 Start a conversation by asking a question about AWS services!")
        mock_display_message.assert_not_called()
    
    @patch('streamlit_agent.ui_components.display_message')
    def test_display_conversation_history_with_messages(self, mock_display_message):
        """Test displaying conversation history with messages"""
        messages = [
            {
                "role": "user",
                "content": "Hello",
                "timestamp": "2024-01-01T12:30:45",
                "images": []
            },
            {
                "role": "assistant", 
                "content": "Hi there!",
                "timestamp": "2024-01-01T12:30:50",
                "images": ["diagram.png"]
            }
        ]
        
        display_conversation_history(messages)
        
        # Verify display_message was called for each message
        assert mock_display_message.call_count == 2
    
    def test_create_message_dict(self):
        """Test creating message dictionary"""
        timestamp = datetime(2024, 1, 1, 12, 30, 45)
        
        result = create_message_dict("user", "Test message", ["image.png"], timestamp)
        
        expected = {
            "role": "user",
            "content": "Test message", 
            "timestamp": "2024-01-01T12:30:45",
            "images": ["image.png"]
        }
        
        assert result == expected
    
    def test_create_message_dict_default_timestamp(self):
        """Test creating message dictionary with default timestamp"""
        result = create_message_dict("assistant", "Response")
        
        assert result["role"] == "assistant"
        assert result["content"] == "Response"
        assert result["images"] == []
        assert isinstance(result["timestamp"], str)  # Should be ISO format string


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])