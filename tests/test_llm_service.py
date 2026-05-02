import json
from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from pydantic import BaseModel

from app.schemas.recipe_generator import (
    GeneratedRecipe,
    GeneratedWeeklyPlan,
    MealEntry,
    NutritionInfo,
    RecipeIngredient,
    WeeklyPlanSummary,
    DayOfWeek,
    MealSlot,
    IngredientUnit,
)
from app.services.llm.llm_service import (
    BaseLLMService,
    JSONOutputService,
    JSONParseError,
    JSONValidationError,
    LLMConfig,
    LLMConnectionError,
    LLMResponse,
    LLMResponseError,
    LLMServiceError,
    OpenAICompatibleService,
    create_llm_service_from_env,
)


class TestLLMConfig:
    def test_default_config(self):
        config = LLMConfig(api_key="test-key")
        assert config.api_key == "test-key"
        assert config.model == "gpt-3.5-turbo"
        assert config.temperature == 0.7
        assert config.max_tokens == 4096
        assert config.timeout == 60
        assert config.max_retries == 3
        assert config.retry_delay == 1.0
    
    def test_custom_config(self):
        config = LLMConfig(
            api_key="custom-key",
            model="gpt-4",
            base_url="https://custom.api.com",
            temperature=0.5,
            max_tokens=8192,
            timeout=120,
            max_retries=5,
            retry_delay=2.0,
        )
        assert config.api_key == "custom-key"
        assert config.model == "gpt-4"
        assert config.base_url == "https://custom.api.com"
        assert config.temperature == 0.5
        assert config.max_tokens == 8192
        assert config.timeout == 120
        assert config.max_retries == 5
        assert config.retry_delay == 2.0


