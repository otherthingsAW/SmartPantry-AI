from datetime import date, datetime
from uuid import uuid4

import pytest

from app.schemas.health_profile import (
    Allergen,
    AllergenCategory,
    DietRestrictionSeverity,
    DietRestrictionType,
    UserHealthProfile,
    UserHealthProfileCreate,
)
from app.schemas.ingredients import IngredientTag, IngredientUnit
from app.services.llm.prompt_engine import PromptEngine


class TestPromptEngineInitialization:
    def test_prompt_engine_creation(self):
        engine = PromptEngine()
        assert engine is not None
        assert hasattr(engine, '_base_system_prompt')


class TestPromptEngineFormatting:
    def setup_method(self):
        self.engine = PromptEngine()
        self.user_id = uuid4()
    
    def test_format_health_profile_complete(self):
        user_id = uuid4()
        now = datetime.now()
        profile = UserHealthProfile(
            user_id=user_id,
            height_cm=175.5,
            current_weight_kg=70.0,
            target_weight_kg=65.0,
            calorie_goal=2000,
            protein_goal_g=150,
            carb_goal_g=200,
            fat_goal_g=65,
            age=30,
            gender="male",
            activity_level="moderate",
            dietary_restrictions=[DietRestrictionType.VEGETARIAN],
            created_at=now,
            updated_at=now,
        )
        
        result = self.engine._format_health_profile(profile)
        
        assert "卡路里目标" in result
        assert "蛋白质目标" in result
        assert "碳水化合物目标" in result
        assert "脂肪目标" in result
        assert "年龄" in result
        assert "性别" in result
        assert "活动水平" in result
        assert "身高" in result
        assert "当前体重" in result
        assert "目标体重" in result
    
    def test_format_health_profile_minimal(self):
        user_id = uuid4()
        now = datetime.now()
        profile = UserHealthProfile(
            user_id=user_id,
            created_at=now,
            updated_at=now,
        )
        
        result = self.engine._format_health_profile(profile)
        
        assert "用户健康信息" in result
    
    def test_format_dietary_restrictions(self):
        restrictions = [
            DietRestrictionType.VEGETARIAN,
            DietRestrictionType.LOW_SUGAR,
            DietRestrictionType.GLUTEN_FREE,
        ]
        
        result = self.engine._format_dietary_restrictions(restrictions)
        
        assert "饮食限制" in result
        assert "素食" in result
        assert "低糖" in result
        assert "无麸质" in result
    
    def test_format_dietary_restrictions_empty(self):
        result = self.engine._format_dietary_restrictions([])
        
        assert "无特殊饮食限制" in result
    
    def test_format_allergens(self):
        user_id = uuid4()
        now = datetime.now()
        allergens = [
            Allergen(
                id=uuid4(),
                user_id=user_id,
                name="花生",
                category=AllergenCategory.FOOD,
                severity=DietRestrictionSeverity.SEVERE,
                notes="交叉污染风险高",
                created_at=now,
                updated_at=now,
            ),
            Allergen(
                id=uuid4(),
                user_id=user_id,
                name="乳制品",
                category=AllergenCategory.FOOD,
                severity=DietRestrictionSeverity.MILD,
                created_at=now,
                updated_at=now,
            ),
        ]
        
        result = self.engine._format_allergens(allergens)
        
        assert "过敏源信息" in result
        assert "花生" in result
        assert "乳制品" in result
        assert "严重" in result
        assert "轻度" in result
        assert "交叉污染风险高" in result
    
    def test_format_allergens_empty(self):
        result = self.engine._format_allergens([])
        
        assert "无已知过敏源" in result
    
    def test_format_ingredients(self):
        ingredients = [
            IngredientTag(
                id=uuid4(),
                name="西红柿",
                quantity=500.0,
                unit=IngredientUnit.GRAM,
                category="蔬菜",
                expiry_date=datetime.now(),
            ),
            IngredientTag(
                id=uuid4(),
                name="鸡蛋",
                quantity=12.0,
                unit=IngredientUnit.PIECE,
            ),
        ]
        
        result = self.engine._format_ingredients(ingredients)
        
        assert "可用食材" in result
        assert "西红柿" in result
        assert "鸡蛋" in result
        assert "500" in result
        assert "12" in result
    
    def test_format_ingredients_empty(self):
        result = self.engine._format_ingredients([])
        
        assert "无指定可用食材" in result


