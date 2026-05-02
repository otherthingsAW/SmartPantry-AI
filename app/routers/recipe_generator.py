from datetime import date
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.schemas.health_profile import Allergen, UserHealthProfile
from app.schemas.ingredients import IngredientTag
from app.schemas.recipe_generator import (
    GeneratedWeeklyPlan,
    RecipeGenerationRequest,
    RecipeGenerationResponse,
)
from app.services.llm.recipe_generator import (
    RecipeGenerator,
    RecipeGenerationError,
)
from app.services.llm.llm_service import (
    BaseLLMService,
    create_llm_service_from_env,
)

router = APIRouter()

_recipe_generator: Optional[RecipeGenerator] = None
_user_health_profiles: Dict[UUID, UserHealthProfile] = {}
_user_allergens: Dict[UUID, List[Allergen]] = {}
_user_ingredients: Dict[UUID, List[IngredientTag]] = {}


def get_recipe_generator() -> RecipeGenerator:
    """
    获取或创建菜谱生成器实例
    """
    global _recipe_generator
    
    if _recipe_generator is None:
        try:
            llm_service = create_llm_service_from_env()
            _recipe_generator = RecipeGenerator(llm_service=llm_service)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to initialize recipe generator: {e}",
            )
    
    return _recipe_generator


def set_health_data(
    user_id: UUID,
    profile: Optional[UserHealthProfile],
    allergens: List[Allergen]
) -> None:
    """
    设置用户健康数据（供其他路由使用）
    """
    if profile:
        _user_health_profiles[user_id] = profile
    _user_allergens[user_id] = allergens


def set_ingredients(user_id: UUID, ingredients: List[IngredientTag]) -> None:
    """
    设置用户食材库存（供其他路由使用）
    """
    _user_ingredients[user_id] = ingredients


@router.post(
    "/recipe-generator/generate",
    response_model=RecipeGenerationResponse,
    status_code=status.HTTP_200_OK,
)
async def generate_recipes(
    request: RecipeGenerationRequest,
) -> RecipeGenerationResponse:
    """
    根据用户的健康档案和食材库存，生成一周的详细菜谱计划
    
    该接口会：
    1. 获取用户的健康档案（卡路里目标、饮食限制等）
    2. 获取用户的过敏源信息
    3. 获取用户的可用食材库存
    4. 调用大模型生成符合所有限制条件的一周菜谱（7天×3餐）
    5. 返回结构化的JSON格式数据
    
    参数:
        request: 菜谱生成请求，包含用户ID和可选的额外约束
    
    返回:
        RecipeGenerationResponse: 包含生成的一周菜谱计划
    """
    user_id = request.user_id
    week_start_date = request.week_start_date or date.today()
    
    health_profile = _user_health_profiles.get(user_id)
    allergens = _user_allergens.get(user_id, [])
    ingredients = _user_ingredients.get(user_id, [])
    
    try:
        generator = get_recipe_generator()
        
        plan = await generator.generate_weekly_plan(
            user_id=user_id,
            health_profile=health_profile,
            allergens=allergens,
            ingredients=ingredients,
            week_start_date=week_start_date,
            additional_constraints=request.additional_constraints,
        )
        
        return RecipeGenerationResponse(
            success=True,
            message=f"Successfully generated weekly meal plan for week starting {week_start_date}",
            plan=plan,
        )
    
    except RecipeGenerationError as e:
        errors = [str(e)]
        if e.raw_response:
            errors.append(f"Raw response preview: {e.raw_response[:200]}...")
        
        return RecipeGenerationResponse(
            success=False,
            message="Failed to generate recipes",
            errors=errors,
        )
    
    except HTTPException:
        raise
    
    except Exception as e:
        return RecipeGenerationResponse(
            success=False,
            message=f"Unexpected error: {e}",
            errors=[str(e)],
        )


@router.get(
    "/recipe-generator/status",
    response_model=Dict[str, bool],
    status_code=status.HTTP_200_OK,
)
async def get_generator_status() -> Dict[str, bool]:
    """
    检查菜谱生成器的状态
    
    返回:
        包含可用状态的字典
    """
    try:
        get_recipe_generator()
        return {"available": True}
    except Exception:
        return {"available": False}


@router.post(
    "/recipe-generator/preview-prompt",
    response_model=Dict[str, str],
    status_code=status.HTTP_200_OK,
)
async def preview_prompt(
    request: RecipeGenerationRequest,
) -> Dict[str, str]:
    """
    预览将发送给大模型的提示词（用于调试）
    
    参数:
        request: 菜谱生成请求
    
    返回:
        包含预览提示词的字典
    """
    from app.services.llm.prompt_engine import PromptEngine
    
    user_id = request.user_id
    week_start_date = request.week_start_date or date.today()
    
    health_profile = _user_health_profiles.get(user_id)
    allergens = _user_allergens.get(user_id, [])
    ingredients = _user_ingredients.get(user_id, [])
    
    prompt_engine = PromptEngine()
    prompt = prompt_engine.generate_recipe_generation_prompt(
        user_id=user_id,
        health_profile=health_profile,
        allergens=allergens,
        ingredients=ingredients,
        week_start_date=week_start_date,
        additional_constraints=request.additional_constraints,
    )
    
    return {"prompt": prompt}