class TestLLMResponse:
    def test_response_creation(self):
        response = LLMResponse(
            content="Test response",
            model="gpt-3.5-turbo",
            usage={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            response_id="test-123",
        )
        assert response.content == "Test response"
        assert response.model == "gpt-3.5-turbo"
        assert response.usage == {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}
        assert response.response_id == "test-123"
    
    def test_response_minimal(self):
        response = LLMResponse(
            content="Test",
            model="gpt-3.5-turbo",
        )
        assert response.content == "Test"
        assert response.usage is None
        assert response.response_id == ""


class TestLLMServiceErrors:
    def test_base_error(self):
        with pytest.raises(LLMServiceError) as exc_info:
            raise LLMServiceError("Test error")
        assert "Test error" in str(exc_info.value)
    
    def test_connection_error(self):
        with pytest.raises(LLMConnectionError) as exc_info:
            raise LLMConnectionError("Connection failed")
        assert "Connection failed" in str(exc_info.value)
        assert issubclass(LLMConnectionError, LLMServiceError)
    
    def test_response_error(self):
        with pytest.raises(LLMResponseError) as exc_info:
            raise LLMResponseError("Invalid response")
        assert "Invalid response" in str(exc_info.value)
        assert issubclass(LLMResponseError, LLMServiceError)
    
    def test_json_parse_error(self):
        with pytest.raises(JSONParseError) as exc_info:
            raise JSONParseError("Parse failed", raw_content='{"invalid')
        assert "Parse failed" in str(exc_info.value)
        assert exc_info.value.raw_content == '{"invalid'
        assert issubclass(JSONParseError, LLMResponseError)
    
    def test_json_validation_error(self):
        errors = [{"loc": ["field"], "msg": "error", "type": "value_error"}]
        with pytest.raises(JSONValidationError) as exc_info:
            raise JSONValidationError("Validation failed", validation_errors=errors)
        assert "Validation failed" in str(exc_info.value)
        assert exc_info.value.validation_errors == errors
        assert issubclass(JSONValidationError, LLMResponseError)


class TestBaseLLMService:
    def test_abstract_class_cannot_be_instantiated(self):
        with pytest.raises(TypeError):
            BaseLLMService()


class TestOpenAICompatibleService:
    @pytest.fixture
    def service(self):
        config = LLMConfig(api_key="test-key", max_retries=1)
        return OpenAICompatibleService(config)
    
    def test_service_creation(self, service):
        assert service is not None
        assert service.config.api_key == "test-key"
    
    @pytest.mark.asyncio
    async def test_build_headers(self, service):
        headers = await service._build_headers()
        assert headers["Content-Type"] == "application/json"
        assert headers["Authorization"] == "Bearer test-key"
    
    @pytest.mark.asyncio
    async def test_build_request_body(self, service):
        messages = [{"role": "user", "content": "Hello"}]
        body = await service._build_request_body(messages)
        
        assert body["model"] == "gpt-3.5-turbo"
        assert body["messages"] == messages
        assert body["temperature"] == 0.7
        assert body["max_tokens"] == 4096
    
    @pytest.mark.asyncio
    async def test_build_request_body_with_kwargs(self, service):
        messages = [{"role": "user", "content": "Hello"}]
        body = await service._build_request_body(
            messages,
            model="gpt-4",
            temperature=0.5,
            max_tokens=2000,
            response_format={"type": "json_object"},
        )
        
        assert body["model"] == "gpt-4"
        assert body["temperature"] == 0.5
        assert body["max_tokens"] == 2000
        assert body["response_format"] == {"type": "json_object"}
    
    @pytest.mark.asyncio
    async def test_parse_response_success(self, service):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "chatcmpl-123",
            "model": "gpt-3.5-turbo",
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Hello! How can I help you?"
                    }
                }
            ]
        }
        
        result = await service._parse_response(mock_response)
        
        assert result.content == "Hello! How can I help you?"
        assert result.model == "gpt-3.5-turbo"
        assert result.usage == {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}
        assert result.response_id == "chatcmpl-123"
    
    @pytest.mark.asyncio
    async def test_parse_response_error_in_json(self, service):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "error": {
                "message": "Invalid API key",
                "type": "invalid_request_error"
            }
        }
        
        with pytest.raises(LLMResponseError) as exc_info:
            await service._parse_response(mock_response)
        
        assert "Invalid API key" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_parse_response_no_choices(self, service):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "chatcmpl-123",
            "model": "gpt-3.5-turbo",
            "choices": []
        }
        
        with pytest.raises(LLMResponseError) as exc_info:
            await service._parse_response(mock_response)
        
        assert "No choices" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_parse_response_invalid_structure(self, service):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "chatcmpl-123",
            "model": "gpt-3.5-turbo",
            "choices": [
                {"wrong_key": "value"}
            ]
        }
        
        with pytest.raises(LLMResponseError):
            await service._parse_response(mock_response)