class TestPromptGeneration:
    def setup_method(self):
        self.engine = PromptEngine()
        self.user_id = uuid4()
    
    def test_generate_recipe_generation_prompt_basic(self):
        week_start = date(2024, 1, 1)
        
        prompt = self.engine.generate_recipe_generation_prompt(
            user_id=self.user_id,
            health_profile=None,
            allergens=[],
            ingredients=[],
            week_start_date=week_start,
        )
        
        assert prompt is not None
        assert len(prompt) > 0
        assert "2024-01-01" in prompt
        assert "7天 × 3餐" in prompt
        assert "JSON" in prompt
    
    def test_generate_recipe_generation_prompt_with_health_profile(self):
        week_start = date(2024, 1, 1)
        now = datetime.now()
        
        profile = UserHealthProfile(
            user_id=self.user_id,
            calorie_goal=1800,
            protein_goal_g=120,
            dietary_restrictions=[DietRestrictionType.VEGETARIAN],
            created_at=now,
            updated_at=now,
        )
        
        prompt = self.engine.generate_recipe_generation_prompt(
            user_id=self.user_id,
            health_profile=profile,
            allergens=[],
            ingredients=[],
            week_start_date=week_start,
        )
        
        assert "1800" in prompt
        assert "120" in prompt
        assert "素食" in prompt
    
    def test_generate_recipe_generation_prompt_with_allergens(self):
        week_start = date(2024, 1, 1)
        now = datetime.now()
        
        allergens = [
            Allergen(
                id=uuid4(),
                user_id=self.user_id,
                name="花生",
                severity=DietRestrictionSeverity.SEVERE,
                created_at=now,
                updated_at=now,
            ),
        ]
        
        prompt = self.engine.generate_recipe_generation_prompt(
            user_id=self.user_id,
            health_profile=None,
            allergens=allergens,
            ingredients=[],
            week_start_date=week_start,
        )
        
        assert "花生" in prompt
    
    def test_generate_recipe_generation_prompt_with_ingredients(self):
        week_start = date(2024, 1, 1)
        
        ingredients = [
            IngredientTag(
                id=uuid4(),
                name="鸡胸肉",
                quantity=1000.0,
                unit=IngredientUnit.GRAM,
            ),
        ]
        
        prompt = self.engine.generate_recipe_generation_prompt(
            user_id=self.user_id,
            health_profile=None,
            allergens=[],
            ingredients=ingredients,
            week_start_date=week_start,
        )
        
        assert "鸡胸肉" in prompt
        assert "1000" in prompt
    
    def test_generate_recipe_generation_prompt_with_additional_constraints(self):
        week_start = date(2024, 1, 1)
        
        constraints = "请优先考虑快手菜，每道菜的准备时间不超过30分钟"
        
        prompt = self.engine.generate_recipe_generation_prompt(
            user_id=self.user_id,
            health_profile=None,
            allergens=[],
            ingredients=[],
            week_start_date=week_start,
            additional_constraints=constraints,
        )
        
        assert "快手菜" in prompt
        assert "30分钟" in prompt


