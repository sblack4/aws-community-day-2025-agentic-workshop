"""
Main Streamlit Application

Entry point and main UI controller for the Streamlit Agent Interface.
Handles session state management, user input/output, and coordinates with the agent wrapper.
"""

import streamlit as st
import sys
import os
from datetime import datetime
from typing import Optional

# Add the parent directory to the path to ensure proper module imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent_wrapper import AgentWrapper
from ui_components import display_message, display_diagram, show_loading_spinner
import traceback


def main():
    """Main Streamlit application entry point"""
    try:
        # Configure Streamlit page settings and theme
        st.set_page_config(
            page_title="AWS Documentation & Diagram Agent",
            page_icon="🤖",
            layout="wide",
            initial_sidebar_state="expanded",
            menu_items={
                'Get Help': 'https://github.com/your-repo/streamlit-agent',
                'Report a bug': 'https://github.com/your-repo/streamlit-agent/issues',
                'About': "AWS Documentation & Diagram Agent - A Streamlit interface for AWS documentation querying and diagram generation."
            }
        )
        
        # Initialize session state
        initialize_session_state()
        
        # Main title
        st.title("🤖 AWS Documentation & Diagram Agent")
        st.markdown("Ask questions about AWS services and get documentation with diagrams!")
        
        # Sidebar with controls
        with st.sidebar:
            st.header("Conversation Controls")
            
            if st.button("Clear Conversation", type="secondary", use_container_width=True):
                clear_conversation()
                st.success("Conversation cleared!")
                st.rerun()
            
            if st.button("Reset Session", type="secondary", use_container_width=True):
                reset_session()
                st.success("Session reset!")
                st.rerun()
            
            st.divider()
            
            # Agent status
            if st.session_state.processing:
                st.info("🔄 Processing...")
            elif st.session_state.agent_initialized:
                st.success("✅ Agent Ready")
            else:
                st.warning("⚠️ Agent Initializing...")
            
            # Conversation stats
            message_count = len(st.session_state.messages)
            st.metric("Messages", message_count)
            
            # Processing indicator
            if st.session_state.processing:
                st.progress(0.5, "Processing query...")
        
        # Main chat interface
        display_conversation()
        handle_user_input()
        
    except Exception as e:
        st.error("🚨 **Application Error**")
        display_error_message(e, "in main application")
        
        if st.button("Restart Application"):
            # Clear all session state and restart
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()


def initialize_session_state():
    """Initialize conversation history and agent state"""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    if "agent_initialized" not in st.session_state:
        st.session_state.agent_initialized = False
    
    if "current_query" not in st.session_state:
        st.session_state.current_query = ""
    
    if "processing" not in st.session_state:
        st.session_state.processing = False
    
    if "agent_wrapper" not in st.session_state:
        st.session_state.agent_wrapper = None


def reset_session():
    """Reset session state and clear conversation history"""
    st.session_state.messages = []
    st.session_state.current_query = ""
    st.session_state.processing = False
    # Keep agent_initialized and agent_wrapper to avoid re-initialization


def clear_conversation():
    """Clear conversation history while keeping agent initialized"""
    st.session_state.messages = []
    st.session_state.current_query = ""
    st.session_state.processing = False


def display_error_message(error: Exception, context: str = ""):
    """Display user-friendly error messages with recovery options"""
    error_type = type(error).__name__
    error_msg = str(error)
    
    st.error(f"❌ **Error {context}**: {error_type}")
    
    with st.expander("Error Details", expanded=False):
        st.code(error_msg)
        if st.checkbox("Show full traceback"):
            st.code(traceback.format_exc())
    
    # Recovery suggestions based on error type
    if "connection" in error_msg.lower() or "network" in error_msg.lower():
        st.info("💡 **Recovery suggestions:**")
        st.markdown("""
        - Check your internet connection
        - Verify AWS credentials are configured
        - Try again in a few moments
        """)
        if st.button("Retry Connection", key=f"retry_{context}"):
            st.session_state.agent_initialized = False
            st.session_state.agent_wrapper = None
            st.rerun()
    
    elif "credentials" in error_msg.lower() or "auth" in error_msg.lower():
        st.info("💡 **Recovery suggestions:**")
        st.markdown("""
        - Verify AWS credentials are properly configured
        - Check AWS CLI configuration: `aws configure list`
        - Ensure proper IAM permissions for Bedrock access
        """)
    
    else:
        st.info("💡 **Recovery suggestions:**")
        st.markdown("""
        - Try rephrasing your question
        - Clear the conversation and start fresh
        - Reset the session if issues persist
        """)


