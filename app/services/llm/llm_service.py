import json
import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Type, TypeVar
from uuid import uuid4

import httpx
from pydantic import BaseModel, ValidationError


T = TypeVar('T', bound=BaseModel)


@dataclass
class LLMConfig:
    """
    大模型配置类
    """
    api_key: str
    model: str = "gpt-3.5-turbo"
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout: int = 60
    max_retries: int = 3
    retry_delay: float = 1.0


@dataclass
class LLMResponse:
    """
    大模型响应封装类
    """
    content: str
    model: str
    usage: Optional[Dict[str, int]] = None
    response_id: str = ""


class LLMServiceError(Exception):
    """
    大模型服务异常基类
    """
    pass


class LLMConnectionError(LLMServiceError):
    """
    大模型连接异常
    """
    pass


class LLMResponseError(LLMServiceError):
    """
    大模型响应异常
    """
    pass


class JSONParseError(LLMResponseError):
    """
    JSON解析异常
    """
    def __init__(self, message: str, raw_content: str):
        super().__init__(message)
        self.raw_content = raw_content


class JSONValidationError(LLMResponseError):
    """
    JSON验证异常
    """
    def __init__(self, message: str, validation_errors: List[Dict[str, Any]]):
        super().__init__(message)
        self.validation_errors = validation_errors


class BaseLLMService(ABC):
    """
    大模型服务抽象基类
    """
    
    @abstractmethod
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """
        执行聊天补全
        
        参数:
            messages: 对话消息列表
            system_prompt: 系统提示词
            **kwargs: 额外参数
        
        返回:
            LLMResponse对象
        """
        pass
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """
        生成文本
        
        参数:
            prompt: 用户提示词
            system_prompt: 系统提示词
            **kwargs: 额外参数
        
        返回:
            LLMResponse对象
        """
        pass


class OpenAICompatibleService(BaseLLMService):
    """
    OpenAI兼容的大模型服务实现
    """
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self._client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """
        获取HTTP客户端
        """
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self.config.timeout,
                follow_redirects=True
            )
        return self._client
    
    async def _build_headers(self) -> Dict[str, str]:
        """
        构建请求头
        """
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}"
        }
    
    async def _build_request_body(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> Dict[str, Any]:
        """
        构建请求体
        """
        body = {
            "model": kwargs.get("model", self.config.model),
            "messages": messages,
            "temperature": kwargs.get("temperature", self.config.temperature),
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
        }
        
        if "response_format" in kwargs:
            body["response_format"] = kwargs["response_format"]
        
        return body
    
    async def _parse_response(self, response: httpx.Response) -> LLMResponse:
        """
        解析API响应
        """
        try:
            data = response.json()
        except json.JSONDecodeError as e:
            raise LLMResponseError(f"Failed to parse JSON response: {e}")
        
        if "error" in data:
            error_msg = data["error"].get("message", "Unknown error")
            raise LLMResponseError(f"API error: {error_msg}")
        
        if "choices" not in data or len(data["choices"]) == 0:
            raise LLMResponseError("No choices in response")
        
        choice = data["choices"][0]
        if "message" not in choice or "content" not in choice["message"]:
            raise LLMResponseError("Invalid response structure")
        
        content = choice["message"]["content"]
        model = data.get("model", self.config.model)
        usage = data.get("usage")
        response_id = data.get("id", str(uuid4()))
        
        return LLMResponse(
            content=content,
            model=model,
            usage=usage,
            response_id=response_id
        )
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """
        执行聊天补全，带重试机制
        """
        client = await self._get_client()
        base_url = self.config.base_url or "https://api.openai.com/v1"
        url = f"{base_url}/chat/completions"
        
        if system_prompt:
            messages = [{"role": "system", "content": system_prompt}] + messages
        
        body = await self._build_request_body(messages, **kwargs)
        headers = await self._build_headers()
        
        last_exception: Optional[Exception] = None
        
        for attempt in range(self.config.max_retries):
            try:
                response = await client.post(
                    url,
                    headers=headers,
                    json=body
                )
                
                if response.status_code == 429:
                    retry_after = int(response.headers.get("retry-after", 5))
                    if attempt < self.config.max_retries - 1:
                        time.sleep(retry_after)
                        continue
                
                response.raise_for_status()
                return await self._parse_response(response)
            
            except httpx.HTTPStatusError as e:
                last_exception = e
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))
                else:
                    raise LLMResponseError(f"HTTP error after retries: {e}")
            
            except httpx.RequestError as e:
                last_exception = e
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))
                else:
                    raise LLMConnectionError(f"Connection error after retries: {e}")
            
            except LLMServiceError:
                raise
            
            except Exception as e:
                last_exception = e
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))
                else:
                    raise LLMServiceError(f"Unexpected error: {e}")
        
        raise LLMServiceError(f"Max retries exceeded. Last error: {last_exception}")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """
        生成文本
        """
        messages = [{"role": "user", "content": prompt}]
        return await self.chat_completion(messages, system_prompt, **kwargs)
    
    async def close(self):
        """
        关闭客户端连接
        """
        if self._client and not self._client.is_closed:
            await self._client.aclose()


