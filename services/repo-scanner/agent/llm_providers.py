import os
import json
import logging
import time
from typing import Any, Dict, List, Tuple, Optional

logger = logging.getLogger("agentcloud.agent.llm_providers")

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List directory entries inside /workspace/repository. Returns a flat list of relative paths.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path inside the workspace to list. Defaults to '.'"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the content of a file inside the sandbox workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path to the file inside the workspace."},
                    "max_lines": {"type": "integer", "description": "Maximum number of lines to read. Default 500."}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for a regex pattern across files in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Regex pattern to search for."},
                    "file_pattern": {"type": "string", "description": "Glob file pattern to restrict search. Default '*'."}
                },
                "required": ["pattern"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a file inside the sandbox workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path of the file to write."},
                    "content": {"type": "string", "description": "Full content to write into the file."}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "modify_file",
            "description": "Replace the first occurrence of a target string with a replacement string in a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path to the file."},
                    "target": {"type": "string", "description": "Exact string to find and replace."},
                    "replacement": {"type": "string", "description": "String to replace the target with."}
                },
                "required": ["path", "target", "replacement"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "Delete a file from the sandbox workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path of the file to delete."}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Execute a shell command in the sandbox workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to execute."},
                    "timeout": {"type": "integer", "description": "Timeout in seconds. Default 60."}
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "git_diff",
            "description": "Return a unified diff of all changes made so far in the sandbox workspace.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_analyzer",
            "description": "Re-run the AgentCloud Deployment Readiness Analyzer. ALWAYS call this as your final action.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]

class FunctionCall:
    def __init__(self, id: str, name: str, args: dict):
        self.id = id
        self.name = name
        self.args = args

class ProviderAdapter:
    def send_message(self, user_prompt: str, system_prompt: str = "") -> List[FunctionCall]:
        raise NotImplementedError

    def send_tool_results(self, tool_results: List[Dict[str, Any]]) -> List[FunctionCall]:
        raise NotImplementedError

class GeminiProvider(ProviderAdapter):
    def __init__(self, api_key: str):
        from google import genai
        from google.genai import types as genai_types
        self.client = genai.Client(api_key=api_key)
        self.model_name = "gemini-2.5-flash"
        
        self.tools = []
        Schema = genai_types.Schema
        Type = genai_types.Type
        FunctionDeclaration = genai_types.FunctionDeclaration
        Tool = genai_types.Tool
        
        funcs = []
        for t in TOOLS_SCHEMA:
            f = t["function"]
            props = f.get("parameters", {}).get("properties", {})
            properties = {}
            for k, v in props.items():
                typ = Type.STRING if v.get("type") == "string" else Type.INTEGER
                properties[k] = Schema(type=typ, description=v.get("description", ""))
            
            funcs.append(FunctionDeclaration(
                name=f["name"],
                description=f["description"],
                parameters=Schema(type=Type.OBJECT, properties=properties) if properties else Schema(type=Type.OBJECT, properties={})
            ))
            
        self.tools = [Tool(function_declarations=funcs)]
        self.chat = None
        
    def _execute_with_retry(self, action):
        max_retries = 5
        for attempt in range(max_retries):
            try:
                return action()
            except Exception as e:
                error_str = str(e)
                if any(code in error_str for code in ["429", "500", "502", "503", "504"]):
                    if attempt == max_retries - 1:
                        raise e
                    sleep_time = 2 ** (attempt + 1)
                    logger.warning("Gemini Transient API error (%s). Retrying in %ds...", e, sleep_time)
                    time.sleep(sleep_time)
                else:
                    raise e
                    
    def send_message(self, user_prompt: str, system_prompt: str = "") -> List[FunctionCall]:
        from google.genai import types as genai_types
        self.chat = self.client.chats.create(
            model=self.model_name,
            config=genai_types.GenerateContentConfig(
                system_instruction=system_prompt,
                tools=self.tools,
            )
        )
        response = self._execute_with_retry(lambda: self.chat.send_message(user_prompt))
        return self._parse_response(response)
        
    def send_tool_results(self, tool_results: List[Dict[str, Any]]) -> List[FunctionCall]:
        from google.genai import types as genai_types
        parts = []
        for tr in tool_results:
            parts.append(genai_types.Part.from_function_response(
                name=tr["name"],
                response={"result": tr["result"]}
            ))
        response = self._execute_with_retry(lambda: self.chat.send_message(parts))
        return self._parse_response(response)
        
    def _parse_response(self, response) -> List[FunctionCall]:
        calls = []
        if response.function_calls:
            for i, fc in enumerate(response.function_calls):
                calls.append(FunctionCall(id=str(i), name=fc.name, args=dict(fc.args) if fc.args else {}))
        return calls

class OpenAIProvider(ProviderAdapter):
    def __init__(self, api_key: str, base_url: str = None, model_name: str = "gpt-4o"):
        from openai import OpenAI
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model_name = model_name
        self.messages = []
        
    def _execute_with_retry(self, action):
        max_retries = 5
        for attempt in range(max_retries):
            try:
                return action()
            except Exception as e:
                error_str = str(e)
                if any(code in error_str for code in ["429", "500", "502", "503", "504"]):
                    if attempt == max_retries - 1:
                        raise e
                    sleep_time = 2 ** (attempt + 1)
                    logger.warning("OpenAI/Groq Transient API error (%s). Retrying in %ds...", e, sleep_time)
                    time.sleep(sleep_time)
                else:
                    raise e

    def send_message(self, user_prompt: str, system_prompt: str = "") -> List[FunctionCall]:
        self.messages = []
        if system_prompt:
            self.messages.append({"role": "system", "content": system_prompt})
        self.messages.append({"role": "user", "content": user_prompt})
        
        response = self._execute_with_retry(lambda: self.client.chat.completions.create(
            model=self.model_name,
            messages=self.messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto"
        ))
        
        msg = response.choices[0].message
        self.messages.append(msg)
        return self._parse_response(msg)
        
    def send_tool_results(self, tool_results: List[Dict[str, Any]]) -> List[FunctionCall]:
        for tr in tool_results:
            self.messages.append({
                "role": "tool",
                "tool_call_id": tr["id"],
                "content": str(tr["result"])
            })
            
        response = self._execute_with_retry(lambda: self.client.chat.completions.create(
            model=self.model_name,
            messages=self.messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto"
        ))
        
        msg = response.choices[0].message
        self.messages.append(msg)
        return self._parse_response(msg)
        
    def _parse_response(self, msg) -> List[FunctionCall]:
        calls = []
        if msg.tool_calls:
            for tc in msg.tool_calls:
                args = {}
                if tc.function.arguments:
                    try:
                        args = json.loads(tc.function.arguments)
                    except json.JSONDecodeError:
                        args = {}
                calls.append(FunctionCall(id=tc.id, name=tc.function.name, args=args))
        return calls

def get_provider() -> Optional[ProviderAdapter]:
    if os.getenv("OPENAI_API_KEY"):
        logger.info("Using OpenAI Provider")
        return OpenAIProvider(
            api_key=os.getenv("OPENAI_API_KEY"),
            model_name="gpt-4o"
        )
    elif os.getenv("GROQ_API_KEY"):
        logger.info("Using Groq Provider")
        return OpenAIProvider(
            api_key=os.getenv("GROQ_API_KEY"),
            base_url="https://api.groq.com/openai/v1",
            model_name="qwen/qwen3.8-27b"
        )
    elif os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        logger.info("Using Gemini Provider")
        return GeminiProvider(api_key=api_key)
    
    return None
