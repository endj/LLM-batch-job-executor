import json
from dataclasses import dataclass
from typing import *
import requests

OLLAMA_API_URL = "http://localhost:11434/api/generate"

@dataclass
class GenerateResponse:
    model: str
    created_at: str
    response: str
    done: bool
    context: Optional[int] = None
    done_reason: Optional[str] = None
    total_duration: Optional[int] = None
    load_duration: Optional[int] = None
    prompt_eval_count: Optional[int] = None
    prompt_eval_duration: Optional[int] = None
    eval_count: Optional[int] = None
    eval_duration: Optional[int] = None

@dataclass(frozen=True)
class LLMRequest:
    prompt: str
    request_id: str
    model: Optional[str] = "qwen3:8b"

@dataclass(frozen=True)
class LLMError:
    error: Exception

def send_prompt(request: LLMRequest, timeout=240) -> Union[LLMError, GenerateResponse]:
    response = None
    try:
        headers = {"Content-Type": "application/json"}
        payload = {
            "model": request.model,
            "prompt": request.prompt,
            "stream": False
        }
        print("Sending request: [" + json.dumps(payload)+ "]")
        response = requests.post(OLLAMA_API_URL, headers=headers, json=payload, timeout=timeout)
        response.raise_for_status()
        result = response.json()
        print("Got response \n", json.dumps(result, indent=4))
        return GenerateResponse(**result)
    except Exception as e:
        if response is not None:
            print(response.status_code)
            print(response.headers)
            print(response.text)
        return LLMError(e)

