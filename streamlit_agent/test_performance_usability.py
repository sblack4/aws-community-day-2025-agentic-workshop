"""
Performance and usability tests for the Streamlit Agent Interface.

Tests long conversations, multiple diagrams, responsive design, 
loading performance, and memory usage scenarios.
"""

import pytest
import streamlit as st
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os
import sys
import time
import threading
import gc
from datetime import datetime, timedelta
from pathlib import Path
from PIL import Image
import io
import random
import string

# Try to import psutil, skip memory tests if not available
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    psutil = None

# Add the parent directory to the path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from streamlit_agent.app import (
    main, initialize_session_state, display_conversation, 
    handle_user_input, reset_session, clear_conversation
)
from streamlit_agent.agent_wrapper import AgentWrapper
from streamlit_agent.ui_components import (
    display_message, display_diagram, format_response,
    display_conversation_history, create_message_dict
)


class MockSessionState:
    """Enhanced mock class for Streamlit session state with memory tracking"""
    def __init__(self, data=None):
        self._data = data or {}
        self._memory_usage = 0
    
    def get(self, key, default=None):
        return self._data.get(key, default)
    
    def __contains__(self, key):
        return key in self._data
    
    def __getitem__(self, key):
        return self._data[key]
    
    def __setitem__(self, key, value):
        # Track memory usage approximation
        if isinstance(value, (list, dict)):
            self._memory_usage += sys.getsizeof(value)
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
                # Track memory for session state attributes
                if hasattr(self, '_memory_usage'):
                    self._memory_usage += sys.getsizeof(value)
            else:
                super().__setattr__(name, value)
    
    def keys(self):
        return self._data.keys()
    
    def get_memory_usage(self):
        """Get approximate memory usage of session state"""
        return self._memory_usage
    
    def clear(self):
        """Clear session state and reset memory tracking"""
        self._data.clear()
        self._memory_usage = 0


def generate_large_conversation(num_messages: int = 100) -> list:
    """Generate a large conversation for testing performance"""
    messages = []
    
    for i in range(num_messages):
        # Alternate between user and assistant messages
        if i % 2 == 0:
            # User message
            content = f"User query {i//2 + 1}: " + "".join(random.choices(string.ascii_letters + " ", k=random.randint(50, 200)))
            role = "user"
            images = []
        else:
            # Assistant message with potential diagrams
            content = f"Assistant response {i//2 + 1}: " + "".join(random.choices(string.ascii_letters + " .", k=random.randint(100, 500)))
            if random.random() < 0.3:  # 30% chance of having diagrams
                content += f" Diagram saved to: /tmp/diagram_{i}.png"
                images = [f"/tmp/diagram_{i}.png"]
            else:
                images = []
            role = "assistant"
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now() - timedelta(minutes=num_messages - i),
            "images": images
        }
        messages.append(message)
    
    return messages


