"""
Integration and end-to-end tests for the Streamlit Agent Interface.

Tests complete user workflow, error scenarios, and recovery mechanisms.
Validates app startup, agent initialization, query processing, and conversation persistence.
"""

import pytest
import streamlit as st
from unittest.mock import Mock, patch, MagicMock, call
import tempfile
import os
import sys
from datetime import datetime
from pathlib import Path
from PIL import Image
import io
import time

# Add the parent directory to the path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from streamlit_agent.app import (
    main, initialize_session_state, display_conversation, 
    handle_user_input, reset_session, clear_conversation,
    display_error_message, validate_user_input
)
from streamlit_agent.agent_wrapper import AgentWrapper
from streamlit_agent.ui_components import display_message, display_diagram


class MockSessionState:
    """Mock class for Streamlit session state"""
    def __init__(self, data=None):
        self._data = data or {}
    
    def get(self, key, default=None):
        return self._data.get(key, default)
    
    def __contains__(self, key):
        return key in self._data
    
    def __getitem__(self, key):
        return self._data[key]
    
    def __setitem__(self, key, value):
        self._data[key] = value
    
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
    
    def keys(self):
        return self._data.keys()


class TestCompleteUserWorkflow:
    """Test cases for complete user workflow (Task 6.1)"""
    
    @patch('streamlit_agent.app.st')
    @patch('streamlit_agent.app.AgentWrapper')
    def test_app_startup_and_agent_initialization(self, mock_agent_wrapper_class, mock_st):
        """Test app startup and agent initialization process"""
        # Setup mocks
        mock_session_state = MockSessionState()
        mock_st.session_state = mock_session_state
        mock_st.set_page_config.return_value = None
        mock_st.chat_input.return_value = None  # No user input
        
        # Mock AgentWrapper initialization
        mock_agent_wrapper = Mock()
        mock_agent_wrapper_class.return_value = mock_agent_wrapper
        
        # Execute main function
        main()
        
        # Verify page configuration
        mock_st.set_page_config.assert_called_once()
        config_call = mock_st.set_page_config.call_args
        assert config_call.kwargs['page_title'] == "AWS Documentation & Diagram Agent"
        assert config_call.kwargs['page_icon'] == "🤖"
        assert config_call.kwargs['layout'] == "wide"
        
        # Verify session state initialization
        assert 'messages' in mock_session_state._data
        assert 'agent_initialized' in mock_session_state._data
        assert 'current_query' in mock_session_state._data
        assert 'processing' in mock_session_state._data
        assert 'agent_wrapper' in mock_session_state._data
        
        # Verify initial values
        assert mock_session_state.messages == []
        assert mock_session_state.current_query == ""
        assert mock_session_state.processing == False
        # Note: agent_wrapper and agent_initialized may be set during main() execution
        
        # Verify UI elements
        mock_st.title.assert_called_once_with("🤖 AWS Documentation & Diagram Agent")
        mock_st.markdown.assert_called()
    
    @patch('streamlit_agent.app.st')
    @patch('streamlit_agent.app.AgentWrapper')
    @patch('streamlit_agent.app.display_message')
    def test_query_submission_and_response_display(self, mock_display_message, 
                                                 mock_agent_wrapper_class, mock_st):
        """Test query submission and response display functionality"""
        # Setup session state with initialized agent
        mock_session_state = MockSessionState({
            'messages': [],
            'agent_initialized': True,
            'processing': False,
            'current_query': '',
            'agent_wrapper': Mock()
        })
        mock_st.session_state = mock_session_state
        
        # Mock user input
        test_query = "Tell me about AWS Lambda"
        mock_st.chat_input.return_value = test_query
        
        # Mock agent response
        mock_agent_wrapper = Mock()
        mock_agent_response = {
            "text": "AWS Lambda is a serverless compute service. Diagram saved to: /tmp/lambda_diagram.png",
            "images": ["/tmp/lambda_diagram.png"],
            "error": None,
            "processing_time": 1.5
        }
        mock_agent_wrapper.process_query.return_value = mock_agent_response
        mock_session_state.agent_wrapper = mock_agent_wrapper
        
        # Mock other Streamlit functions
        mock_st.rerun = Mock()
        mock_st.spinner.return_value.__enter__ = Mock()
        mock_st.spinner.return_value.__exit__ = Mock()
        
        # Execute handle_user_input
        handle_user_input()
        
        # Verify user message was added to conversation
        assert len(mock_session_state.messages) == 2  # User + Assistant messages
        
        user_message = mock_session_state.messages[0]
        assert user_message['role'] == 'user'
        assert user_message['content'] == test_query
        assert isinstance(user_message['timestamp'], datetime)
        assert user_message['images'] == []
        
        # Verify assistant message was added
        assistant_message = mock_session_state.messages[1]
        assert assistant_message['role'] == 'assistant'
        assert assistant_message['content'] == mock_agent_response['text']
        assert assistant_message['images'] == mock_agent_response['images']
        assert isinstance(assistant_message['timestamp'], datetime)
        
        # Verify agent was called with the query
        mock_agent_wrapper.process_query.assert_called_once_with(test_query)
        
        # Verify display_message was called for both messages
        assert mock_display_message.call_count == 2
    
    @patch('streamlit_agent.app.st')
    @patch('streamlit_agent.app.display_diagram')
    @patch('streamlit_agent.app.display_message')
    def test_diagram_generation_and_display(self, mock_display_message, 
                                          mock_display_diagram, mock_st):
        """Test diagram generation and display functionality"""
        # Setup session state
        mock_session_state = MockSessionState({
            'messages': [],
            'agent_initialized': True,
            'processing': False,
            'agent_wrapper': Mock()
        })
        mock_st.session_state = mock_session_state
        
        # Mock user input requesting diagram
        test_query = "Create a diagram of AWS Lambda architecture"
        mock_st.chat_input.return_value = test_query
        
        # Mock agent response with diagram
        mock_agent_response = {
            "text": "Here's your AWS Lambda architecture diagram. Diagram saved to: /tmp/lambda_arch.png",
            "images": ["/tmp/lambda_arch.png", "/tmp/lambda_flow.svg"],
            "error": None,
            "processing_time": 2.1
        }
        mock_session_state.agent_wrapper.process_query.return_value = mock_agent_response
        
        # Mock other functions
        mock_st.rerun = Mock()
        
        # Execute
        handle_user_input()
        
        # Verify assistant message includes diagrams
        assistant_message = mock_session_state.messages[1]
        assert len(assistant_message['images']) == 2
        assert "/tmp/lambda_arch.png" in assistant_message['images']
        assert "/tmp/lambda_flow.svg" in assistant_message['images']
        
        # Verify display_message was called with images
        display_calls = mock_display_message.call_args_list
        assistant_call = display_calls[1]  # Second call is for assistant
        assert assistant_call.kwargs['images'] == mock_agent_response['images']
    
    @patch('streamlit_agent.app.st')
    def test_conversation_history_persistence(self, mock_st):
        """Test conversation history persistence across interactions"""
        # Setup session state with existing conversation
        existing_messages = [
            {
                "role": "user",
                "content": "What is AWS S3?",
                "timestamp": datetime(2024, 1, 1, 12, 0, 0),
                "images": []
            },
            {
                "role": "assistant", 
                "content": "AWS S3 is object storage service.",
                "timestamp": datetime(2024, 1, 1, 12, 0, 5),
                "images": []
            }
        ]
        
        mock_session_state = MockSessionState({
            'messages': existing_messages.copy(),
            'agent_initialized': True,
            'processing': False,
            'current_query': '',
            'agent_wrapper': Mock()
        })
        mock_st.session_state = mock_session_state
        
        # Mock new user input
        new_query = "Tell me about AWS Lambda"
        mock_st.chat_input.return_value = new_query
        
        # Mock agent response
        mock_agent_response = {
            "text": "AWS Lambda is serverless compute.",
            "images": [],
            "error": None,
            "processing_time": 1.0
        }
        mock_session_state.agent_wrapper.process_query.return_value = mock_agent_response
        
        # Mock other functions
        mock_st.rerun = Mock()
        
        # Execute
        handle_user_input()
        
        # Verify conversation history is preserved and extended
        assert len(mock_session_state.messages) == 4  # 2 existing + 2 new
        
        # Verify existing messages are still there
        assert mock_session_state.messages[0]['content'] == "What is AWS S3?"
        assert mock_session_state.messages[1]['content'] == "AWS S3 is object storage service."
        
        # Verify new messages were added
        assert mock_session_state.messages[2]['content'] == new_query
        assert mock_session_state.messages[3]['content'] == mock_agent_response['text']
    
    @patch('streamlit_agent.app.st')
    @patch('streamlit_agent.app.display_message')
    def test_display_conversation_with_multiple_messages(self, mock_display_message, mock_st):
        """Test displaying conversation history with multiple messages"""
        # Setup conversation history
        messages = [
            {
                "role": "user",
                "content": "Hello",
                "timestamp": datetime(2024, 1, 1, 12, 0, 0),
                "images": []
            },
            {
                "role": "assistant",
                "content": "Hi! How can I help?",
                "timestamp": datetime(2024, 1, 1, 12, 0, 1),
                "images": []
            },
            {
                "role": "user", 
                "content": "Tell me about AWS",
                "timestamp": datetime(2024, 1, 1, 12, 0, 2),
                "images": []
            },
            {
                "role": "assistant",
                "content": "AWS is a cloud platform. Here's a diagram.",
                "timestamp": datetime(2024, 1, 1, 12, 0, 3),
                "images": ["/tmp/aws_diagram.png"]
            }
        ]
        
        mock_session_state = MockSessionState({'messages': messages})
        mock_st.session_state = mock_session_state
        mock_st.container.return_value.__enter__ = Mock()
        mock_st.container.return_value.__exit__ = Mock()
        
        # Execute
        display_conversation()
        
        # Verify display_message was called for each message
        assert mock_display_message.call_count == 4
        
        # Verify each call had correct parameters
        calls = mock_display_message.call_args_list
        
        # First message (user)
        assert calls[0].kwargs['role'] == 'user'
        assert calls[0].kwargs['content'] == 'Hello'
        assert calls[0].kwargs['images'] == []
        
        # Last message (assistant with image)
        assert calls[3].kwargs['role'] == 'assistant'
        assert calls[3].kwargs['content'] == 'AWS is a cloud platform. Here\'s a diagram.'
        assert calls[3].kwargs['images'] == ['/tmp/aws_diagram.png']


