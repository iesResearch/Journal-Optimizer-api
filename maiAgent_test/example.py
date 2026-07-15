import os
from maiagent import MaiAgentHelper
import time

# --- Configuration ---
# Please replace with your actual API key, Chatbot ID, and Knowledge Base ID
# It's recommended to use environment variables for sensitive data like API keys.
API_KEY = os.environ.get("MAIAGENT_API_KEY", "")
CHATBOT_ID = os.environ.get("MAIAGENT_CHATBOT_ID", "")
KNOWLEDGE_BASE_ID = os.environ.get("MAIAGENT_KB_ID", "")  # Optional, for knowledge base operations

# Define chat mode (streaming or non-streaming)
STREAMING_MODE = True  # Set to True for streaming mode, False for non-streaming mode

# --- Initialization ---
# Make sure to replace 'YOUR_API_KEY' if not using environment variables
if API_KEY == "YOUR_API_KEY":
    print("Warning: API_KEY is not set. Please replace 'YOUR_API_KEY' or set the MAIAGENT_API_KEY environment variable.")
agent = MaiAgentHelper(api_key=API_KEY)


def chatbot_completion_example():
    """Demonstrates non-streaming and streaming chatbot completions."""
    if CHATBOT_ID == "YOUR_CHATBOT_ID":
        print("\nSkipping chatbot completion examples because CHATBOT_ID is not set.")
        return

    print("\n--- Example 1: Non-streaming Chatbot Completion ---")
    try:
        content = "Hello, what can you do?"
        print(f"User: {content}")
        response = agent.create_chatbot_completion(
            chatbot_id=CHATBOT_ID,
            content=content,
            is_streaming=False
        )
        print("AI Assistant (non-streaming):")
        print(response.get('content', 'No content received.'))
        conversation_id = response.get('conversationId')
        print(f"Conversation ID: {conversation_id}")

    except Exception as e:
        print(f"An error occurred during non-streaming completion: {e}")

    print("\n--- Example 2: Streaming Chatbot Completion ---")
    try:
        content = "Tell me a short story."
        print(f"User: {content}")
        print("AI Assistant (streaming):")
        full_response = ""
        stream = agent.create_chatbot_completion(
            chatbot_id=CHATBOT_ID,
            content=content,
            is_streaming=True
        )
        for chunk in stream:
            content_part = chunk.get("content", "")
            if content_part:
                print(content_part, end="", flush=True)
                full_response += content_part
        print()  # for newline

    except Exception as e:
        print(f"An error occurred during streaming completion: {e}")


def knowledge_base_example():
    """Demonstrates listing and uploading files to a knowledge base."""
    if KNOWLEDGE_BASE_ID == "YOUR_KNOWLEDGE_BASE_ID":
        print("\nSkipping knowledge base examples because KNOWLEDGE_BASE_ID is not set.")
        return

    print("\n--- Example 3: List Knowledge Bases ---")
    try:
        kbs = agent.list_knowledge_bases()
        print(f"Found {len(kbs.get('results', []))} knowledge bases.")
        for kb in kbs.get('results', []):
            print(f"  - ID: {kb['id']}, Name: {kb['name']}")
    except Exception as e:
        print(f"An error occurred while listing knowledge bases: {e}")

    print("\n--- Example 4: Upload a file to a Knowledge Base ---")
    try:
        # Create a dummy file for upload
        dummy_filename = "sample_knowledge.txt"
        with open(dummy_filename, "w") as f:
            f.write("This is a sample document about AI assistants.\n")
            f.write("MaiAgent is a powerful platform for building them.")

        print(f"Uploading '{dummy_filename}' to Knowledge Base ID: {KNOWLEDGE_BASE_ID}")
        upload_response = agent.upload_knowledge_file(KNOWLEDGE_BASE_ID, dummy_filename)
        print("File uploaded successfully.")
        print(f"Response: {upload_response}")

        # Clean up the dummy file
        os.remove(dummy_filename)
        print(f"Cleaned up dummy file: {dummy_filename}")

    except Exception as e:
        print(f"An error occurred while uploading to the knowledge base: {e}")