def show_processing_feedback():
    """Show processing indicators and feedback"""
    if st.session_state.processing:
        st.info("🔄 Processing your request... This may take a moment.")
        show_loading_spinner()


def validate_user_input(prompt: str) -> tuple[bool, str]:
    """Validate user input and return validation result"""
    if not prompt or not prompt.strip():
        return False, "Please enter a valid question."
    
    if len(prompt.strip()) < 3:
        return False, "Please enter a more detailed question."
    
    if len(prompt) > 2000:
        return False, "Question is too long. Please keep it under 2000 characters."
    
    return True, ""


def display_conversation():
    """Render conversation history with proper formatting"""
    # Create a container for the conversation
    chat_container = st.container()
    
    with chat_container:
        # Display all messages in conversation history
        for message in st.session_state.messages:
            display_message(
                role=message["role"],
                content=message["content"],
                images=message.get("images", []),
                timestamp=message.get("timestamp")
            )


def handle_user_input():
    """Process user queries and display responses"""
    # Initialize agent wrapper if not already done
    if not st.session_state.agent_initialized and st.session_state.agent_wrapper is None:
        try:
            with st.spinner("Initializing AWS Agent..."):
                st.session_state.agent_wrapper = AgentWrapper()
                st.session_state.agent_initialized = True
                st.success("✅ Agent initialized successfully!")
        except Exception as e:
            display_error_message(e, "during agent initialization")
            return
    
    # Show processing feedback if currently processing
    show_processing_feedback()
    
    # Disable input during processing
    input_disabled = st.session_state.processing
    
    # Chat input at the bottom
    if prompt := st.chat_input(
        "Ask about AWS services, documentation, or request diagrams...",
        disabled=input_disabled
    ):
        # Validate user input
        is_valid, validation_message = validate_user_input(prompt)
        if not is_valid:
            st.warning(validation_message)
            return
        
        # Add user message to conversation
        user_message = {
            "role": "user",
            "content": prompt,
            "timestamp": datetime.now(),
            "images": []
        }
        st.session_state.messages.append(user_message)
        
        # Display user message immediately
        display_message(
            role=user_message["role"],
            content=user_message["content"],
            timestamp=user_message["timestamp"]
        )
        
        # Process query with agent
        if st.session_state.agent_wrapper:
            try:
                st.session_state.processing = True
                
                # Show processing indicator
                with st.spinner("🔄 Processing your request..."):
                    # Process the query
                    response = st.session_state.agent_wrapper.process_query(prompt)
                
                # Handle different response scenarios
                if response.get("error"):
                    # Agent returned an error
                    assistant_message = {
                        "role": "assistant",
                        "content": f"I encountered an issue: {response['error']}",
                        "timestamp": datetime.now(),
                        "images": []
                    }
                else:
                    # Successful response
                    assistant_message = {
                        "role": "assistant",
                        "content": response.get("text", "No response received"),
                        "timestamp": datetime.now(),
                        "images": response.get("images", [])
                    }
                
                # Add to conversation history
                st.session_state.messages.append(assistant_message)
                
                # Display assistant response
                display_message(
                    role=assistant_message["role"],
                    content=assistant_message["content"],
                    images=assistant_message["images"],
                    timestamp=assistant_message["timestamp"]
                )
                
            except Exception as e:
                # Handle unexpected errors
                display_error_message(e, "while processing query")
                
                # Add error message to conversation
                error_message = {
                    "role": "assistant",
                    "content": "I'm sorry, but I encountered an unexpected error while processing your request. Please try again or rephrase your question.",
                    "timestamp": datetime.now(),
                    "images": []
                }
                st.session_state.messages.append(error_message)
                
                display_message(
                    role=error_message["role"],
                    content=error_message["content"],
                    timestamp=error_message["timestamp"]
                )
            
            finally:
                st.session_state.processing = False
        else:
            st.error("Agent is not properly initialized. Please reset the session and try again.")


if __name__ == "__main__":
    main()