class JSONOutputService:
    """
    JSON输出服务，负责强制大模型返回JSON格式并进行解析验证
    """
    
    def __init__(
        self,
        llm_service: BaseLLMService,
        max_parse_retries: int = 2
    ):
        self.llm_service = llm_service
        self.max_parse_retries = max_parse_retries
    
    def _extract_json_from_text(self, text: str) -> str:
        """
        从文本中提取JSON内容
        处理大模型可能返回的Markdown格式或包含额外文本的情况
        """
        text = text.strip()
        
        json_start = text.find('{')
        json_end = text.rfind('}')
        
        if json_start != -1 and json_end != -1 and json_end > json_start:
            return text[json_start:json_end + 1]
        
        json_start = text.find('[')
        json_end = text.rfind(']')
        if json_start != -1 and json_end != -1 and json_end > json_start:
            return text[json_start:json_end + 1]
        
        return text
    
    def _parse_json(self, content: str) -> Dict[str, Any]:
        """
        解析JSON字符串
        """
        extracted = self._extract_json_from_text(content)
        
        try:
            return json.loads(extracted)
        except json.JSONDecodeError as e:
            raise JSONParseError(
                f"Failed to parse JSON: {e}",
                raw_content=content
            )
    
    def _validate_json(
        self,
        data: Dict[str, Any],
        model_class: Type[T]
    ) -> T:
        """
        使用Pydantic模型验证JSON数据
        """
        try:
            return model_class(**data)
        except ValidationError as e:
            errors = []
            for error in e.errors():
                errors.append({
                    "loc": list(error.get("loc", [])),
                    "msg": error.get("msg", ""),
                    "type": error.get("type", "")
                })
            
            raise JSONValidationError(
                f"JSON validation failed with {len(errors)} errors",
                validation_errors=errors
            )
    
    async def generate_json(
        self,
        prompt: str,
        model_class: Type[T],
        system_prompt: Optional[str] = None,
        error_recovery_prompt: Optional[str] = None,
        **kwargs
    ) -> T:
        """
        生成并解析JSON格式的响应
        
        参数:
            prompt: 用户提示词
            model_class: Pydantic模型类，用于验证响应
            system_prompt: 系统提示词
            error_recovery_prompt: 错误恢复时使用的提示词
            **kwargs: 额外参数
        
        返回:
            验证后的Pydantic模型实例
        """
        last_exception: Optional[Exception] = None
        previous_response: Optional[str] = None
        
        for attempt in range(self.max_parse_retries + 1):
            try:
                if attempt > 0 and error_recovery_prompt:
                    recovery_prompt = error_recovery_prompt
                    if previous_response:
                        recovery_prompt = recovery_prompt.replace(
                            "{previous_response}",
                            previous_response[:1000]
                        )
                    response = await self.llm_service.generate(
                        prompt=recovery_prompt,
                        system_prompt=system_prompt,
                        **kwargs
                    )
                else:
                    response = await self.llm_service.generate(
                        prompt=prompt,
                        system_prompt=system_prompt,
                        **kwargs
                    )
                
                previous_response = response.content
                
                json_data = self._parse_json(response.content)
                validated = self._validate_json(json_data, model_class)
                
                return validated
            
            except JSONParseError as e:
                last_exception = e
                if attempt >= self.max_parse_retries:
                    raise
            
            except JSONValidationError as e:
                last_exception = e
                if attempt >= self.max_parse_retries:
                    raise
            
            except LLMServiceError as e:
                raise
        
        raise last_exception or LLMServiceError("Unexpected error in JSON generation")


def create_llm_service_from_env() -> BaseLLMService:
    """
    从环境变量创建LLM服务实例
    """
    api_key = os.getenv("LLM_API_KEY", "")
    if not api_key:
        raise ValueError("LLM_API_KEY environment variable is required")
    
    config = LLMConfig(
        api_key=api_key,
        model=os.getenv("LLM_MODEL", "gpt-3.5-turbo"),
        base_url=os.getenv("LLM_BASE_URL"),
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
        max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4096")),
        timeout=int(os.getenv("LLM_TIMEOUT", "60")),
        max_retries=int(os.getenv("LLM_MAX_RETRIES", "3")),
        retry_delay=float(os.getenv("LLM_RETRY_DELAY", "1.0"))
    )
    
    return OpenAICompatibleService(config)
