#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
from typing import List

from maiagent import MaiAgentHelper


def getenv_or_default(name: str, default: str = "") -> str:
    value = os.environ.get(name, default).strip()
    return value


def main() -> None:
    api_key = getenv_or_default("MAIAGENT_API_KEY", "")
    chatbot_id = getenv_or_default("MAIAGENT_CHATBOT_ID", "")
    knowledge_base_id = getenv_or_default("MAIAGENT_KB_ID", "")

    # One or multiple file IDs can be provided via the MAIAGENT_FILE_IDS environment variable, separated by commas
    file_ids_env = getenv_or_default("MAIAGENT_FILE_IDS", "")
    chatbot_file_ids: List[str] = [fid.strip() for fid in file_ids_env.split(",") if fid.strip()]
    if not chatbot_file_ids:
        # If not provided, use a placeholder ID for demonstration; please replace with actual file IDs
        chatbot_file_ids = [""]

    # Question/command: Can be provided via the first argument, otherwise use the default question
    # message = " ".join(sys.argv[1:]).strip() or "Please summarize the key points of the document and list them."
    message = " ".join(sys.argv[1:]).strip() or "Please brief summarize the key points of the document and list them in 200 words and in Taiwanese language."

    if not api_key:
        print("[Error] MAIAGENT_API_KEY is not set. Please set the environment variable or provide it in the program.")
        sys.exit(1)

    helper = MaiAgentHelper(api_key=api_key)

    print("=== Streaming started (generate_completion) ===")
    print(f"Chatbot: {chatbot_id}")
    print(f"Knowledge Base: {knowledge_base_id}")
    print(f"Files: {', '.join(chatbot_file_ids)}")
    print(f"Question: {message}")
    print("----------------------------------")

    try:
        stream = helper.generate_completion(
            chatbot_id=chatbot_id,
            message=message,
            knowledge_base_id=knowledge_base_id,
            chatbot_file_ids=chatbot_file_ids,
            is_streaming=True,
        )

        full = []
        for chunk in stream:
            # chunk 由 helper._handle_streaming_completion 規格提供
            content = ""
            if isinstance(chunk, dict):
                content = chunk.get("content", "")
                done = chunk.get("done", False)
            else:
                # 若意外為字串，直接輸出
                content = str(chunk)
                done = False

            if content:
                print(content, end="", flush=True)
                full.append(content)

            if done:
                print()  # 換行
                break

        print("----------------------------------")
        print("=== Streaming ended ===")

    except Exception as e:
        print(f"[Error] Exception occurred during streaming: {e}")
        sys.exit(2)


if __name__ == "__main__":
    main()


