from datetime import date
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


class DayOfWeek(str, Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


class MealSlot(str, Enum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"


class IngredientUnit(str, Enum):
    GRAM = "g"
    KILOGRAM = "kg"
    MILLILITER = "ml"
    LITER = "l"
    PIECE = "piece"
    CUP = "cup"
    TEASPOON = "tsp"
    TABLESPOON = "tbsp"


class RecipeIngredient(BaseModel):
    """
    菜谱食材项
    """
    name: str
    quantity: float
    unit: IngredientUnit = IngredientUnit.PIECE
    notes: Optional[str] = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("Ingredient name must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("Ingredient name cannot be empty or whitespace")
        if len(stripped) > 100:
            raise ValueError("Ingredient name exceeds maximum length of 100 characters")
        return stripped

    @field_validator("quantity", mode="before")
    @classmethod
    def validate_quantity(cls, v: float) -> float:
        try:
            num = float(v)
        except (TypeError, ValueError):
            raise ValueError("Quantity must be a valid number")
        if num <= 0:
            raise ValueError("Quantity must be greater than 0")
        return num


class NutritionInfo(BaseModel):
    """
    营养信息
    """
    calories: int = Field(ge=0, description="卡路里（千卡）")
    protein_g: float = Field(ge=0, description="蛋白质（克）")
    carbs_g: float = Field(ge=0, description="碳水化合物（克）")
    fat_g: float = Field(ge=0, description="脂肪（克）")
    fiber_g: Optional[float] = Field(default=0, ge=0, description="膳食纤维（克）")
    sodium_mg: Optional[float] = Field(default=0, ge=0, description="钠（毫克）")
    sugar_g: Optional[float] = Field(default=0, ge=0, description="糖（克）")


class GeneratedRecipe(BaseModel):
    """
    生成的菜谱
    """
    id: UUID = Field(default_factory=uuid4)
    title: str
    description: Optional[str] = None
    prep_time_minutes: int = Field(ge=0, description="准备时间（分钟）")
    cook_time_minutes: int = Field(ge=0, description="烹饪时间（分钟）")
    servings: int = Field(ge=1, description="份量")
    difficulty: str
    tags: List[str] = Field(default_factory=list)
    ingredients: List[RecipeIngredient]
    steps: List[str]
    nutrition_info: NutritionInfo
    tips: Optional[List[str]] = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("Recipe title must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("Recipe title cannot be empty or whitespace")
        if len(stripped) > 200:
            raise ValueError("Recipe title exceeds maximum length of 200 characters")
        return stripped

    @field_validator("difficulty", mode="before")
    @classmethod
    def validate_difficulty(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("Difficulty must be a string")
        valid_difficulties = ["easy", "medium", "hard"]
        if v.lower() not in valid_difficulties:
            raise ValueError(f"Difficulty must be one of: {', '.join(valid_difficulties)}")
        return v.lower()

    @field_validator("steps", mode="before")
    @classmethod
    def validate_steps(cls, v: List[str]) -> List[str]:
        if not isinstance(v, list) or len(v) == 0:
            raise ValueError("Steps must be a non-empty list")
        validated = []
        for step in v:
            if not isinstance(step, str):
                raise ValueError("Each step must be a string")
            stripped = step.strip()
            if not stripped:
                raise ValueError("Step cannot be empty or whitespace")
            validated.append(stripped)
        return validated

    @field_validator("ingredients", mode="before")
    @classmethod
    def validate_ingredients(cls, v: List[Any]) -> List[Any]:
        if not isinstance(v, list) or len(v) == 0:
            raise ValueError("Ingredients must be a non-empty list")
        return v


class MealEntry(BaseModel):
    """
    餐食条目
    """
    day: DayOfWeek
    slot: MealSlot
    recipe: GeneratedRecipe

    @field_validator("day", mode="before")
    @classmethod
    def validate_day(cls, v: str) -> DayOfWeek:
        if isinstance(v, DayOfWeek):
            return v
        if not isinstance(v, str):
            raise ValueError("Day must be a string or DayOfWeek enum")
        try:
            return DayOfWeek(v.lower())
        except ValueError:
            valid_days = [d.value for d in DayOfWeek]
            raise ValueError(f"Invalid day: {v}. Must be one of: {', '.join(valid_days)}")

    @field_validator("slot", mode="before")
    @classmethod
    def validate_slot(cls, v: str) -> MealSlot:
        if isinstance(v, MealSlot):
            return v
        if not isinstance(v, str):
            raise ValueError("Slot must be a string or MealSlot enum")
        try:
            return MealSlot(v.lower())
        except ValueError:
            valid_slots = [s.value for s in MealSlot]
            raise ValueError(f"Invalid slot: {v}. Must be one of: {', '.join(valid_slots)}")


class WeeklyPlanSummary(BaseModel):
    """
    一周计划摘要
    """
    total_calories_weekly: int = Field(ge=0, description="一周总卡路里")
    average_calories_daily: int = Field(ge=0, description="每日平均卡路里")
    dietary_compliance: bool = Field(description="是否符合饮食限制")
    ingredient_utilization: float = Field(ge=0, le=1, description="食材利用率")
    variety_score: float = Field(ge=0, le=1, description="多样性评分")
    notes: Optional[str] = None
    warnings: List[str] = Field(default_factory=list)


class GeneratedWeeklyPlan(BaseModel):
    """
    生成的一周菜谱计划
    """
    week_start_date: date
    meals: List[MealEntry]
    summary: WeeklyPlanSummary
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def validate_7x3_grid_structure(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        
        meals = data.get("meals", [])
        
        if not isinstance(meals, list):
            raise ValueError("Invalid 7x3 grid structure. meals must be a list")
        
        if len(meals) != 21:
            raise ValueError(f"Invalid 7x3 grid structure. Expected exactly 21 meals, got {len(meals)}")
        
        return data

    @model_validator(mode="after")
    def validate_7x3_grid_positions(self) -> "GeneratedWeeklyPlan":
        days = list(DayOfWeek)
        slots = list(MealSlot)
        
        expected_positions = {(day.value, slot.value) for day in days for slot in slots}
        actual_positions = {(meal.day.value, meal.slot.value) for meal in self.meals}
        
        if actual_positions != expected_positions:
            missing = expected_positions - actual_positions
            extra = actual_positions - expected_positions
            errors = []
            if missing:
                errors.append(f"Missing meals: {missing}")
            if extra:
                errors.append(f"Unexpected meals: {extra}")
            raise ValueError(f"Invalid 7x3 grid structure. {'; '.join(errors)}")
        
        return self

    def get_meal(self, day: DayOfWeek, slot: MealSlot) -> Optional[GeneratedRecipe]:
        """
        获取指定日期和时段的菜谱
        """
        for meal in self.meals:
            if meal.day == day and meal.slot == slot:
                return meal.recipe
        return None

    def get_day_meals(self, day: DayOfWeek) -> List[GeneratedRecipe]:
        """
        获取指定日期的所有餐食
        """
        return [meal.recipe for meal in self.meals if meal.day == day]

    def get_nutrition_summary(self) -> Dict[str, Any]:
        """
        获取营养摘要
        """
        total_calories = 0
        total_protein = 0.0
        total_carbs = 0.0
        total_fat = 0.0
        
        for meal in self.meals:
            if meal.recipe and meal.recipe.nutrition_info:
                nutrition = meal.recipe.nutrition_info
                total_calories += nutrition.calories
                total_protein += nutrition.protein_g
                total_carbs += nutrition.carbs_g
                total_fat += nutrition.fat_g
        
        daily_calories = total_calories // 7
        
        return {
            "total_calories_weekly": total_calories,
            "average_calories_daily": daily_calories,
            "total_protein_weekly_g": round(total_protein, 1),
            "average_protein_daily_g": round(total_protein / 7, 1),
            "total_carbs_weekly_g": round(total_carbs, 1),
            "average_carbs_daily_g": round(total_carbs / 7, 1),
            "total_fat_weekly_g": round(total_fat, 1),
            "average_fat_daily_g": round(total_fat / 7, 1),
        }


class RecipeGenerationRequest(BaseModel):
    """
    菜谱生成请求
    """
    user_id: UUID
    week_start_date: Optional[date] = None
    additional_constraints: Optional[str] = None


class RecipeGenerationResponse(BaseModel):
    """
    菜谱生成响应
    """
    success: bool
    message: str
    plan: Optional[GeneratedWeeklyPlan] = None
    errors: List[str] = Field(default_factory=list)