class TestJSONOutputService:
    @pytest.fixture
    def mock_llm_service(self):
        mock = AsyncMock(spec=BaseLLMService)
        return mock
    
    @pytest.fixture
    def json_service(self, mock_llm_service):
        return JSONOutputService(llm_service=mock_llm_service, max_parse_retries=1)
    
    def test_extract_json_from_text_with_json(self, json_service):
        text = "Here is some text before ```json\n{\"key\": \"value\"}\n``` and after"
        result = json_service._extract_json_from_text(text)
        assert result == '{"key": "value"}'
    
    def test_extract_json_from_text_pure_json(self, json_service):
        text = '{"key": "value", "nested": {"inner": 123}}'
        result = json_service._extract_json_from_text(text)
        assert result == text
    
    def test_extract_json_from_text_with_array(self, json_service):
        text = 'Some text [1, 2, 3] more text'
        result = json_service._extract_json_from_text(text)
        assert result == '[1, 2, 3]'
    
    def test_extract_json_from_text_no_json(self, json_service):
        text = "Just some plain text"
        result = json_service._extract_json_from_text(text)
        assert result == "Just some plain text"
    
    def test_parse_json_success(self, json_service):
        content = '{"name": "Test", "value": 123}'
        result = json_service._parse_json(content)
        assert result == {"name": "Test", "value": 123}
    
    def test_parse_json_failure(self, json_service):
        content = '{"invalid": json'
        with pytest.raises(JSONParseError) as exc_info:
            json_service._parse_json(content)
        assert "Failed to parse JSON" in str(exc_info.value)
        assert exc_info.value.raw_content == content
    
    def test_validate_json_success(self, json_service):
        class TestModel(BaseModel):
            name: str
            value: int
        
        data = {"name": "Test", "value": 123}
        result = json_service._validate_json(data, TestModel)
        
        assert isinstance(result, TestModel)
        assert result.name == "Test"
        assert result.value == 123
    
    def test_validate_json_failure(self, json_service):
        class TestModel(BaseModel):
            name: str
            value: int
        
        data = {"name": "Test", "value": "not an int"}
        with pytest.raises(JSONValidationError) as exc_info:
            json_service._validate_json(data, TestModel)
        
        assert "JSON validation failed" in str(exc_info.value)
        assert len(exc_info.value.validation_errors) > 0
    
    @pytest.mark.asyncio
    async def test_generate_json_success(self, json_service, mock_llm_service):
        class TestModel(BaseModel):
            name: str
            value: int
        
        mock_llm_service.generate.return_value = LLMResponse(
            content='{"name": "Test", "value": 123}',
            model="gpt-3.5-turbo",
        )
        
        result = await json_service.generate_json(
            prompt="Test prompt",
            model_class=TestModel,
        )
        
        assert isinstance(result, TestModel)
        assert result.name == "Test"
        assert result.value == 123
    
    @pytest.mark.asyncio
    async def test_generate_json_with_markdown(self, json_service, mock_llm_service):
        class TestModel(BaseModel):
            name: str
            value: int
        
        mock_llm_service.generate.return_value = LLMResponse(
            content='```json\n{"name": "Test", "value": 123}\n```',
            model="gpt-3.5-turbo",
        )
        
        result = await json_service.generate_json(
            prompt="Test prompt",
            model_class=TestModel,
        )
        
        assert result.name == "Test"
        assert result.value == 123
    
    @pytest.mark.asyncio
    async def test_generate_json_parse_error_then_success(self, json_service, mock_llm_service):
        class TestModel(BaseModel):
            name: str
            value: int
        
        mock_llm_service.generate.side_effect = [
            LLMResponse(
                content='{"invalid": json',
                model="gpt-3.5-turbo",
            ),
            LLMResponse(
                content='{"name": "Test", "value": 123}',
                model="gpt-3.5-turbo",
            ),
        ]
        
        result = await json_service.generate_json(
            prompt="Test prompt",
            model_class=TestModel,
        )
        
        assert result.name == "Test"
        assert result.value == 123
        assert mock_llm_service.generate.call_count == 2
    
    @pytest.mark.asyncio
    async def test_generate_json_validation_error_then_success(self, json_service, mock_llm_service):
        class TestModel(BaseModel):
            name: str
            value: int
        
        mock_llm_service.generate.side_effect = [
            LLMResponse(
                content='{"name": "Test", "value": "not int"}',
                model="gpt-3.5-turbo",
            ),
            LLMResponse(
                content='{"name": "Test", "value": 123}',
                model="gpt-3.5-turbo",
            ),
        ]
        
        result = await json_service.generate_json(
            prompt="Test prompt",
            model_class=TestModel,
        )
        
        assert result.value == 123
        assert mock_llm_service.generate.call_count == 2
    
    @pytest.mark.asyncio
    async def test_generate_json_all_attempts_fail(self, json_service, mock_llm_service):
        class TestModel(BaseModel):
            name: str
            value: int
        
        mock_llm_service.generate.return_value = LLMResponse(
            content='{"invalid": json',
            model="gpt-3.5-turbo",
        )
        
        with pytest.raises(JSONParseError):
            await json_service.generate_json(
                prompt="Test prompt",
                model_class=TestModel,
            )
        
        assert mock_llm_service.generate.call_count == 2


