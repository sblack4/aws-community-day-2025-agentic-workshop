"""
Unit tests for the AgentWrapper class.

Tests MCP client initialization, query processing with mock responses,
and diagram path extraction functionality.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, mock_open
import tempfile
import os
from pathlib import Path
from PIL import Image
import io

from streamlit_agent.agent_wrapper import AgentWrapper


class TestAgentWrapper(unittest.TestCase):
    """Test cases for AgentWrapper class."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        # Mock the MCP clients and agent to avoid actual initialization
        self.mock_aws_docs_client = Mock()
        self.mock_aws_diag_client = Mock()
        self.mock_agent = Mock()
        self.mock_bedrock_model = Mock()
    
    @patch('streamlit_agent.agent_wrapper.MCPClient')
    @patch('streamlit_agent.agent_wrapper.BedrockModel')
    @patch('streamlit_agent.agent_wrapper.Agent')
    @patch('streamlit_agent.agent_wrapper.stdio_client')
    def test_mcp_client_initialization(self, mock_stdio_client, mock_agent_class, 
                                     mock_bedrock_model_class, mock_mcp_client_class):
        """Test that MCP clients are properly initialized with correct parameters."""
        # Setup mocks
        mock_mcp_client_instance = Mock()
        mock_mcp_client_class.return_value = mock_mcp_client_instance
        mock_bedrock_model_instance = Mock()
        mock_bedrock_model_class.return_value = mock_bedrock_model_instance
        mock_agent_instance = Mock()
        mock_agent_class.return_value = mock_agent_instance
        
        # Mock the context managers
        mock_mcp_client_instance.__enter__ = Mock(return_value=mock_mcp_client_instance)
        mock_mcp_client_instance.__exit__ = Mock(return_value=None)
        mock_mcp_client_instance.list_tools_sync.return_value = ['tool1', 'tool2']
        
        # Initialize AgentWrapper
        wrapper = AgentWrapper()
        
        # Verify MCP clients were created with correct parameters
        self.assertEqual(mock_mcp_client_class.call_count, 2)
        
        # Verify AWS docs client initialization
        aws_docs_call = mock_mcp_client_class.call_args_list[0]
        self.assertIsNotNone(aws_docs_call)
        
        # Verify AWS diagram client initialization  
        aws_diag_call = mock_mcp_client_class.call_args_list[1]
        self.assertIsNotNone(aws_diag_call)
        
        # Verify Bedrock model initialization
        mock_bedrock_model_class.assert_called_once_with(
            model_id="us.anthropic.claude-3-5-haiku-20241022-v1:0",
            temperature=0.7
        )
        
        # Verify agent initialization
        mock_agent_class.assert_called_once()
        call_args = mock_agent_class.call_args
        self.assertIn('tools', call_args.kwargs)
        self.assertIn('model', call_args.kwargs)
        self.assertIn('system_prompt', call_args.kwargs)
        
        # Verify the system prompt contains expected content
        system_prompt = call_args.kwargs['system_prompt']
        self.assertIn('AWS Certified Solutions Architect', system_prompt)
        self.assertIn('AWS Documentation', system_prompt)
        self.assertIn('generate diagrams', system_prompt)
    
    @patch('streamlit_agent.agent_wrapper.MCPClient')
    @patch('streamlit_agent.agent_wrapper.BedrockModel')
    @patch('streamlit_agent.agent_wrapper.Agent')
    @patch('streamlit_agent.agent_wrapper.stdio_client')
    @patch('time.time')
    def test_query_processing_success(self, mock_time, mock_stdio_client, 
                                    mock_agent_class, mock_bedrock_model_class, 
                                    mock_mcp_client_class):
        """Test successful query processing with mock responses."""
        # Setup time mock
        mock_time.side_effect = [0.0, 1.5]  # start_time, end_time
        
        # Setup MCP client mocks
        mock_mcp_client_instance = Mock()
        mock_mcp_client_class.return_value = mock_mcp_client_instance
        mock_mcp_client_instance.__enter__ = Mock(return_value=mock_mcp_client_instance)
        mock_mcp_client_instance.__exit__ = Mock(return_value=None)
        mock_mcp_client_instance.list_tools_sync.return_value = ['tool1', 'tool2']
        
        # Setup agent mock
        mock_agent_instance = Mock()
        mock_agent_class.return_value = mock_agent_instance
        mock_response = "Here's information about AWS Lambda. Diagram saved to: /path/to/diagram.png"
        mock_agent_instance.return_value = mock_response
        
        # Initialize wrapper and process query
        wrapper = AgentWrapper()
        result = wrapper.process_query("Tell me about AWS Lambda")
        
        # Verify the result structure
        self.assertIsInstance(result, dict)
        self.assertIn('text', result)
        self.assertIn('images', result)
        self.assertIn('error', result)
        self.assertIn('processing_time', result)
        
        # Verify the content
        self.assertEqual(result['text'], mock_response)
        self.assertIsNone(result['error'])
        self.assertEqual(result['processing_time'], 1.5)
        self.assertIsInstance(result['images'], list)
        
        # Verify agent was called with the query
        mock_agent_instance.assert_called_once_with("Tell me about AWS Lambda")
    
    @patch('streamlit_agent.agent_wrapper.MCPClient')
    @patch('streamlit_agent.agent_wrapper.BedrockModel')
    @patch('streamlit_agent.agent_wrapper.Agent')
    @patch('streamlit_agent.agent_wrapper.stdio_client')
    @patch('time.time')
    def test_query_processing_error(self, mock_time, mock_stdio_client, 
                                  mock_agent_class, mock_bedrock_model_class, 
                                  mock_mcp_client_class):
        """Test query processing with error handling."""
        # Setup time mock
        mock_time.side_effect = [0.0, 0.5]  # start_time, end_time
        
        # Setup MCP client mocks
        mock_mcp_client_instance = Mock()
        mock_mcp_client_class.return_value = mock_mcp_client_instance
        mock_mcp_client_instance.__enter__ = Mock(return_value=mock_mcp_client_instance)
        mock_mcp_client_instance.__exit__ = Mock(return_value=None)
        mock_mcp_client_instance.list_tools_sync.return_value = ['tool1', 'tool2']
        
        # Setup agent mock to raise exception
        mock_agent_instance = Mock()
        mock_agent_class.return_value = mock_agent_instance
        mock_agent_instance.side_effect = Exception("Connection failed")
        
        # Initialize wrapper and process query
        wrapper = AgentWrapper()
        result = wrapper.process_query("Test query")
        
        # Verify error handling
        self.assertIsInstance(result, dict)
        self.assertEqual(result['text'], "")
        self.assertEqual(result['images'], [])
        self.assertIsNotNone(result['error'])
        self.assertIn("Error processing query", result['error'])
        self.assertIn("Connection failed", result['error'])
        self.assertEqual(result['processing_time'], 0.5)
    
    def test_extract_diagram_paths_basic_patterns(self):
        """Test diagram path extraction with basic file extension patterns."""
        wrapper = AgentWrapper.__new__(AgentWrapper)  # Create instance without __init__
        
        # Test basic file extension patterns
        response1 = "Here's your diagram: /path/to/diagram.png and another one at /home/user/chart.jpg"
        paths1 = wrapper.extract_diagram_paths(response1)
        self.assertIn("/path/to/diagram.png", paths1)
        self.assertIn("/home/user/chart.jpg", paths1)
        
        # Test with different extensions
        response2 = "Generated files: image.svg, chart.jpeg, and diagram.PNG"
        paths2 = wrapper.extract_diagram_paths(response2)
        self.assertIn("image.svg", paths2)
        self.assertIn("chart.jpeg", paths2)
        self.assertIn("diagram.PNG", paths2)
    
    def test_extract_diagram_paths_context_aware(self):
        """Test diagram path extraction with context-aware patterns."""
        wrapper = AgentWrapper.__new__(AgentWrapper)  # Create instance without __init__
        
        # Test context-aware patterns
        response1 = "Diagram saved to: /tmp/aws_architecture.png"
        paths1 = wrapper.extract_diagram_paths(response1)
        self.assertIn("/tmp/aws_architecture.png", paths1)
        
        response2 = "File generated at: ./diagrams/lambda_flow.svg"
        paths2 = wrapper.extract_diagram_paths(response2)
        self.assertIn("./diagrams/lambda_flow.svg", paths2)
        
        response3 = "Image created at: /home/diagrams/network.jpg"
        paths3 = wrapper.extract_diagram_paths(response3)
        self.assertIn("/home/diagrams/network.jpg", paths3)
        
        response4 = "diagram: architecture.png was generated successfully"
        paths4 = wrapper.extract_diagram_paths(response4)
        self.assertIn("architecture.png", paths4)
    
    def test_extract_diagram_paths_no_duplicates(self):
        """Test that duplicate paths are not included in results."""
        wrapper = AgentWrapper.__new__(AgentWrapper)  # Create instance without __init__
        
        response = "File saved to: diagram.png and also diagram.png was created"
        paths = wrapper.extract_diagram_paths(response)
        
        # Should only contain one instance of diagram.png
        self.assertEqual(paths.count("diagram.png"), 1)
    
    def test_extract_diagram_paths_empty_response(self):
        """Test diagram path extraction with empty or no-match responses."""
        wrapper = AgentWrapper.__new__(AgentWrapper)  # Create instance without __init__
        
        # Empty response
        paths1 = wrapper.extract_diagram_paths("")
        self.assertEqual(paths1, [])
        
        # Response with no file paths
        response2 = "Here's some information about AWS services without any diagrams."
        paths2 = wrapper.extract_diagram_paths(response2)
        self.assertEqual(paths2, [])
        
        # Response with non-image files
        response3 = "Files created: config.txt, data.json, script.py"
        paths3 = wrapper.extract_diagram_paths(response3)
        self.assertEqual(paths3, [])
    
    @patch('streamlit_agent.agent_wrapper.Path')
    @patch('streamlit_agent.agent_wrapper.Image')
    def test_load_diagram_image_success(self, mock_image_class, mock_path_class):
        """Test successful image loading."""
        wrapper = AgentWrapper.__new__(AgentWrapper)  # Create instance without __init__
        
        # Setup mocks
        mock_path_instance = Mock()
        mock_path_class.return_value = mock_path_instance
        mock_path_instance.exists.return_value = True
        
        mock_image_instance = Mock()
        mock_image_class.open.return_value = mock_image_instance
        
        # Test image loading
        result = wrapper.load_diagram_image("/path/to/image.png")
        
        # Verify calls
        mock_path_class.assert_called_once_with("/path/to/image.png")
        mock_path_instance.exists.assert_called_once()
        mock_image_class.open.assert_called_once_with(mock_path_instance)
        
        # Verify result
        self.assertEqual(result, mock_image_instance)
    
    @patch('streamlit_agent.agent_wrapper.Path')
    def test_load_diagram_image_file_not_exists(self, mock_path_class):
        """Test image loading when file doesn't exist."""
        wrapper = AgentWrapper.__new__(AgentWrapper)  # Create instance without __init__
        
        # Setup mock
        mock_path_instance = Mock()
        mock_path_class.return_value = mock_path_instance
        mock_path_instance.exists.return_value = False
        
        # Test image loading
        result = wrapper.load_diagram_image("/path/to/nonexistent.png")
        
        # Verify result
        self.assertIsNone(result)
        mock_path_instance.exists.assert_called_once()
    
    @patch('streamlit_agent.agent_wrapper.Path')
    @patch('streamlit_agent.agent_wrapper.Image')
    @patch('builtins.print')  # Mock print to avoid output during tests
    def test_load_diagram_image_error(self, mock_print, mock_image_class, mock_path_class):
        """Test image loading with error handling."""
        wrapper = AgentWrapper.__new__(AgentWrapper)  # Create instance without __init__
        
        # Setup mocks
        mock_path_instance = Mock()
        mock_path_class.return_value = mock_path_instance
        mock_path_instance.exists.return_value = True
        
        # Make Image.open raise an exception
        mock_image_class.open.side_effect = Exception("Corrupted image file")
        
        # Test image loading
        result = wrapper.load_diagram_image("/path/to/corrupted.png")
        
        # Verify result and error handling
        self.assertIsNone(result)
        mock_print.assert_called_once()
        self.assertIn("Error loading image", mock_print.call_args[0][0])
        self.assertIn("Corrupted image file", mock_print.call_args[0][0])
    
    @patch('streamlit_agent.agent_wrapper.MCPClient')
    @patch('streamlit_agent.agent_wrapper.BedrockModel')
    @patch('streamlit_agent.agent_wrapper.Agent')
    @patch('streamlit_agent.agent_wrapper.stdio_client')
    def test_context_manager(self, mock_stdio_client, mock_agent_class, 
                           mock_bedrock_model_class, mock_mcp_client_class):
        """Test that AgentWrapper works as a context manager."""
        # Setup mocks
        mock_mcp_client_instance = Mock()
        mock_mcp_client_class.return_value = mock_mcp_client_instance
        mock_mcp_client_instance.__enter__ = Mock(return_value=mock_mcp_client_instance)
        mock_mcp_client_instance.__exit__ = Mock(return_value=None)
        mock_mcp_client_instance.list_tools_sync.return_value = ['tool1', 'tool2']
        
        # Test context manager usage
        with AgentWrapper() as wrapper:
            self.assertIsInstance(wrapper, AgentWrapper)
        
        # Context manager should not raise any exceptions


if __name__ == '__main__':
    unittest.main()