class TestErrorRecoveryPrompt:
    def setup_method(self):
        self.engine = PromptEngine()
        self.user_id = uuid4()
    
    def test_generate_error_recovery_prompt(self):
        original_prompt = "Original prompt content"
        error_message = "JSON parsing failed: Expecting property name"
        previous_response = '{"invalid": json}'
        
        recovery_prompt = self.engine.generate_error_recovery_prompt(
            original_prompt=original_prompt,
            error_message=error_message,
            previous_response=previous_response,
        )
        
        assert "错误恢复" in recovery_prompt
        assert "JSON parsing failed" in recovery_prompt
        assert "invalid" in recovery_prompt
        assert "Original prompt content" in recovery_prompt
    
    def test_generate_error_recovery_prompt_without_previous_response(self):
        original_prompt = "Original prompt content"
        error_message = "Some error occurred"
        
        recovery_prompt = self.engine.generate_error_recovery_prompt(
            original_prompt=original_prompt,
            error_message=error_message,
            previous_response=None,
        )
        
        assert "错误恢复" in recovery_prompt
        assert "Some error occurred" in recovery_prompt


class TestPromptTemplateContent:
    def setup_method(self):
        self.engine = PromptEngine()
        self.user_id = uuid4()
    
    def test_base_system_prompt_contains_key_elements(self):
        prompt = self.engine._base_system_prompt
        
        assert "营养师" in prompt
        assert "厨师" in prompt
        assert "健康需求" in prompt
        assert "饮食限制" in prompt
        assert "一周" in prompt
    
    def test_json_output_format_contains_structure(self):
        format_str = self.engine._get_json_output_format()
        
        assert "JSON" in format_str
        assert "week_start_date" in format_str
        assert "meals" in format_str
        assert "day" in format_str
        assert "slot" in format_str
        assert "recipe" in format_str
        assert "nutrition_info" in format_str
    
    def test_json_output_format_contains_requirements(self):
        format_str = self.engine._get_json_output_format()
        
        assert "monday" in format_str.lower()
        assert "breakfast" in format_str.lower()
        assert "lunch" in format_str.lower()
        assert "dinner" in format_str.lower()
        assert "easy" in format_str.lower()
        assert "medium" in format_str.lower()
        assert "hard" in format_str.lower()


class TestCompleteWorkflow:
    def test_complete_prompt_generation_workflow(self):
        engine = PromptEngine()
        user_id = uuid4()
        week_start = date(2024, 5, 1)
        now = datetime.now()
        
        profile = UserHealthProfile(
            user_id=user_id,
            calorie_goal=2000,
            protein_goal_g=150,
            carb_goal_g=200,
            fat_goal_g=65,
            age=28,
            gender="female",
            activity_level="active",
            dietary_restrictions=[DietRestrictionType.LOW_CARB],
            created_at=now,
            updated_at=now,
        )
        
        allergens = [
            Allergen(
                id=uuid4(),
                user_id=user_id,
                name="虾",
                severity=DietRestrictionSeverity.MODERATE,
                created_at=now,
                updated_at=now,
            ),
        ]
        
        ingredients = [
            IngredientTag(
                id=uuid4(),
                name="牛肉",
                quantity=500.0,
                unit=IngredientUnit.GRAM,
                category="肉类",
            ),
            IngredientTag(
                id=uuid4(),
                name="西兰花",
                quantity=300.0,
                unit=IngredientUnit.GRAM,
                category="蔬菜",
            ),
            IngredientTag(
                id=uuid4(),
                name="鸡蛋",
                quantity=10.0,
                unit=IngredientUnit.PIECE,
            ),
        ]
        
        constraints = "请确保所有菜品都适合午餐带饭，不易变质"
        
        prompt = engine.generate_recipe_generation_prompt(
            user_id=user_id,
            health_profile=profile,
            allergens=allergens,
            ingredients=ingredients,
            week_start_date=week_start,
            additional_constraints=constraints,
        )
        
        assert "2000" in prompt
        assert "低碳水化合物" in prompt
        assert "虾" in prompt
        assert "牛肉" in prompt
        assert "西兰花" in prompt
        assert "鸡蛋" in prompt
        assert "午餐带饭" in prompt
        assert "2024-05-01" in prompt