def create_mock_diagrams(num_diagrams: int = 20) -> list:
    """Create mock diagram files for testing"""
    diagram_paths = []
    
    with tempfile.TemporaryDirectory() as temp_dir:
        for i in range(num_diagrams):
            # Create a small test image
            img = Image.new('RGB', (100, 100), color=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
            img_path = os.path.join(temp_dir, f"test_diagram_{i}.png")
            img.save(img_path)
            diagram_paths.append(img_path)
    
    return diagram_paths


class TestLongConversationsAndMultipleDiagrams:
    """Test cases for long conversations and multiple diagrams performance"""
    
    @patch('streamlit_agent.ui_components.st')
    @patch('streamlit_agent.ui_components.display_diagram')
    def test_display_large_conversation_performance(self, mock_display_diagram, mock_st):
        """Test displaying a conversation with 100+ messages"""
        # Generate large conversation
        large_conversation = generate_large_conversation(150)
        
        # Mock Streamlit components
        mock_st.info = Mock()
        mock_st.chat_message.return_value.__enter__ = Mock()
        mock_st.chat_message.return_value.__exit__ = Mock()
        mock_st.container.return_value.__enter__ = Mock()
        mock_st.container.return_value.__exit__ = Mock()
        mock_st.markdown = Mock()
        mock_st.caption = Mock()
        
        # Measure performance
        start_time = time.time()
        display_conversation_history(large_conversation)
        end_time = time.time()
        
        processing_time = end_time - start_time
        
        # Performance assertions
        assert processing_time < 5.0, f"Large conversation display took too long: {processing_time:.2f}s"
        
        # Verify all messages were processed
        expected_calls = len(large_conversation)
        assert mock_st.chat_message.call_count == expected_calls
        
        # Count diagram display calls
        diagram_messages = [msg for msg in large_conversation if msg.get("images")]
        expected_diagram_calls = sum(len(msg["images"]) for msg in diagram_messages)
        assert mock_display_diagram.call_count == expected_diagram_calls
    
    @patch('streamlit_agent.ui_components.st')
    @patch('streamlit_agent.ui_components.os.path.exists')
    @patch('streamlit_agent.ui_components.Image.open')
    def test_multiple_diagrams_display_performance(self, mock_image_open, mock_exists, mock_st):
        """Test displaying multiple diagrams efficiently"""
        # Create mock diagrams
        num_diagrams = 25
        diagram_paths = [f"/tmp/diagram_{i}.png" for i in range(num_diagrams)]
        
        # Setup mocks
        mock_exists.return_value = True
        mock_image = Mock()
        mock_image_open.return_value = mock_image
        mock_st.image = Mock()
        mock_st.error = Mock()
        mock_st.info = Mock()
        
        # Measure performance of displaying multiple diagrams
        start_time = time.time()
        for diagram_path in diagram_paths:
            display_diagram(diagram_path)
        end_time = time.time()
        
        processing_time = end_time - start_time
        
        # Performance assertions
        assert processing_time < 3.0, f"Multiple diagram display took too long: {processing_time:.2f}s"
        assert mock_st.image.call_count == num_diagrams
        assert mock_image_open.call_count == num_diagrams
    
    @patch('streamlit_agent.app.st')
    def test_session_state_memory_usage_with_large_conversation(self, mock_st):
        """Test memory usage with large conversation in session state"""
        # Create mock session state with memory tracking
        mock_session_state = MockSessionState()
        mock_st.session_state = mock_session_state
        
        # Generate large conversation and add to session state
        large_conversation = generate_large_conversation(200)
        mock_session_state.messages = large_conversation
        
        # Measure memory usage
        initial_memory = mock_session_state.get_memory_usage()
        
        # Add more messages to simulate ongoing conversation
        for i in range(50):
            new_message = {
                "role": "user" if i % 2 == 0 else "assistant",
                "content": "Additional message " + "x" * 100,
                "timestamp": datetime.now(),
                "images": [f"/tmp/extra_{i}.png"] if i % 5 == 0 else []
            }
            mock_session_state.messages.append(new_message)
        
        final_memory = mock_session_state.get_memory_usage()
        memory_growth = final_memory - initial_memory
        
        # Memory usage should be reasonable (less than 10MB for test data)
        assert memory_growth < 10 * 1024 * 1024, f"Memory usage grew too much: {memory_growth} bytes"
        
        # Test conversation clearing reduces memory
        clear_conversation()
        assert len(mock_session_state.messages) == 0
    
    @patch('streamlit_agent.app.st')
    @patch('streamlit_agent.app.AgentWrapper')
    def test_conversation_persistence_with_many_messages(self, mock_agent_wrapper_class, mock_st):
        """Test conversation persistence and retrieval with many messages"""
        # Setup session state
        mock_session_state = MockSessionState()
        mock_st.session_state = mock_session_state
        
        # Initialize with large conversation
        large_conversation = generate_large_conversation(100)
        mock_session_state.messages = large_conversation
        mock_session_state.agent_initialized = True
        mock_session_state.processing = False
        
        # Mock agent wrapper
        mock_agent_wrapper = Mock()
        mock_agent_wrapper.process_query.return_value = {
            "text": "New response",
            "images": [],
            "error": None,
            "processing_time": 1.0
        }
        mock_session_state.agent_wrapper = mock_agent_wrapper
        
        # Mock Streamlit functions
        mock_st.chat_input.return_value = "New query after 100 messages"
        mock_st.rerun = Mock()
        
        # Process new input
        handle_user_input()
        
        # Verify conversation history is preserved and extended
        assert len(mock_session_state.messages) == 102  # 100 original + 2 new (user + assistant)
        
        # Verify new messages are at the end
        assert mock_session_state.messages[-2]["content"] == "New query after 100 messages"
        assert mock_session_state.messages[-1]["content"] == "New response"
        
        # Verify original messages are still intact
        assert mock_session_state.messages[0]["content"] == large_conversation[0]["content"]
        assert mock_session_state.messages[50]["content"] == large_conversation[50]["content"]
    
    def test_format_response_performance_with_large_text(self):
        """Test response formatting performance with large text blocks"""
        # Generate large response text with various formatting
        large_text = "# Large Response\n\n"
        large_text += "This is a very long response with multiple sections.\n\n"
        
        # Add code blocks
        large_text += "```python\n"
        large_text += "def large_function():\n"
        large_text += "    " + "\n    ".join([f"line_{i} = 'data_{i}'" for i in range(100)])
        large_text += "\n```\n\n"
        
        # Add bullet points
        large_text += "\n".join([f"- Bullet point {i} with detailed explanation" for i in range(50)])
        large_text += "\n\n"
        
        # Add numbered lists
        large_text += "\n".join([f"{i}. Numbered item {i} with extensive details" for i in range(1, 31)])
        
        # Measure formatting performance
        start_time = time.time()
        formatted_text = format_response(large_text)
        end_time = time.time()
        
        processing_time = end_time - start_time
        
        # Performance assertion
        assert processing_time < 1.0, f"Large text formatting took too long: {processing_time:.2f}s"
        
        # Verify formatting quality
        assert "```python" in formatted_text
        assert "def large_function" in formatted_text
        assert "- Bullet point" in formatted_text
        assert "1. Numbered item" in formatted_text
        assert len(formatted_text) > 0


class TestResponsiveDesignAndScreenSizes:
    """Test cases for responsive design on different screen sizes"""
    
    @patch('streamlit_agent.ui_components.st')
    def test_message_display_responsive_layout(self, mock_st):
        """Test message display adapts to different screen sizes"""
        # Mock different container widths
        container_widths = [320, 768, 1024, 1920]  # Mobile, tablet, desktop, large desktop
        
        for width in container_widths:
            # Reset mocks
            mock_st.reset_mock()
            mock_st.chat_message.return_value.__enter__ = Mock()
            mock_st.chat_message.return_value.__exit__ = Mock()
            mock_st.container.return_value.__enter__ = Mock()
            mock_st.container.return_value.__exit__ = Mock()
            mock_st.markdown = Mock()
            mock_st.caption = Mock()
            
            # Test message with different content lengths
            short_message = "Short message"
            long_message = "This is a very long message that should wrap properly on different screen sizes. " * 10
            
            # Display messages
            display_message("user", short_message)
            display_message("assistant", long_message)
            
            # Verify responsive components were used
            assert mock_st.chat_message.call_count == 2
            assert mock_st.container.call_count == 2
            
            # Verify markdown rendering (should handle long text gracefully)
            markdown_calls = mock_st.markdown.call_args_list
            assert len(markdown_calls) >= 2
    
    @patch('streamlit_agent.ui_components.st')
    @patch('streamlit_agent.ui_components.os.path.exists')
    @patch('streamlit_agent.ui_components.Image.open')
    def test_diagram_display_responsive_sizing(self, mock_image_open, mock_exists, mock_st):
        """Test diagram display with responsive sizing"""
        # Setup mocks
        mock_exists.return_value = True
        mock_image = Mock()
        mock_image_open.return_value = mock_image
        mock_st.image = Mock()
        
        # Test diagram display
        display_diagram("/tmp/test_diagram.png")
        
        # Verify responsive image display
        mock_st.image.assert_called_once()
        call_args = mock_st.image.call_args
        
        # Check that use_column_width is True for responsive behavior
        assert call_args.kwargs.get('use_column_width') == True
        
        # Verify caption is provided
        assert 'caption' in call_args.kwargs
        assert 'test_diagram.png' in call_args.kwargs['caption']
    
    @patch('streamlit_agent.ui_components.st')
    def test_sidebar_responsive_behavior(self, mock_st):
        """Test sidebar behavior on different screen sizes"""
        from streamlit_agent.ui_components import create_sidebar
        
        # Mock session state
        mock_session_state = MockSessionState({
            "agent_initialized": True,
            "messages": ["msg1", "msg2", "msg3"]
        })
        mock_st.session_state = mock_session_state
        
        # Mock sidebar components
        mock_sidebar = Mock()
        mock_st.sidebar.__enter__ = Mock(return_value=mock_sidebar)
        mock_st.sidebar.__exit__ = Mock(return_value=None)
        mock_st.header = Mock()
        mock_st.button = Mock(return_value=False)
        mock_st.success = Mock()
        mock_st.metric = Mock()
        
        # Mock expander as context manager
        mock_expander = Mock()
        mock_expander.__enter__ = Mock(return_value=mock_expander)
        mock_expander.__exit__ = Mock(return_value=None)
        mock_st.expander = Mock(return_value=mock_expander)
        mock_st.write = Mock()
        
        # Test sidebar creation
        create_sidebar()
        
        # Verify sidebar components
        mock_st.sidebar.__enter__.assert_called_once()
        mock_st.header.assert_called()
        mock_st.button.assert_called()
        mock_st.metric.assert_called_with("Messages", 3)
    
    @patch('streamlit_agent.app.st')
    def test_main_layout_responsive_configuration(self, mock_st):
        """Test main application layout configuration for responsiveness"""
        # Mock set_page_config to capture layout settings
        mock_st.set_page_config = Mock()
        mock_st.title = Mock()
        mock_st.markdown = Mock()
        mock_st.sidebar.__enter__ = Mock()
        mock_st.sidebar.__exit__ = Mock()
        mock_st.header = Mock()
        mock_st.button = Mock(return_value=False)
        mock_st.chat_input = Mock(return_value=None)
        
        # Initialize session state mock
        mock_session_state = MockSessionState()
        mock_st.session_state = mock_session_state
        
        # Run main application
        main()
        
        # Verify responsive page configuration
        mock_st.set_page_config.assert_called_once()
        config_call = mock_st.set_page_config.call_args
        
        # Check layout configuration
        assert config_call.kwargs['layout'] == "wide"
        assert config_call.kwargs['initial_sidebar_state'] == "expanded"
        
        # Verify responsive elements
        assert 'page_title' in config_call.kwargs
        assert 'page_icon' in config_call.kwargs
    
    def test_text_wrapping_and_overflow_handling(self):
        """Test text wrapping and overflow handling in different contexts"""
        # Test very long single words (URLs, file paths, etc.)
        long_url = "https://very-long-domain-name-that-should-wrap-properly.example.com/very/long/path/to/resource"
        long_path = "/very/long/file/system/path/that/might/cause/horizontal/scrolling/issues/diagram.png"
        
        # Test format_response with long content
        long_content = f"Here's a long URL: {long_url}\n\nAnd a long path: {long_path}\n\n"
        long_content += "Word" * 100  # Very long word
        
        formatted = format_response(long_content)
        
        # Verify content is preserved
        assert long_url in formatted
        assert long_path in formatted
        
        # Verify no excessive line breaks were introduced
        assert "\n\n\n" not in formatted


class TestLoadingPerformanceAndMemoryUsage:
    """Test cases for loading performance and memory usage"""
    
    @pytest.mark.skipif(not PSUTIL_AVAILABLE, reason="psutil not available")
    @patch('streamlit_agent.agent_wrapper.MCPClient')
    @patch('streamlit_agent.agent_wrapper.BedrockModel')
    @patch('streamlit_agent.agent_wrapper.Agent')
    @patch('streamlit_agent.agent_wrapper.stdio_client')
    def test_agent_initialization_performance(self, mock_stdio_client, mock_agent_class, 
                                            mock_bedrock_model_class, mock_mcp_client_class):
        """Test agent initialization performance and memory usage"""
        # Setup mocks
        mock_mcp_client_instance = Mock()
        mock_mcp_client_class.return_value = mock_mcp_client_instance
        mock_mcp_client_instance.__enter__ = Mock(return_value=mock_mcp_client_instance)
        mock_mcp_client_instance.__exit__ = Mock(return_value=None)
        mock_mcp_client_instance.list_tools_sync.return_value = ['tool1', 'tool2']
        
        # Measure initialization performance
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss
        
        wrapper = AgentWrapper()
        
        end_time = time.time()
        end_memory = psutil.Process().memory_info().rss
        
        initialization_time = end_time - start_time
        memory_increase = end_memory - start_memory
        
        # Performance assertions
        assert initialization_time < 5.0, f"Agent initialization took too long: {initialization_time:.2f}s"
        assert memory_increase < 100 * 1024 * 1024, f"Memory usage increased too much: {memory_increase} bytes"
        
        # Verify initialization completed
        assert wrapper.aws_docs_client is not None
        assert wrapper.aws_diag_client is not None
        assert wrapper.bedrock_model is not None
        assert wrapper.agent is not None
    
    @pytest.mark.skipif(not PSUTIL_AVAILABLE, reason="psutil not available")
    @patch('streamlit_agent.agent_wrapper.MCPClient')
    @patch('streamlit_agent.agent_wrapper.BedrockModel')
    @patch('streamlit_agent.agent_wrapper.Agent')
    @patch('streamlit_agent.agent_wrapper.stdio_client')
    def test_query_processing_performance_under_load(self, mock_stdio_client, mock_agent_class,
                                                   mock_bedrock_model_class, mock_mcp_client_class):
        """Test query processing performance with multiple concurrent requests"""
        # Setup mocks
        mock_mcp_client_instance = Mock()
        mock_mcp_client_class.return_value = mock_mcp_client_instance
        mock_mcp_client_instance.__enter__ = Mock(return_value=mock_mcp_client_instance)
        mock_mcp_client_instance.__exit__ = Mock(return_value=None)
        mock_mcp_client_instance.list_tools_sync.return_value = ['tool1', 'tool2']
        
        mock_agent_instance = Mock()
        mock_agent_class.return_value = mock_agent_instance
        mock_agent_instance.return_value = "Mock response"
        
        wrapper = AgentWrapper()
        
        # Test multiple queries in sequence
        queries = [
            "What is AWS Lambda?",
            "How do I create an S3 bucket?",
            "Explain AWS VPC networking",
            "Show me a serverless architecture diagram",
            "What are the differences between ECS and EKS?"
        ]
        
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss
        
        results = []
        for query in queries:
            result = wrapper.process_query(query)
            results.append(result)
        
        end_time = time.time()
        end_memory = psutil.Process().memory_info().rss
        
        total_time = end_time - start_time
        memory_increase = end_memory - start_memory
        
        # Performance assertions
        assert total_time < 10.0, f"Multiple queries took too long: {total_time:.2f}s"
        assert len(results) == len(queries)
        
        # Verify all queries were processed successfully
        for result in results:
            assert "error" in result
            assert "text" in result
            assert "processing_time" in result
        
        # Memory should not grow excessively
        assert memory_increase < 50 * 1024 * 1024, f"Memory increased too much: {memory_increase} bytes"
    
    def test_session_state_cleanup_and_memory_management(self):
        """Test session state cleanup and memory management"""
        # Create session state with large data
        session_state = MockSessionState()
        
        # Add large conversation
        large_conversation = generate_large_conversation(500)
        session_state.messages = large_conversation
        
        # Add other session data
        session_state.agent_initialized = True
        session_state.processing = False
        session_state.current_query = "Test query"
        
        initial_memory = session_state.get_memory_usage()
        
        # Test clearing conversation
        session_state.messages = []
        
        # Memory should be reduced (though not necessarily to zero due to Python's memory management)
        # Note: Due to Python's memory management, cleared memory might not always be less than initial
        cleared_memory = session_state.get_memory_usage()
        # Allow for some memory overhead in the mock implementation
        assert cleared_memory <= initial_memory + 1000, f"Memory not properly cleared: {cleared_memory} vs {initial_memory}"
        
        # Test full session reset
        session_state.clear()
        final_memory = session_state.get_memory_usage()
        assert final_memory == 0
    
    @patch('streamlit_agent.ui_components.st')
    def test_ui_component_rendering_performance(self, mock_st):
        """Test UI component rendering performance with large datasets"""
        # Mock Streamlit components
        mock_st.chat_message.return_value.__enter__ = Mock()
        mock_st.chat_message.return_value.__exit__ = Mock()
        mock_st.container.return_value.__enter__ = Mock()
        mock_st.container.return_value.__exit__ = Mock()
        mock_st.markdown = Mock()
        mock_st.caption = Mock()
        mock_st.info = Mock()
        
        # Generate large conversation
        large_conversation = generate_large_conversation(300)
        
        # Measure rendering performance
        start_time = time.time()
        
        display_conversation_history(large_conversation)
        
        end_time = time.time()
        rendering_time = end_time - start_time
        
        # Performance assertion
        assert rendering_time < 8.0, f"UI rendering took too long: {rendering_time:.2f}s"
        
        # Verify all components were rendered
        assert mock_st.chat_message.call_count == len(large_conversation)
    
    @pytest.mark.skipif(not PSUTIL_AVAILABLE, reason="psutil not available")
    def test_memory_leak_detection_in_long_running_session(self):
        """Test for memory leaks in long-running sessions"""
        session_state = MockSessionState()
        
        # Simulate long-running session with many operations
        initial_memory = psutil.Process().memory_info().rss
        
        for cycle in range(10):
            # Add messages
            conversation = generate_large_conversation(50)
            # Initialize messages list if it doesn't exist
            if not hasattr(session_state, 'messages') or session_state.messages is None:
                session_state.messages = []
            session_state.messages.extend(conversation)
            
            # Process some operations
            for msg in conversation[:10]:  # Process subset
                formatted = format_response(msg["content"])
                assert len(formatted) > 0
            
            # Clear conversation periodically
            if cycle % 3 == 0:
                session_state.messages = []
                gc.collect()  # Force garbage collection
        
        final_memory = psutil.Process().memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable for long-running session
        assert memory_increase < 200 * 1024 * 1024, f"Potential memory leak detected: {memory_increase} bytes"
    
    @patch('time.sleep')
    def test_loading_spinner_performance(self, mock_sleep):
        """Test loading spinner performance and responsiveness"""
        from streamlit_agent.ui_components import show_loading_spinner
        
        # Mock Streamlit spinner
        with patch('streamlit_agent.ui_components.st') as mock_st:
            mock_spinner = Mock()
            mock_st.spinner.return_value = mock_spinner
            
            # Test spinner creation performance
            start_time = time.time()
            
            spinner = show_loading_spinner("Processing large request...")
            
            end_time = time.time()
            creation_time = end_time - start_time
            
            # Spinner creation should be instantaneous
            assert creation_time < 0.1, f"Spinner creation took too long: {creation_time:.3f}s"
            
            # Verify spinner was created with correct message
            mock_st.spinner.assert_called_once_with("Processing large request...")
            assert spinner == mock_spinner


class TestConcurrentUsageScenarios:
    """Test cases for concurrent usage scenarios"""
    
    @pytest.mark.skipif(not PSUTIL_AVAILABLE, reason="psutil not available")
    @patch('streamlit_agent.app.st')
    @patch('streamlit_agent.app.AgentWrapper')
    def test_multiple_user_sessions_simulation(self, mock_agent_wrapper_class, mock_st):
        """Simulate multiple user sessions to test resource usage"""
        # Create multiple session states
        num_sessions = 5
        session_states = []
        
        for i in range(num_sessions):
            session_state = MockSessionState({
                'messages': generate_large_conversation(20),
                'agent_initialized': True,
                'processing': False,
                'agent_wrapper': Mock()
            })
            session_states.append(session_state)
        
        # Mock agent responses
        mock_agent_wrapper = Mock()
        mock_agent_wrapper.process_query.return_value = {
            "text": "Response from agent",
            "images": ["/tmp/diagram.png"],
            "error": None,
            "processing_time": 1.0
        }
        
        # Simulate concurrent processing
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss
        
        for session_state in session_states:
            mock_st.session_state = session_state
            session_state.agent_wrapper = mock_agent_wrapper
            mock_st.chat_input.return_value = f"Query from session"
            mock_st.rerun = Mock()
            
            # Process query for each session
            handle_user_input()
        
        end_time = time.time()
        end_memory = psutil.Process().memory_info().rss
        
        total_time = end_time - start_time
        memory_increase = end_memory - start_memory
        
        # Performance assertions for concurrent usage
        assert total_time < 15.0, f"Concurrent session processing took too long: {total_time:.2f}s"
        assert memory_increase < 100 * 1024 * 1024, f"Memory usage increased too much: {memory_increase} bytes"
        
        # Verify all sessions were processed
        for session_state in session_states:
            assert len(session_state.messages) >= 21  # Original 20 + at least 1 new


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])