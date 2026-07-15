#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Minimal smoke test for MaiAgent API.

Usage (set your env first):
  $env:MAIAGENT_API_KEY=""
  $env:MAIAGENT_CHATBOT_ID = os.environ.get("MAIAGENT_CHATBOT_ID", "")
  python maiagent_smoke.py "Hello, world"

Optional env:
  MAIAGENT_BASE_URL   # default: https://api.maiagent.ai/api/v1/
  MAIAGENT_KB_ID      # if you want to include knowledge base context
  MAIAGENT_FILE_IDS   # comma-separated file ids
  STREAM=true         # enable streaming mode
"""

import json
import os
import sys
import logging
from typing import List, Optional

from maiagent import MaiAgentHelper


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def parse_file_ids() -> Optional[List[str]]:
    raw = os.environ.get("MAIAGENT_FILE_IDS")
    if not raw:
        return None
    return [fid.strip() for fid in raw.split(",") if fid.strip()]


def run_smoke(message: str):
    api_key = os.environ.get("MAIAGENT_API_KEY")
    chatbot_id = os.environ.get("MAIAGENT_CHATBOT_ID")
    base_url = os.environ.get("MAIAGENT_BASE_URL", "https://api.maiagent.ai/api/v1/")
    kb_id = os.environ.get("MAIAGENT_KB_ID")
    file_ids = parse_file_ids()
    is_stream = os.environ.get("STREAM", "false").lower() == "true"

    if not api_key or not chatbot_id:
        raise SystemExit("MAIAGENT_API_KEY and MAIAGENT_CHATBOT_ID are required.")

    logger.info("Starting smoke test (stream=%s)", is_stream)
    logger.info("chatbot_id=%s kb_id=%s file_ids=%s base_url=%s", chatbot_id, kb_id, file_ids, base_url)

    helper = MaiAgentHelper(api_key=api_key, base_url=base_url)

    if is_stream:
        payload = {
            "message": message,
            "is_streaming": True,
            "knowledge_base_id": kb_id,
            "chatbot_file_ids": file_ids or [],
        }
        logger.info("Sending streaming request...")
        try:
            for chunk in helper.generate_completion(
                chatbot_id=chatbot_id,
                message=message,
                knowledge_base_id=kb_id,
                chatbot_file_ids=file_ids,
                is_streaming=True,
            ):
                print(json.dumps(chunk, ensure_ascii=False))
                if getattr(chunk, "get", None) and chunk.get("done"):
                    break
        except Exception as e:
            logger.exception("Streaming request failed: %s", e)
            raise
    else:
        logger.info("Sending non-streaming request...")
        try:
            result = helper.generate_completion(
                chatbot_id=chatbot_id,
                message=message,
                knowledge_base_id=kb_id,
                chatbot_file_ids=file_ids,
                is_streaming=False,
                return_full_response=True,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
        except Exception as e:
            logger.exception("Non-streaming request failed: %s", e)
            raise

    logger.info("Smoke test finished.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python maiagent_smoke.py \"your message\"")
    run_smoke(sys.argv[1])
