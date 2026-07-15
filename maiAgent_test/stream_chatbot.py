#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MaiAgent Streaming Chatbot
Focused on streaming version chatbot conversation functionality

Author: AI Assistant
Date: 2024
"""

import os
import json
import time
from typing import Generator, Dict, Any
from maiagent import MaiAgentHelper


class StreamChatbot:
    """Streaming chatbot class"""
    
    def __init__(self, api_key: str, chatbot_id: str):
        """
        Initialize streaming chatbot
        
        Args:
            api_key: MaiAgent API key
            chatbot_id: Chatbot ID
        """
        self.agent = MaiAgentHelper(api_key=api_key)
        self.chatbot_id = chatbot_id
        self.conversation_id = None
        
    def start_conversation(self) -> None:
        """Start a new conversation"""
        self.conversation_id = None
        print("🔄 Started a new conversation")
        
    def send_message_stream(self, message: str, debug: bool = False) -> Generator[Dict[str, Any], None, None]:
        """
        Send message and get streaming response
        
        Args:
            message: Message to send
            debug: Whether to enable debug mode
            
        Yields:
            Dict[str, Any]: Streaming response data
        """
        full_response = ""  # Collect complete response content
        
        try:
            # Send message using streaming mode
            stream = self.agent.create_chatbot_completion(
                chatbot_id=self.chatbot_id,
                content=message,
                conversation_id=self.conversation_id,
                is_streaming=True
            )
            
            # Process streaming response
            buffer = ""  # Buffer for incomplete JSON strings
            
            for chunk in stream:
                if debug:
                    print(f"Streaming response: {chunk}")
                    print(f"Streaming response type: {type(chunk)}")
                    print(f"Streaming response length: {len(str(chunk))}")
                    print("=" * 50)
                
                try:
                    # If chunk is string, try to parse as JSON
                    if isinstance(chunk, str):
                        # Add chunk to buffer
                        buffer += chunk
                        
                        # Try to parse JSON in buffer
                        try:
                            json_data = json.loads(buffer)
                            buffer = ""  # Clear buffer
                        except json.JSONDecodeError:
                            # If parsing fails, JSON might be incomplete, continue accumulating
                            if debug:
                                print(f"JSON incomplete, continue accumulating: {buffer[:100]}...")
                            continue
                    else:
                        # If chunk is already a dictionary, use directly
                        json_data = chunk
                        buffer = ""  # Clear buffer
                    
                    if debug:
                        print(f"Parsed JSON data: {json_data}")
                    
                    # Extract content
                    content = json_data.get("content", "")
                    done = json_data.get("done", False)
                    conversation_id = json_data.get("conversationId")
                    
                    if debug:
                        print(f"Extracted content: {content}")
                        print(f"Completion status: {done}")
                    
                    # Update conversation_id
                    if not self.conversation_id and conversation_id:
                        self.conversation_id = conversation_id
                    
                    if content:
                        full_response += content
                        
                        # Generate response data
                        response_data = {
                            "status": "streaming",
                            "content": content,
                            "done": done,
                            "conversation_id": self.conversation_id,
                            "full_response": full_response
                        }
                        yield response_data
                    
                    # If completed, send completion signal
                    if done:
                        final_response = {
                            "status": "success",
                            "message": "Response generation completed",
                            "content": content,
                            "done": True,
                            "conversation_id": self.conversation_id,
                            "full_response": full_response
                        }
                        yield final_response
                        break
                        
                except json.JSONDecodeError as e:
                    if debug:
                        print(f"Failed to parse streaming data: {e}, chunk: {chunk}")
                    
                    # If not JSON format, treat as content directly
                    if isinstance(chunk, str) and chunk.strip():
                        full_response += chunk
                        response_data = {
                            "status": "streaming",
                            "content": chunk,
                            "done": False,
                            "conversation_id": self.conversation_id,
                            "full_response": full_response
                        }
                        yield response_data
                    continue
                        
        except Exception as e:
            error_response = {
                "status": "error",
                "content": f"❌ Error: {str(e)}",
                "done": True,
                "error": True,
                "conversation_id": self.conversation_id,
                "full_response": full_response
            }
            yield error_response
    
    def send_message_non_stream(self, message: str) -> Dict[str, Any]:
        """
        Send message and get non-streaming response
        
        Args:
            message: Message to send
            
        Returns:
            Dict[str, Any]: Complete response
        """
        try:
            response = self.agent.create_chatbot_completion(
                chatbot_id=self.chatbot_id,
                content=message,
                conversation_id=self.conversation_id,
                is_streaming=False
            )
            
            # Update conversation_id
            if not self.conversation_id and response.get("conversationId"):
                self.conversation_id = response.get("conversationId")
                
            return {
                "content": response.get("content", "No response received"),
                "done": True,
                "conversation_id": self.conversation_id
            }
            
        except Exception as e:
            return {
                "content": f"❌ Error: {str(e)}",
                "done": True,
                "error": True,
                "conversation_id": self.conversation_id
            }


def interactive_stream_chat():
    """Interactive streaming chat functionality"""
    
    # Configuration settings
    API_KEY = os.environ.get("MAIAGENT_API_KEY", "")
    CHATBOT_ID = os.environ.get("MAIAGENT_CHATBOT_ID", "")
    
    # Check configuration
    if API_KEY == "YOUR_API_KEY":
        print("⚠️  Warning: Please set MAIAGENT_API_KEY environment variable or modify API_KEY in code")
        return
        
    if CHATBOT_ID == "YOUR_CHATBOT_ID":
        print("⚠️  Warning: Please set correct CHATBOT_ID")
        return
    
    # Initialize chatbot
    chatbot = StreamChatbot(api_key=API_KEY, chatbot_id=CHATBOT_ID)
    
    print("🤖 Welcome to MaiAgent Streaming Chatbot")
    print("=" * 50)
    print("Command instructions:")
    print("  - Enter message directly to start conversation")
    print("  - Enter 'clear' or 'new' to start new conversation")
    print("  - Enter 'mode' to switch streaming/non-streaming mode")
    print("  - Enter 'exit' or 'quit' to end program")
    print("  - Enter 'help' to show this help")
    print("=" * 50)
    
    # Default to streaming mode
    use_streaming = True
    
    while True:
        try:
            # Get user input
            user_input = input(f"\n{'💬' if use_streaming else '📝'} You: ").strip()
            
            # Handle special commands
            if user_input.lower() in ['exit', 'quit', 'leave']:
                print("\n👋 Thank you for using! Goodbye!")
                break
                
            elif user_input.lower() in ['clear', 'new', 'reset']:
                chatbot.start_conversation()
                continue
                
            elif user_input.lower() in ['mode', 'switch']:
                use_streaming = not use_streaming
                mode_text = "streaming" if use_streaming else "non-streaming"
                print(f"\n🔄 Switched to {mode_text} mode")
                continue
                
            elif user_input.lower() in ['help', 'commands']:
                print("\n📖 Command instructions:")
                print("  - Enter message directly to start conversation")
                print("  - Enter 'clear' or 'new' to start new conversation")
                print("  - Enter 'mode' to switch streaming/non-streaming mode")
                print("  - Enter 'exit' or 'quit' to end program")
                print("  - Enter 'help' to show this help")
                continue
                
            elif not user_input:
                continue
            
            # Send message and handle response
            if use_streaming:
                print(f"\n🤖 Bot: ", end="", flush=True)
                
                for chunk in chatbot.send_message_stream(user_input, debug=False):
                    if chunk.get("error"):
                        print(f"\n{chunk['content']}")
                        break
                    
                    content = chunk.get("content", "")
                    if content:
                        print(content, end="", flush=True)
                        
                    # If conversation completed, newline
                    if chunk.get("done"):
                        print()  # newline
                        break
                        
            else:
                # Non-streaming mode
                response = chatbot.send_message_non_stream(user_input)
                
                if response.get("error"):
                    print(f"\n❌ {response['content']}")
                else:
                    print(f"\n🤖 Bot: {response['content']}")
                    
        except KeyboardInterrupt:
            print("\n\n⚠️  Program interrupted by user")
            break
        except Exception as e:
            print(f"\n❌ Error occurred: {str(e)}")
            print("Please try again later")


def demo_streaming_features():
    """Demonstrate streaming features"""
    
    # Configuration settings
    API_KEY = os.environ.get("MAIAGENT_API_KEY", "")
    CHATBOT_ID = os.environ.get("MAIAGENT_CHATBOT_ID", "")
    
    if API_KEY == "YOUR_API_KEY" or CHATBOT_ID == "YOUR_CHATBOT_ID":
        print("⚠️  Please set correct API_KEY and CHATBOT_ID first")
        return
    
    chatbot = StreamChatbot(api_key=API_KEY, chatbot_id=CHATBOT_ID)
    
    print("🎯 Streaming Features Demo")
    print("=" * 40)
    
    # Ask whether to enable debug mode
    debug_mode = input("Enable debug mode? (y/n): ").strip().lower() == 'y'
    
    # Demo questions
    demo_questions = [
        "Tell me a short story",
        "What is artificial intelligence?",
        "Explain the basic concepts of quantum computing"
    ]
    
    for i, question in enumerate(demo_questions, 1):
        print(f"\n📝 Demo {i}: {question}")
        print("🤖 Bot response: ", end="", flush=True)
        
        start_time = time.time()
        full_response = ""
        
        for chunk in chatbot.send_message_stream(question, debug=debug_mode):
            if chunk.get("error"):
                print(f"\n❌ {chunk['content']}")
                break
                
            content = chunk.get("content", "")
            if content:
                print(content, end="", flush=True)
                full_response += content
                
            if chunk.get("done"):
                end_time = time.time()
                print(f"\n⏱️  Response time: {end_time - start_time:.2f} seconds")
                print(f"📊 Total characters: {len(full_response)}")
                break
        
        # Brief pause
        time.sleep(1)
    
    print("\n✅ Demo completed")


def main():
    """Main program"""
    print("🚀 MaiAgent Streaming Chatbot starting...")
    
    try:
        # Display menu
        while True:
            print("\n" + "=" * 50)
            print("📋 Please select function:")
            print("1. Interactive streaming chat")
            print("2. Streaming features demo")
            print("3. Exit")
            print("=" * 50)
            
            choice = input("Please enter option (1-3): ").strip()
            
            if choice == "1":
                interactive_stream_chat()
            elif choice == "2":
                demo_streaming_features()
            elif choice == "3":
                print("👋 Thank you for using!")
                break
            else:
                print("❌ Invalid option, please select again")
                
    except KeyboardInterrupt:
        print("\n\n⚠️  Program interrupted by user")
    except Exception as e:
        print(f"\n❌ Program error occurred: {str(e)}")
    finally:
        print("\n🏁 Program ended")


if __name__ == "__main__":
    main()
