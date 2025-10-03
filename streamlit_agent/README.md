# AWS Documentation & Diagram Agent - Streamlit Interface

A user-friendly Streamlit web interface for the AWS documentation querying and diagram generation agent. This application provides an intuitive chat-based interface to interact with AWS services documentation and generate architectural diagrams.

## Features

- 🤖 **Interactive Chat Interface**: Ask questions about AWS services through a conversational web interface
- 📚 **AWS Documentation Access**: Query comprehensive AWS service documentation using MCP clients
- 🎨 **Diagram Generation**: Automatically generate and display AWS architectural diagrams
- 💬 **Conversation History**: Maintain session-based conversation history
- 🔄 **Real-time Processing**: Live updates and processing indicators
- 🛠️ **Error Handling**: Comprehensive error handling with recovery suggestions

## Prerequisites

Before running the application, ensure you have:

1. **Python 3.8+** installed
2. **AWS Credentials** configured (via AWS CLI, environment variables, or IAM roles)
3. **Bedrock Access** enabled in your AWS account
4. **MCP Servers** configured for AWS documentation and diagrams

### AWS Configuration

Configure your AWS credentials using one of these methods:

```bash
# Option 1: AWS CLI
aws configure

# Option 2: Environment variables
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1

# Option 3: IAM roles (if running on EC2)
# No additional configuration needed
```

### MCP Configuration

Ensure your MCP configuration is set up in `.kiro/settings/mcp.json`:

```json
{
  "mcpServers": {
    "aws-docs": {
      "command": "uvx",
      "args": ["awslabs.aws-documentation-mcp-server@latest"],
      "env": {
        "FASTMCP_LOG_LEVEL": "ERROR"
      },
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

## Installation

1. **Clone the repository** (if not already done):
   ```bash
   git clone <repository-url>
   cd <repository-name>
   ```

2. **Install dependencies**:
   ```bash
   # Install from the streamlit_agent directory
   cd streamlit_agent
   pip install -r requirements.txt
   
   # Or install from the root directory
   pip install -r requirements.txt
   ```

3. **Verify MCP servers** are installed:
   ```bash
   uvx awslabs.aws-documentation-mcp-server@latest --help
   ```

## Usage

### Running the Application

1. **Start the Streamlit app**:
   ```bash
   # From the root directory
   streamlit run streamlit_agent/app.py
   
   # Or use the run script
   ./streamlit_agent/run.sh
   ```

2. **Open your browser** to `http://localhost:8501`

3. **Start chatting** with the AWS agent!

### Example Queries

Try these example queries to get started:

- "What is Amazon S3 and how does it work?"
- "Show me a diagram of a typical web application architecture on AWS"
- "Explain the differences between EC2 instance types"
- "Create a diagram for a serverless application using Lambda and API Gateway"
- "What are the best practices for AWS security?"

### Interface Features

- **Chat Input**: Type your questions in the input field at the bottom
- **Conversation History**: View all previous messages and responses
- **Diagram Display**: Generated diagrams appear inline with responses
- **Sidebar Controls**:
  - Clear conversation history
  - Reset the entire session
  - View agent status and message count
- **Error Handling**: Clear error messages with recovery suggestions

## Troubleshooting

### Common Issues

1. **Agent Initialization Failed**
   - Check AWS credentials configuration
   - Verify Bedrock access permissions
   - Ensure MCP servers are properly configured

2. **Connection Errors**
   - Check internet connectivity
   - Verify AWS service availability
   - Try restarting the application

3. **Diagram Not Displaying**
   - Check if diagram files were generated
   - Verify file permissions
   - Try clearing the conversation and asking again

4. **Slow Response Times**
   - Large queries may take time to process
   - Check AWS region latency
   - Consider breaking complex queries into smaller parts

### Getting Help

- Check the error messages in the interface for specific guidance
- Use the "Show full traceback" option for detailed error information
- Reset the session if issues persist
- Refer to the AWS documentation for service-specific questions

## Development

### Project Structure

```
streamlit_agent/
├── __init__.py              # Package initialization
├── app.py                   # Main Streamlit application
├── agent_wrapper.py         # Agent abstraction layer
├── ui_components.py         # Reusable UI components
├── requirements.txt         # Python dependencies
├── README.md               # This file
├── run.sh                  # Quick start script
├── test_agent_wrapper.py   # Agent wrapper tests
└── test_ui_components.py   # UI component tests
```

### Running Tests

```bash
# Run all tests
pytest streamlit_agent/

# Run specific test files
pytest streamlit_agent/test_agent_wrapper.py
pytest streamlit_agent/test_ui_components.py

# Run with coverage
pytest --cov=streamlit_agent streamlit_agent/
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run the test suite
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the GitHub repository
- Check the troubleshooting section above
- Refer to the AWS and Streamlit documentation