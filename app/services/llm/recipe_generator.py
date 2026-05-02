from datetime import date
from typing import List, Optional
from uuid import UUID

from app.schemas.health_profile import UserHealthProfile, Allergen
from app.schemas.ingredients import IngredientTag
from app.schemas.recipe_generator import GeneratedWeeklyPlan
from app.services.llm.prompt_engine import PromptEngine
from app.services.llm.llm_service import (
    BaseLLMService,
    JSONOutputService,
    JSONParseError,
    JSONValidationError,
    LLMServiceError
)


class RecipeGenerator:
    """
    菜谱生成器服务，负责根据用户数据生成一周的详细菜谱计划
    """
    
    def __init__(
        self,
        llm_service: BaseLLMService,
        prompt_engine: Optional[PromptEngine] = None,
        max_generation_retries: int = 2
    ):
        self.llm_service = llm_service
        self.prompt_engine = prompt_engine or PromptEngine()
        self.json_service = JSONOutputService(
            llm_service=llm_service,
            max_parse_retries=max_generation_retries
        )
    
    async def generate_weekly_plan(
        self,
        user_id: UUID,
        health_profile: Optional[UserHealthProfile],
        allergens: List[Allergen],
        ingredients: List[IngredientTag],
        week_start_date: Optional[date] = None,
        additional_constraints: Optional[str] = None
    ) -> GeneratedWeeklyPlan:
        """
        生成一周的菜谱计划
        
        参数:
            user_id: 用户ID
            health_profile: 用户健康档案
            allergens: 用户过敏源列表
            ingredients: 可用食材库存
            week_start_date: 一周开始日期
            additional_constraints: 额外约束条件
        
        返回:
            GeneratedWeeklyPlan对象
        """
        if week_start_date is None:
            week_start_date = date.today()
        
        prompt = self.prompt_engine.generate_recipe_generation_prompt(
            user_id=user_id,
            health_profile=health_profile,
            allergens=allergens,
            ingredients=ingredients,
            week_start_date=week_start_date,
            additional_constraints=additional_constraints
        )
        
        system_prompt = "你是一位专业的营养师和厨师。请严格按照要求返回JSON格式的数据，不要有任何额外的文本。"
        
        error_recovery_base = """
你的上一次响应格式不正确，无法解析为有效的JSON。请重新生成正确的JSON响应。

要求：
1. 严格按照原始提示词中的JSON格式返回数据
2. 确保所有引号、括号和逗号都正确
3. 不要返回任何Markdown格式（如```json ... ```）
4. 只返回纯JSON字符串

原始提示词的关键要求：
- 必须包含21餐（7天 × 3餐）
- 每一天必须有早餐、午餐和晚餐
- 每个菜谱必须包含完整的食材、步骤和营养信息

请重新生成：
"""
        
        try:
            plan = await self.json_service.generate_json(
                prompt=prompt,
                model_class=GeneratedWeeklyPlan,
                system_prompt=system_prompt,
                error_recovery_prompt=error_recovery_base
            )
            
            return plan
        
        except JSONParseError as e:
            raise RecipeGenerationError(
                f"Failed to parse JSON response: {e}",
                raw_response=e.raw_content
            )
        
        except JSONValidationError as e:
            error_details = "\n".join([
                f"- {err['loc']}: {err['msg']}"
                for err in e.validation_errors
            ])
            raise RecipeGenerationError(
                f"JSON validation failed:\n{error_details}"
            )
        
        except LLMServiceError as e:
            raise RecipeGenerationError(f"LLM service error: {e}")
        
        except Exception as e:
            raise RecipeGenerationError(f"Unexpected error: {e}")
    
    async def regenerate_meal(
        self,
        original_plan: GeneratedWeeklyPlan,
        day: str,
        slot: str,
        user_id: UUID,
        health_profile: Optional[UserHealthProfile],
        allergens: List[Allergen],
        ingredients: List[IngredientTag],
        reason: Optional[str] = None
    ) -> GeneratedWeeklyPlan:
        """
        重新生成指定餐食
        
        参数:
            original_plan: 原始一周计划
            day: 星期几（monday等）
            slot: 时段（breakfast/lunch/dinner）
            user_id: 用户ID
            health_profile: 用户健康档案
            allergens: 用户过敏源列表
            ingredients: 可用食材库存
            reason: 重新生成的原因
        
        返回:
            更新后的GeneratedWeeklyPlan对象
        """
        additional_constraints = f"""
请重新生成{day}的{slot}菜谱。

原计划中其他餐食保持不变，只替换这一餐。

要求：
1. 新菜谱必须与其他餐食搭配合理
2. 确保营养均衡
3. 避免与当天其他餐食重复相似的菜品

重新生成原因：{reason or '用户要求更换'}
"""
        
        new_plan = await self.generate_weekly_plan(
            user_id=user_id,
            health_profile=health_profile,
            allergens=allergens,
            ingredients=ingredients,
            week_start_date=original_plan.week_start_date,
            additional_constraints=additional_constraints
        )
        
        return new_plan


class RecipeGenerationError(Exception):
    """
    菜谱生成异常
    """
    
    def __init__(self, message: str, raw_response: Optional[str] = None):
        super().__init__(message)
        self.raw_response = raw_response