def interactive_chat():
    """Interactive chat function that allows users to have a conversation with the chatbot."""
    print("\n=== Welcome to MaiAgent Chatbot ===")
    print("Enter 'exit' or 'quit' to end the conversation")
    print("Enter 'clear' to start a new conversation")
    print("Enter 'mode' to switch streaming/non-streaming mode")
    print("=====================================\n")
    
    global STREAMING_MODE
    conversation_id = None
    
    while True:
        try:
            # Get user input
            user_input = input("\nYou: ").strip()
            
            # Check special commands
            if user_input.lower() in ['exit', 'quit']:
                print("\nThank you for using! Goodbye!")
                break
            elif user_input.lower() == 'clear':
                conversation_id = None
                print("\nStarting a new conversation!")
                continue
            elif user_input.lower() == 'mode':
                STREAMING_MODE = not STREAMING_MODE
                print(f"\nSwitched to {'streaming' if STREAMING_MODE else 'non-streaming'} mode")
                continue
            elif not user_input:
                continue
            
            # Send message to chatbot
            if STREAMING_MODE:
                print("\nBot: ", end='', flush=True)
                full_response = ""
                stream = agent.create_chatbot_completion(
                    chatbot_id=CHATBOT_ID,
                    content=user_input,
                    conversation_id=conversation_id,
                    is_streaming=True
                )
                for chunk in stream:
                    print(chunk)

                    content_part = chunk.get("content", "")
                    if content_part:
                        print(content_part, end="", flush=True)
                        full_response += content_part
                    # Save conversation ID for subsequent dialogue
                    if not conversation_id and chunk.get("conversationId"):
                        conversation_id = chunk.get("conversationId")
                print()  # newline
            else:
                response = agent.create_chatbot_completion(
                    chatbot_id=CHATBOT_ID,
                    content=user_input,
                    conversation_id=conversation_id,
                    is_streaming=False
                )
                print("\nBot:", response.get('content', 'No response received'))
                # Save conversation ID for subsequent dialogue
                if not conversation_id:
                    conversation_id = response.get('conversationId')
                    
        except Exception as e:
            print(f"\nAn error occurred: {str(e)}")
            print("Please try again later")


def generate_completion_example():
    """Demonstrates how to use generate_completion functionality"""
    if CHATBOT_ID == "YOUR_CHATBOT_ID" or KNOWLEDGE_BASE_ID == "YOUR_KNOWLEDGE_BASE_ID":
        print("\nSkipping generate completion example because CHATBOT_ID or KNOWLEDGE_BASE_ID is not set.")
        return

    print("\n--- Example: Using Generate Completion ---")
    try:
        # Define message to summarize
        message = "Please summary it."
        print(f"User: {message}")

        # 使用 generate_completion 取得回應
        response = agent.generate_completion(
            chatbot_id=CHATBOT_ID,
            message=message,
            knowledge_base_id=KNOWLEDGE_BASE_ID,
            chatbot_file_ids=[''],  # 如果有特定文件要參考，可以在這裡加入文件 ID
            is_streaming=False
        )

        print("\nBot response:")
        print(response)

    except Exception as e:
        print(f"An error occurred while generating response: {e}")

def main():
    """
    Main function to demonstrate MaiAgentHelper functionalities.
    """
    print("--- MaiAgent Python SDK Example ---")
    
    try:
        # 執行 generate completion 示例
        generate_completion_example()
        
        # 啟動互動式聊天
        interactive_chat()
    except KeyboardInterrupt:
        print("\n\nProgram interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\nAn unexpected error occurred: {str(e)}")
    finally:
        print("\n--- Program Ended ---")


if __name__ == "__main__":
    main()
