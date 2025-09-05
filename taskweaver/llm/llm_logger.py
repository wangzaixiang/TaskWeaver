import json
import os
import yaml
from datetime import datetime
from typing import List, Optional, Any
from taskweaver.llm.util import ChatMessageType


class LLMLogger:
    # Class-level chat counter shared across all instances
    _chat_counter = 0
    
    def __init__(self, log_file_path: str = "project/logs/llm_logs.yml"):
        self.log_file_path = log_file_path
        self.current_chat_id = None
        self._ensure_log_directory()
    
    def _ensure_log_directory(self):
        log_dir = os.path.dirname(self.log_file_path)
        os.makedirs(log_dir, exist_ok=True)
    
    def start_new_chat(self) -> int:
        """Start a new chat session and return the chat ID"""
        LLMLogger._chat_counter += 1
        self.current_chat_id = LLMLogger._chat_counter
        return self.current_chat_id
    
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
        chat_id: Optional[int] = None,
        **kwargs: Any,
    ):
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "chat_id": chat_id,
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
        chat_id: Optional[int] = None,
    ):
        # Use provided chat_id or current one
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "chat_id": chat_id,
            "type": "response",
            "model": model,
            "llm_alias": llm_alias,
            "response": response
        }
        
        self._write_log_entry(log_entry)
    
    def _process_json_strings(self, obj):
        """Recursively process the object to expand JSON strings into structured data"""
        if isinstance(obj, dict):
            return {k: self._process_json_strings(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._process_json_strings(item) for item in obj]
        elif isinstance(obj, str):
            # Try to parse as JSON if it looks like JSON
            if obj.strip().startswith(('{', '[')) and obj.strip().endswith(('}', ']')):
                try:
                    parsed = json.loads(obj)
                    return self._process_json_strings(parsed)
                except (json.JSONDecodeError, ValueError):
                    # If parsing fails, return original string
                    return obj
            return obj
        else:
            return obj
    
    def _write_log_entry(self, log_entry: dict):
        try:
            # Process JSON strings in the log entry
            processed_entry = self._process_json_strings(log_entry)
            
            # Configure YAML dumper for better formatting
            class CustomYAMLDumper(yaml.SafeDumper):
                def _preprocess_for_literal_scalar(self, text):
                    """Preprocess text to make it suitable for literal block scalar output"""
                    # Remove trailing spaces from each line to satisfy allow_block requirement
                    lines = text.split('\n')
                    cleaned_lines = [line.rstrip() for line in lines]
                    
                    # Remove trailing empty lines to avoid trailing_break issue
                    while cleaned_lines and cleaned_lines[-1] == '':
                        cleaned_lines.pop()
                    
                    return '\n'.join(cleaned_lines)
                
                def represent_str(self, data):
                    # Use literal block scalar for multi-line strings
                    if '\n' in data or len(data) > 80:
                        # Preprocess to ensure compatibility with literal scalar requirements
                        cleaned_data = self._preprocess_for_literal_scalar(data)
                        return self.represent_scalar('tag:yaml.org,2002:str', cleaned_data, style='|')
                    # For single line strings, don't quote unless necessary
                    if data == '' or any(c in data for c in ':[]{},#@`|>*&!%"\''):
                        return self.represent_scalar('tag:yaml.org,2002:str', data, style='"')
                    return self.represent_scalar('tag:yaml.org,2002:str', data)
                
                def represent_none(self, data):
                    return self.represent_scalar('tag:yaml.org,2002:null', 'null')
            
            # Add representers
            CustomYAMLDumper.add_representer(str, CustomYAMLDumper.represent_str)
            CustomYAMLDumper.add_representer(type(None), CustomYAMLDumper.represent_none)
            
            with open(self.log_file_path, "a", encoding="utf-8") as f:
                # Write separator for readability between entries
                f.write("---\n")
                yaml.dump(processed_entry, f, 
                         Dumper=CustomYAMLDumper,
                         default_flow_style=False, 
                         allow_unicode=True,
                         indent=2,
                         width=120,
                         sort_keys=False)
        except Exception as e:
            # Silently fail to avoid disrupting the main application
            pass