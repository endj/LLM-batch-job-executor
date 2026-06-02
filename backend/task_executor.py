import re
import json
from typing import Union, Optional
from dataclasses import dataclass
from jsonschema import validate
from llm import send_prompt, LLMRequest, LLMError, GenerateResponse

@dataclass
class DataSuccess:
    response: str
    data: Union[dict, None]

@dataclass
class DataFailure:
    error: str
    response: Optional[str]
    exception: Union[Exception, None] = None

def strip_thinking(raw_text: str) -> str:
    """Remove any <think>...</think> blocks from the input text. For thinking models"""
    return re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()

def generate_data(schema: dict, request: LLMRequest) -> Union[DataSuccess, DataFailure]:
    result = send_prompt(LLMRequest(
        prompt=request.prompt,
        request_id=request.request_id,
        model=request.model,
    ))

    if isinstance(result, LLMError):
        return DataFailure(error=str(result.error), response=None)

    elif isinstance(result, GenerateResponse):
        cleaned_response = strip_thinking(result.response)
        try:
            parsed_json = json.loads(cleaned_response)
            validate(parsed_json, schema)
            return DataSuccess(response=cleaned_response,
                               data=parsed_json)
        except Exception as e:
            return DataFailure(response=cleaned_response,
                               error="Failed to parse/validate response",
                               exception=e)
