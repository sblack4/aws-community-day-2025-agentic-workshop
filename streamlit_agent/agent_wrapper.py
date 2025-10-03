"""
Agent wrapper module for Streamlit interface.

This module provides an abstraction layer between the Streamlit UI and the Strands agent,
handling MCP client initialization, query processing, and response formatting.
"""

from typing import Optional, Dict, List, Any
import re
import os
from pathlib import Path
from PIL import Image

from mcp import StdioServerParameters, stdio_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient


class AgentWrapper:
    """
    Wrapper class for the Strands agent with MCP clients.
    
    Handles initialization of AWS documentation and diagram MCP clients,
    Bedrock model configuration, and agent setup with tools and system prompt.
    """
    
    def __init__(self):
        """
        Initialize MCP clients and Strands agent with existing configuration.
        
        Sets up:
        - AWS documentation MCP client
        - AWS diagram MCP client  
        - Bedrock model with Claude 3.5 Haiku
        - Strands agent with tools and system prompt
        """
        self.aws_docs_client = None
        self.aws_diag_client = None
        self.agent = None
        self.bedrock_model = None
        self._initialize_clients()
        self._initialize_agent()
    
    def _initialize_clients(self):
        """Initialize AWS documentation and diagram MCP clients."""
        # AWS Documentation MCP Client
        self.aws_docs_client = MCPClient(
            lambda: stdio_client(
                StdioServerParameters(
                    command="uvx", 
                    args=["awslabs.aws-documentation-mcp-server@latest"]
                )
            )
        )
        
        # AWS Diagram MCP Client
        self.aws_diag_client = MCPClient(
            lambda: stdio_client(
                StdioServerParameters(
                    command="uvx",
                    args=[
                        "--with",
                        "sarif-om,jschema_to_python",
                        "awslabs.aws-diagram-mcp-server@latest",
                    ],
                )
            )
        )
    
    def _initialize_agent(self):
        """Initialize Bedrock model and Strands agent with tools."""
        # Initialize Bedrock model with existing configuration
        self.bedrock_model = BedrockModel(
            model_id="us.anthropic.claude-3-5-haiku-20241022-v1:0",
            temperature=0.7,
        )
        
        # System prompt from existing configuration
        system_prompt = """
You are an expert AWS Certified Solutions Architect. Your role is to help customers understand best practices on building on AWS. You can querying the AWS Documentation and generate diagrams. Make sure to tell the customer the full file path of the diagram.
"""
        
        # Initialize agent with MCP clients and tools
        with self.aws_diag_client, self.aws_docs_client:
            all_tools = (
                self.aws_diag_client.list_tools_sync() + 
                self.aws_docs_client.list_tools_sync()
            )
            self.agent = Agent(
                tools=all_tools, 
                model=self.bedrock_model, 
                system_prompt=system_prompt
            )  
  
    def process_query(self, query: str) -> Dict[str, Any]:
        """
        Process user query through the agent and return formatted response.
        
        Args:
            query (str): User input query
            
        Returns:
            Dict containing:
                - text (str): Main response text
                - images (List[str]): Paths to generated diagrams
                - error (Optional[str]): Error message if any
                - processing_time (float): Time taken to process query
        """
        import time
        
        start_time = time.time()
        
        try:
            # Process query through the agent
            with self.aws_diag_client, self.aws_docs_client:
                response = self.agent(query)
                
            # Convert response to string and extract diagram paths
            response_text = str(response)
            diagram_paths = self.extract_diagram_paths(response_text)
            
            processing_time = time.time() - start_time
            
            return {
                "text": response_text,
                "images": diagram_paths,
                "error": None,
                "processing_time": processing_time
            }
            
        except Exception as e:
            processing_time = time.time() - start_time
            return {
                "text": "",
                "images": [],
                "error": f"Error processing query: {str(e)}",
                "processing_time": processing_time
            }
    
    def extract_diagram_paths(self, response: str) -> List[str]:
        """
        Extract file paths from agent response text.
        
        Looks for common file path patterns that indicate generated diagrams.
        
        Args:
            response (str): Agent response text
            
        Returns:
            List[str]: List of file paths found in the response
        """
        diagram_paths = []
        
        # Pattern to match file paths (looking for .png, .jpg, .jpeg, .svg files)
        file_patterns = [
            r'([^\s]+\.(?:png|jpg|jpeg|svg))',  # Basic file extension pattern
            r'(?:saved to|generated at|created at|file path):\s*([^\s\n]+\.(?:png|jpg|jpeg|svg))',  # Context-aware patterns
            r'(?:diagram|image|file):\s*([^\s\n]+\.(?:png|jpg|jpeg|svg))',
        ]
        
        for pattern in file_patterns:
            matches = re.findall(pattern, response, re.IGNORECASE)
            for match in matches:
                # Clean up the path (remove quotes, extra spaces)
                clean_path = match.strip().strip('"\'')
                if clean_path and clean_path not in diagram_paths:
                    diagram_paths.append(clean_path)
        
        return diagram_paths
    
    def load_diagram_image(self, file_path: str) -> Optional[Image.Image]:
        """
        Load and return diagram image if it exists.
        
        Args:
            file_path (str): Path to the image file
            
        Returns:
            Optional[Image.Image]: PIL Image object if file exists and is valid, None otherwise
        """
        try:
            # Convert to Path object for better handling
            path = Path(file_path)
            
            # Check if file exists
            if not path.exists():
                return None
                
            # Try to open and return the image
            image = Image.open(path)
            return image
            
        except Exception as e:
            # Log error but don't raise - return None for graceful handling
            print(f"Error loading image {file_path}: {str(e)}")
            return None
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup resources if needed."""
        # MCP clients handle their own cleanup
        pass