class TestCreateLLMServiceFromEnv:
    @patch.dict("os.environ", {"LLM_API_KEY": "env-test-key"})
    def test_create_from_env_with_api_key(self):
        service = create_llm_service_from_env()
        assert isinstance(service, OpenAICompatibleService)
        assert service.config.api_key == "env-test-key"
    
    @patch.dict("os.environ", {}, clear=True)
    def test_create_from_env_without_api_key(self):
        with pytest.raises(ValueError) as exc_info:
            create_llm_service_from_env()
        assert "LLM_API_KEY" in str(exc_info.value)
    
    @patch.dict("os.environ", {
        "LLM_API_KEY": "custom-key",
        "LLM_MODEL": "gpt-4",
        "LLM_BASE_URL": "https://custom.api.com",
        "LLM_TEMPERATURE": "0.5",
        "LLM_MAX_TOKENS": "8192",
        "LLM_TIMEOUT": "120",
        "LLM_MAX_RETRIES": "5",
        "LLM_RETRY_DELAY": "2.0",
    })
    def test_create_from_env_with_custom_config(self):
        service = create_llm_service_from_env()
        assert service.config.api_key == "custom-key"
        assert service.config.model == "gpt-4"
        assert service.config.base_url == "https://custom.api.com"
        assert service.config.temperature == 0.5
        assert service.config.max_tokens == 8192
        assert service.config.timeout == 120
        assert service.config.max_retries == 5
        assert service.config.retry_delay == 2.0


class TestCompleteLLMWorkflow:
    @pytest.fixture
    def sample_recipe_json(self):
        def create_recipe(title):
            return {
                "id": str(uuid4()),
                "title": title,
                "description": "Test recipe",
                "prep_time_minutes": 10,
                "cook_time_minutes": 15,
                "servings": 2,
                "difficulty": "easy",
                "tags": ["test"],
                "ingredients": [
                    {"name": "Ingredient 1", "quantity": 100, "unit": "g"},
                    {"name": "Ingredient 2", "quantity": 2, "unit": "piece"},
                ],
                "steps": ["Step 1", "Step 2", "Step 3"],
                "nutrition_info": {
                    "calories": 350,
                    "protein_g": 20.0,
                    "carbs_g": 30.0,
                    "fat_g": 15.0,
                },
            }
        
        meals = []
        for day in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]:
            for slot in ["breakfast", "lunch", "dinner"]:
                meals.append({
                    "day": day,
                    "slot": slot,
                    "recipe": create_recipe(f"{day} {slot} recipe"),
                })
        
        return {
            "week_start_date": "2024-05-01",
            "meals": meals,
            "summary": {
                "total_calories_weekly": 14700,
                "average_calories_daily": 2100,
                "dietary_compliance": True,
                "ingredient_utilization": 0.85,
                "variety_score": 0.9,
            },
        }
    
    @pytest.mark.asyncio
    async def test_complete_recipe_generation_workflow(self, sample_recipe_json):
        mock_llm_service = AsyncMock(spec=BaseLLMService)
        mock_llm_service.generate.return_value = LLMResponse(
            content=json.dumps(sample_recipe_json),
            model="gpt-3.5-turbo",
        )
        
        json_service = JSONOutputService(llm_service=mock_llm_service, max_parse_retries=1)
        
        result = await json_service.generate_json(
            prompt="Generate a weekly meal plan",
            model_class=GeneratedWeeklyPlan,
        )
        
        assert isinstance(result, GeneratedWeeklyPlan)
        assert result.week_start_date == date(2024, 5, 1)
        assert len(result.meals) == 21
        assert result.summary.total_calories_weekly == 14700
        assert result.summary.dietary_compliance == True
    
    @pytest.mark.asyncio
    async def test_workflow_with_markdown_response(self, sample_recipe_json):
        mock_llm_service = AsyncMock(spec=BaseLLMService)
        
        markdown_response = f"```json\n{json.dumps(sample_recipe_json)}\n```"
        mock_llm_service.generate.return_value = LLMResponse(
            content=markdown_response,
            model="gpt-3.5-turbo",
        )
        
        json_service = JSONOutputService(llm_service=mock_llm_service, max_parse_retries=1)
        
        result = await json_service.generate_json(
            prompt="Generate a weekly meal plan",
            model_class=GeneratedWeeklyPlan,
        )
        
        assert isinstance(result, GeneratedWeeklyPlan)
        assert len(result.meals) == 21
