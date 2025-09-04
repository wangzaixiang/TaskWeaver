import json
import os
from datetime import datetime
from typing import List, Optional, Any
from taskweaver.llm.util import ChatMessageType


class LLMLogger:
    def __init__(self, log_file_path: str = "project/logs/llm.log"):
        self.log_file_path = log_file_path
        self._ensure_log_directory()
    
    def _ensure_log_directory(self):
        log_dir = os.path.dirname(self.log_file_path)
        os.makedirs(log_dir, exist_ok=True)
    
    def log_request(
        self,
        messages: List[ChatMessageType],
        model: str,
        stream: bool = True,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        top_p: Optional[float] = None,
        stop: Optional[List[str]] = None,
        llm_alias: Optional[str] = None,
        **kwargs: Any,
    ):
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "type": "request",
            "model": model,
            "llm_alias": llm_alias,
            "parameters": {
                "stream": stream,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "top_p": top_p,
                "stop": stop,
                **kwargs
            },
            "messages": messages
        }
        
        self._write_log_entry(log_entry)
    
    def log_response(
        self,
        response: ChatMessageType,
        model: str,
        llm_alias: Optional[str] = None,
    ):
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "type": "response",
            "model": model,
            "llm_alias": llm_alias,
            "response": response
        }
        
        self._write_log_entry(log_entry)
    
    def _write_log_entry(self, log_entry: dict):
        try:
            with open(self.log_file_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
        except Exception as e:
            # Silently fail to avoid disrupting the main application
            pass