class TestErrorScenariosAndRecovery:
    """Test cases for error scenarios and recovery (Task 6.2)"""
    
    @patch('streamlit_agent.app.st')
    def test_invalid_query_handling(self, mock_st):
        """Test behavior with invalid queries"""
        # Test empty query
        is_valid, message = validate_user_input("")
        assert not is_valid
        assert "Please enter a valid question" in message
        
        # Test whitespace-only query
        is_valid, message = validate_user_input("   \n\t   ")
        assert not is_valid
        assert "Please enter a valid question" in message
        
        # Test too short query
        is_valid, message = validate_user_input("hi")
        assert not is_valid
        assert "more detailed question" in message
        
        # Test too long query
        long_query = "x" * 2001
        is_valid, message = validate_user_input(long_query)
        assert not is_valid
        assert "too long" in message
        
        # Test valid query
        is_valid, message = validate_user_input("Tell me about AWS Lambda")
        assert is_valid
        assert message == ""
    
    @patch('streamlit_agent.app.st')
    @patch('streamlit_agent.app.AgentWrapper')
    def test_mcp_client_initialization_failure(self, mock_agent_wrapper_class, mock_st):
        """Test error handling for MCP client failures during initialization"""
        # Setup session state
        mock_session_state = MockSessionState({
            'messages': [],
            'agent_initialized': False,
            'processing': False,
            'agent_wrapper': None
        })
        mock_st.session_state = mock_session_state
        
        # Mock AgentWrapper to raise exception during initialization
        mock_agent_wrapper_class.side_effect = Exception("MCP client connection failed")
        
        # Mock user input
        mock_st.chat_input.return_value = "Test query"
        
        # Mock other Streamlit functions
        mock_st.spinner.return_value.__enter__ = Mock()
        mock_st.spinner.return_value.__exit__ = Mock()
        mock_st.rerun = Mock()
        
        # Execute
        handle_user_input()
        
        # Verify agent was not initialized
        assert mock_session_state.agent_initialized == False
        assert mock_session_state.agent_wrapper is None
        
        # Verify error handling was called (error display may vary)
        mock_st.error.assert_called()
    
    @patch('streamlit_agent.app.st')
    def test_agent_processing_error_handling(self, mock_st):
        """Test error handling during agent query processing"""
        # Setup session state with initialized agent
        mock_agent_wrapper = Mock()
        mock_agent_wrapper.process_query.side_effect = Exception("Network timeout")
        
        mock_session_state = MockSessionState({
            'messages': [],
            'agent_initialized': True,
            'processing': False,
            'agent_wrapper': mock_agent_wrapper
        })
        mock_st.session_state = mock_session_state
        
        # Mock user input
        test_query = "Tell me about AWS"
        mock_st.chat_input.return_value = test_query
        
        # Mock other functions
        mock_st.rerun = Mock()
        
        # Execute
        handle_user_input()
        
        # Verify user message was added
        assert len(mock_session_state.messages) >= 1
        assert mock_session_state.messages[0]['content'] == test_query
        
        # Verify error message was added to conversation
        error_message = mock_session_state.messages[-1]
        assert error_message['role'] == 'assistant'
        assert 'unexpected error' in error_message['content'].lower()
        
        # Verify processing state was reset
        assert mock_session_state.processing == False
    
    @patch('streamlit_agent.app.st')
    def test_agent_response_error_handling(self, mock_st):
        """Test handling of agent responses that contain errors"""
        # Setup session state with initialized agent
        mock_agent_wrapper = Mock()
        mock_agent_response = {
            "text": "",
            "images": [],
            "error": "AWS service temporarily unavailable",
            "processing_time": 0.5
        }
        mock_agent_wrapper.process_query.return_value = mock_agent_response
        
        mock_session_state = MockSessionState({
            'messages': [],
            'agent_initialized': True,
            'processing': False,
            'agent_wrapper': mock_agent_wrapper
        })
        mock_st.session_state = mock_session_state
        
        # Mock user input
        test_query = "Get AWS service status"
        mock_st.chat_input.return_value = test_query
        
        # Mock other functions
        mock_st.rerun = Mock()
        
        # Execute
        handle_user_input()
        
        # Verify error response was handled gracefully
        assert len(mock_session_state.messages) == 2
        
        assistant_message = mock_session_state.messages[1]
        assert assistant_message['role'] == 'assistant'
        assert 'AWS service temporarily unavailable' in assistant_message['content']
        assert assistant_message['images'] == []
    
    @patch('streamlit_agent.app.st')
    def test_session_state_recovery_after_errors(self, mock_st):
        """Test session state recovery after errors"""
        # Setup session state with some existing data
        mock_session_state = MockSessionState({
            'messages': [{'role': 'user', 'content': 'test'}],
            'agent_initialized': True,
            'processing': True,  # Stuck in processing state
            'agent_wrapper': Mock()
        })
        mock_st.session_state = mock_session_state
        
        # Test reset_session function
        reset_session()
        
        # Verify session was reset but agent remains initialized
        assert mock_session_state.messages == []
        assert mock_session_state.current_query == ""
        assert mock_session_state.processing == False
        assert mock_session_state.agent_initialized == True  # Should remain True
        assert mock_session_state.agent_wrapper is not None  # Should remain
    
    @patch('streamlit_agent.app.st')
    def test_clear_conversation_functionality(self, mock_st):
        """Test clear conversation functionality"""
        # Setup session state with conversation history
        existing_messages = [
            {'role': 'user', 'content': 'Hello'},
            {'role': 'assistant', 'content': 'Hi there!'}
        ]
        
        mock_session_state = MockSessionState({
            'messages': existing_messages.copy(),
            'agent_initialized': True,
            'processing': False,
            'current_query': 'some query',
            'agent_wrapper': Mock()
        })
        mock_st.session_state = mock_session_state
        
        # Execute clear conversation
        clear_conversation()
        
        # Verify conversation was cleared but agent state preserved
        assert mock_session_state.messages == []
        assert mock_session_state.current_query == ""
        assert mock_session_state.processing == False
        assert mock_session_state.agent_initialized == True  # Preserved
        assert mock_session_state.agent_wrapper is not None  # Preserved
    
    @patch('streamlit_agent.app.st')
    def test_error_message_display_with_recovery_suggestions(self, mock_st):
        """Test error message display with recovery suggestions"""
        # Test connection error
        connection_error = Exception("Connection timeout")
        display_error_message(connection_error, "during API call")
        
        # Verify error display
        mock_st.error.assert_called()
        error_call = mock_st.error.call_args[0][0]
        assert "Error during API call" in error_call
        assert "Exception" in error_call
        
        # Verify recovery suggestions
        mock_st.info.assert_called()
        mock_st.markdown.assert_called()
        
        # Test credentials error
        mock_st.reset_mock()
        creds_error = Exception("Invalid AWS credentials")
        display_error_message(creds_error, "authentication")
        
        # Verify credentials-specific suggestions
        mock_st.info.assert_called()
        info_call = mock_st.info.call_args[0][0]
        assert "Recovery suggestions" in info_call
    
    @patch('streamlit_agent.app.st')
    def test_processing_state_management(self, mock_st):
        """Test processing state management during errors"""
        # Setup session state
        mock_session_state = MockSessionState({
            'messages': [],
            'agent_initialized': True,
            'processing': False,
            'agent_wrapper': Mock()
        })
        mock_st.session_state = mock_session_state
        
        # Mock agent to raise exception
        mock_session_state.agent_wrapper.process_query.side_effect = Exception("Test error")
        
        # Mock user input
        mock_st.chat_input.return_value = "Test query"
        mock_st.rerun = Mock()
        
        # Execute
        handle_user_input()
        
        # Verify processing state was properly reset even after error
        assert mock_session_state.processing == False
    
    @patch('streamlit_agent.app.st')
    def test_main_application_error_handling(self, mock_st):
        """Test main application error handling and recovery"""
        # Mock set_page_config to raise exception
        mock_st.set_page_config.side_effect = Exception("Configuration error")
        
        # Execute main function
        main()
        
        # Verify error was caught and displayed
        mock_st.error.assert_called()
        error_call = mock_st.error.call_args[0][0]
        assert "Error" in error_call
        
        # Verify restart button is provided
        mock_st.button.assert_called()
        button_calls = [call[0][0] for call in mock_st.button.call_args_list]
        assert any("Restart Application" in call for call in button_calls)


