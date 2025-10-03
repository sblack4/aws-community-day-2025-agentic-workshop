"""
UI Components Module

Reusable UI components and formatting utilities for the Streamlit interface.
Handles message display, diagram rendering, error messages, and loading indicators.
"""

import streamlit as st
from typing import List, Optional
from datetime import datetime
import os
from PIL import Image


def display_message(role: str, content: str, images: List[str] = None, timestamp: Optional[datetime] = None):
    """
    Display a chat message with role-based styling and proper formatting
    
    Args:
        role: Message role ('user' or 'assistant')
        content: Message content text
        images: Optional list of image file paths to display
        timestamp: Optional timestamp for the message
    """
    # Create message container with role-based styling
    with st.chat_message(role):
        # Create a container for better layout control
        message_container = st.container()
        
        with message_container:
            # Display timestamp with role-specific styling
            if timestamp:
                timestamp_str = timestamp.strftime('%I:%M:%S %p')
                if role == "user":
                    st.caption(f"🙋 *You - {timestamp_str}*")
                else:
                    st.caption(f"🤖 *Assistant - {timestamp_str}*")
            
            # Apply role-based content rendering
            if role == "assistant":
                # Enhanced markdown rendering for agent responses
                formatted_content = format_response(content)
                st.markdown(formatted_content, unsafe_allow_html=False)
            else:
                # User messages with clean styling
                st.markdown(f"**{content}**")
        
        # Display images if provided
        if images:
            st.markdown("---")  # Separator before images
            for image_path in images:
                display_diagram(image_path)


def display_diagram(image_path: str):
    """
    Display diagram image with proper sizing
    
    Args:
        image_path: Path to the diagram image file
    """
    try:
        # Check if file exists
        if not os.path.exists(image_path):
            st.error(f"Diagram file not found: {image_path}")
            return
        
        # Try to load and display the image
        try:
            image = Image.open(image_path)
            # Display with responsive sizing - use_column_width for responsiveness
            st.image(image, caption=f"Generated diagram: {os.path.basename(image_path)}", 
                    use_column_width=True)
        except Exception as img_error:
            st.error(f"Error loading image {os.path.basename(image_path)}: {str(img_error)}")
            # Show file path as fallback
            st.info(f"Diagram saved at: {image_path}")
            
    except Exception as e:
        st.error(f"Error displaying diagram: {str(e)}")
        # Provide fallback information
        st.info(f"Diagram path: {image_path}")


def show_loading_spinner(message: str = "Processing your query..."):
    """
    Show processing indicator
    
    Args:
        message: Loading message to display
    """
    return st.spinner(message)


def format_response(response: str) -> str:
    """
    Format agent response for enhanced markdown display
    
    Args:
        response: Raw agent response text
        
    Returns:
        Formatted response string with proper markdown
    """
    # Clean up response text
    formatted = response.strip()
    
    # Ensure proper line breaks for readability
    formatted = formatted.replace('\n\n\n', '\n\n')
    
    # Handle code blocks properly
    if '```' in formatted:
        # Ensure code blocks have proper spacing
        formatted = formatted.replace('```\n', '```\n')
        formatted = formatted.replace('\n```', '\n```')
    
    # Enhance bullet points for better readability
    lines = formatted.split('\n')
    enhanced_lines = []
    
    for line in lines:
        # Convert simple dashes to proper markdown bullets
        if line.strip().startswith('- '):
            enhanced_lines.append(line)
        elif line.strip().startswith('* '):
            enhanced_lines.append(line)
        # Handle numbered lists
        elif line.strip() and line.strip()[0].isdigit() and '. ' in line:
            enhanced_lines.append(line)
        else:
            enhanced_lines.append(line)
    
    formatted = '\n'.join(enhanced_lines)
    
    # Ensure proper spacing around headers
    formatted = formatted.replace('\n#', '\n\n#')
    formatted = formatted.replace('#\n', '#\n\n')
    
    # Clean up excessive spacing
    while '\n\n\n' in formatted:
        formatted = formatted.replace('\n\n\n', '\n\n')
    
    return formatted


def show_error_message(error: str, error_type: str = "Error"):
    """
    Display error message with proper styling
    
    Args:
        error: Error message to display
        error_type: Type of error (Error, Warning, etc.)
    """
    if error_type.lower() == "warning":
        st.warning(f"⚠️ {error}")
    else:
        st.error(f"❌ {error}")
        
        # Add expandable details for debugging
        with st.expander("Troubleshooting Tips"):
            st.write("""
            **Common solutions:**
            - Check your AWS credentials are properly configured
            - Ensure MCP servers are running and accessible
            - Verify your internet connection
            - Try refreshing the page or restarting the application
            """)


def show_success_message(message: str):
    """
    Display success message with proper styling
    
    Args:
        message: Success message to display
    """
    st.success(f"✅ {message}")


def show_info_message(message: str):
    """
    Display info message with proper styling
    
    Args:
        message: Info message to display
    """
    st.info(f"ℹ️ {message}")


def create_sidebar():
    """Create sidebar with conversation controls"""
    with st.sidebar:
        st.header("🤖 Agent Controls")
        
        # Clear conversation button
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            if "messages" in st.session_state:
                st.session_state.messages = []
            st.rerun()
        
        # Agent status
        st.subheader("Agent Status")
        if st.session_state.get("agent_initialized", False):
            st.success("Agent Ready")
        else:
            st.warning("Agent Initializing...")
        
        # Conversation stats
        if "messages" in st.session_state:
            message_count = len(st.session_state.messages)
            st.metric("Messages", message_count)
        
        # Help section
        with st.expander("💡 How to Use"):
            st.write("""
            **Ask questions about:**
            - AWS services and documentation
            - Architecture diagrams
            - Best practices
            - Service comparisons
            
            **Example queries:**
            - "How do I set up a Lambda function?"
            - "Show me a diagram of a serverless architecture"
            - "What are the differences between ECS and EKS?"
            """)


def create_progress_bar(progress: float, text: str = ""):
    """
    Create a progress bar with optional text
    
    Args:
        progress: Progress value between 0.0 and 1.0
        text: Optional progress text
    """
    if text:
        st.text(text)
    return st.progress(progress)


def display_conversation_history(messages: List[dict]):
    """
    Display conversation history with proper chronological ordering and styling
    
    Args:
        messages: List of message dictionaries with role, content, timestamp, and optional images
    """
    if not messages:
        st.info("💬 Start a conversation by asking a question about AWS services!")
        return
    
    # Display messages in chronological order
    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")
        timestamp = message.get("timestamp")
        images = message.get("images", [])
        
        # Convert timestamp string back to datetime if needed
        if isinstance(timestamp, str):
            try:
                timestamp = datetime.fromisoformat(timestamp)
            except (ValueError, TypeError):
                timestamp = None
        
        display_message(role, content, images, timestamp)


def create_message_dict(role: str, content: str, images: List[str] = None, timestamp: Optional[datetime] = None) -> dict:
    """
    Create a properly formatted message dictionary for session state storage
    
    Args:
        role: Message role ('user' or 'assistant')
        content: Message content text
        images: Optional list of image file paths
        timestamp: Optional timestamp, defaults to current time
        
    Returns:
        Dictionary formatted for session state storage
    """
    if timestamp is None:
        timestamp = datetime.now()
    
    return {
        "role": role,
        "content": content,
        "timestamp": timestamp.isoformat(),  # Store as string for session state
        "images": images or []
    }