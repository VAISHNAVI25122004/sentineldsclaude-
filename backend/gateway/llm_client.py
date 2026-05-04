import time
import requests
from enum import Enum
from typing import Optional
from pydantic import BaseModel

class LLMProvider(str, Enum):
    OPENAI = "openai"
    MOCK = "mock"
    OLLAMA = "ollama"

class LLMResponse(BaseModel):
    content: str
    model_used: str
    provider: str
    tokens_used: int = 0
    response_time_ms: float
    success: bool
    error_message: str = ""

class LLMClient:
    def __init__(self, provider: LLMProvider,
                 api_key: Optional[str] = None,
                 model: Optional[str] = None):
        self.provider = provider
        self.api_key = api_key
        self.model = model or self._default_model()

    def complete(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        start_time = time.time()
        try:
            if self.provider == LLMProvider.MOCK:
                res = self._mock_complete(prompt)
            elif self.provider == LLMProvider.OPENAI:
                res = self._openai_complete(prompt, system_prompt)
            elif self.provider == LLMProvider.OLLAMA:
                res = self._ollama_complete(prompt, system_prompt)
            else:
                raise ValueError(f"Unsupported provider: {self.provider}")
            
            res.response_time_ms = (time.time() - start_time) * 1000
            return res
        except Exception as e:
            return LLMResponse(
                content="",
                model_used=self.model,
                provider=self.provider.value,
                response_time_ms=(time.time() - start_time) * 1000,
                success=False,
                error_message=str(e)
            )

    def _mock_complete(self, prompt: str) -> LLMResponse:
        # Simulate delay
        time.sleep(0.3) # 300ms
        
        content = f"Based on your request: '{prompt[:30]}...', I can help with that. [This is a mock response for testing purposes]"
        
        return LLMResponse(
            content=content,
            model_used="mock-model",
            provider="mock",
            response_time_ms=0, # set in complete()
            success=True
        )

    def _openai_complete(self, prompt: str, system_prompt: Optional[str]) -> LLMResponse:
        import openai
        client = openai.OpenAI(api_key=self.api_key)
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = client.chat.completions.create(
            model=self.model,
            messages=messages
        )
        
        return LLMResponse(
            content=response.choices[0].message.content,
            model_used=self.model,
            provider="openai",
            tokens_used=response.usage.total_tokens,
            response_time_ms=0,
            success=True
        )

    def _ollama_complete(self, prompt: str, system_prompt: Optional[str]) -> LLMResponse:
        url = "http://localhost:11434/api/generate"
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        
        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False
        }
        
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        return LLMResponse(
            content=data.get("response", ""),
            model_used=self.model,
            provider="ollama",
            response_time_ms=0,
            success=True
        )

    def _default_model(self) -> str:
        if self.provider == LLMProvider.OPENAI:
            return "gpt-3.5-turbo"
        elif self.provider == LLMProvider.OLLAMA:
            return "llama2"
        return "mock"