class TestAgentWrapperIntegration:
    """Test cases for AgentWrapper integration"""
    
    @patch('streamlit_agent.agent_wrapper.MCPClient')
    @patch('streamlit_agent.agent_wrapper.BedrockModel')
    @patch('streamlit_agent.agent_wrapper.Agent')
    @patch('streamlit_agent.agent_wrapper.stdio_client')
    def test_agent_wrapper_initialization_integration(self, mock_stdio_client, 
                                                    mock_agent_class, mock_bedrock_model_class, 
                                                    mock_mcp_client_class):
        """Test AgentWrapper initialization in integration context"""
        # Setup mocks
        mock_mcp_client_instance = Mock()
        mock_mcp_client_class.return_value = mock_mcp_client_instance
        mock_mcp_client_instance.__enter__ = Mock(return_value=mock_mcp_client_instance)
        mock_mcp_client_instance.__exit__ = Mock(return_value=None)
        mock_mcp_client_instance.list_tools_sync.return_value = ['aws_docs_tool', 'aws_diag_tool']
        
        mock_bedrock_model = Mock()
        mock_bedrock_model_class.return_value = mock_bedrock_model
        
        mock_agent = Mock()
        mock_agent_class.return_value = mock_agent
        
        # Initialize AgentWrapper
        wrapper = AgentWrapper()
        
        # Verify initialization completed successfully
        assert wrapper.aws_docs_client is not None
        assert wrapper.aws_diag_client is not None
        assert wrapper.bedrock_model is not None
        assert wrapper.agent is not None
        
        # Verify MCP clients were created
        assert mock_mcp_client_class.call_count == 2
        
        # Verify Bedrock model configuration
        mock_bedrock_model_class.assert_called_once_with(
            model_id="us.anthropic.claude-3-5-haiku-20241022-v1:0",
            temperature=0.7
        )
        
        # Verify agent was created with tools
        mock_agent_class.assert_called_once()
        agent_call = mock_agent_class.call_args
        assert 'tools' in agent_call.kwargs
        assert 'model' in agent_call.kwargs
        assert 'system_prompt' in agent_call.kwargs


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])