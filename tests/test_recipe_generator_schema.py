from datetime import date
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.recipe_generator import (
    DayOfWeek,
    GeneratedRecipe,
    GeneratedWeeklyPlan,
    IngredientUnit,
    MealEntry,
    MealSlot,
    NutritionInfo,
    RecipeIngredient,
    WeeklyPlanSummary,
)


def get_validation_msg(exc_info: pytest.ExceptionInfo) -> str:
    errors = exc_info.value.errors()
    if errors and "msg" in errors[0]:
        return errors[0]["msg"]
    return str(exc_info.value)


def create_valid_recipe() -> GeneratedRecipe:
    return GeneratedRecipe(
        id=uuid4(),
        title="番茄炒蛋",
        description="经典家常菜，简单美味",
        prep_time_minutes=10,
        cook_time_minutes=15,
        servings=2,
        difficulty="easy",
        tags=["家常", "快手", " vegetarian"],
        ingredients=[
            RecipeIngredient(
                name="西红柿",
                quantity=2.0,
                unit=IngredientUnit.PIECE,
            ),
            RecipeIngredient(
                name="鸡蛋",
                quantity=3.0,
                unit=IngredientUnit.PIECE,
            ),
        ],
        steps=[
            "西红柿切块，鸡蛋打散",
            "热油炒鸡蛋，盛出备用",
            "炒西红柿，加入鸡蛋翻炒均匀",
        ],
        nutrition_info=NutritionInfo(
            calories=350,
            protein_g=20.0,
            carbs_g=15.0,
            fat_g=25.0,
            fiber_g=2.5,
            sodium_mg=400.0,
        ),
        tips=["鸡蛋加少许水会更嫩滑"],
    )


class TestIngredientUnitValidation:
    def test_valid_ingredient_units(self):
        valid_units = [
            IngredientUnit.GRAM,
            IngredientUnit.KILOGRAM,
            IngredientUnit.MILLILITER,
            IngredientUnit.LITER,
            IngredientUnit.PIECE,
            IngredientUnit.CUP,
            IngredientUnit.TEASPOON,
            IngredientUnit.TABLESPOON,
        ]
        for unit in valid_units:
            assert unit.value is not None


class TestDayOfWeekValidation:
    def test_valid_days(self):
        valid_days = [
            DayOfWeek.MONDAY,
            DayOfWeek.TUESDAY,
            DayOfWeek.WEDNESDAY,
            DayOfWeek.THURSDAY,
            DayOfWeek.FRIDAY,
            DayOfWeek.SATURDAY,
            DayOfWeek.SUNDAY,
        ]
        for day in valid_days:
            assert day.value is not None
    
    def test_day_case_insensitive(self):
        day = DayOfWeek("MONDAY")
        assert day == DayOfWeek.MONDAY
        
        day = DayOfWeek("Monday")
        assert day == DayOfWeek.MONDAY


class TestMealSlotValidation:
    def test_valid_slots(self):
        valid_slots = [
            MealSlot.BREAKFAST,
            MealSlot.LUNCH,
            MealSlot.DINNER,
        ]
        for slot in valid_slots:
            assert slot.value is not None


class TestRecipeIngredientValidation:
    def test_valid_recipe_ingredient(self):
        ingredient = RecipeIngredient(
            name="鸡胸肉",
            quantity=500.0,
            unit=IngredientUnit.GRAM,
            notes="去骨去皮",
        )
        assert ingredient.name == "鸡胸肉"
        assert ingredient.quantity == 500.0
        assert ingredient.unit == IngredientUnit.GRAM
        assert ingredient.notes == "去骨去皮"
    
    def test_valid_ingredient_minimal(self):
        ingredient = RecipeIngredient(
            name="盐",
            quantity=1.0,
        )
        assert ingredient.name == "盐"
        assert ingredient.unit == IngredientUnit.PIECE
    
    def test_invalid_empty_name(self):
        with pytest.raises(ValidationError) as exc_info:
            RecipeIngredient(
                name="",
                quantity=1.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "cannot be empty" in error_msg
    
    def test_invalid_whitespace_name(self):
        with pytest.raises(ValidationError) as exc_info:
            RecipeIngredient(
                name="   ",
                quantity=1.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "cannot be empty" in error_msg
    
    def test_invalid_name_too_long(self):
        long_name = "A" * 150
        with pytest.raises(ValidationError) as exc_info:
            RecipeIngredient(
                name=long_name,
                quantity=1.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "maximum length" in error_msg
    
    def test_invalid_negative_quantity(self):
        with pytest.raises(ValidationError) as exc_info:
            RecipeIngredient(
                name="盐",
                quantity=-1.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "greater than 0" in error_msg
    
    def test_invalid_zero_quantity(self):
        with pytest.raises(ValidationError) as exc_info:
            RecipeIngredient(
                name="盐",
                quantity=0.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "greater than 0" in error_msg


class TestNutritionInfoValidation:
    def test_valid_nutrition_info(self):
        nutrition = NutritionInfo(
            calories=350,
            protein_g=20.5,
            carbs_g=30.0,
            fat_g=15.5,
            fiber_g=3.0,
            sodium_mg=400.0,
            sugar_g=5.0,
        )
        assert nutrition.calories == 350
        assert nutrition.protein_g == 20.5
        assert nutrition.carbs_g == 30.0
        assert nutrition.fat_g == 15.5
    
    def test_valid_nutrition_minimal(self):
        nutrition = NutritionInfo(
            calories=100,
            protein_g=0.0,
            carbs_g=0.0,
            fat_g=0.0,
        )
        assert nutrition.calories == 100
        assert nutrition.fiber_g == 0.0
        assert nutrition.sodium_mg == 0.0
    
    def test_invalid_negative_calories(self):
        with pytest.raises(ValidationError):
            NutritionInfo(
                calories=-100,
                protein_g=0.0,
                carbs_g=0.0,
                fat_g=0.0,
            )
    
    def test_invalid_negative_protein(self):
        with pytest.raises(ValidationError):
            NutritionInfo(
                calories=100,
                protein_g=-5.0,
                carbs_g=0.0,
                fat_g=0.0,
            )


class TestGeneratedRecipeValidation:
    def test_valid_generated_recipe(self):
        recipe = create_valid_recipe()
        assert recipe.title == "番茄炒蛋"
        assert len(recipe.ingredients) == 2
        assert len(recipe.steps) == 3
        assert recipe.nutrition_info.calories == 350
    
    def test_invalid_empty_title(self):
        with pytest.raises(ValidationError) as exc_info:
            GeneratedRecipe(
                id=uuid4(),
                title="",
                prep_time_minutes=10,
                cook_time_minutes=15,
                servings=2,
                difficulty="easy",
                ingredients=[RecipeIngredient(name="测试", quantity=1.0)],
                steps=["步骤1"],
                nutrition_info=NutritionInfo(calories=100, protein_g=0, carbs_g=0, fat_g=0),
            )
        error_msg = get_validation_msg(exc_info)
        assert "cannot be empty" in error_msg
    
    def test_invalid_difficulty(self):
        with pytest.raises(ValidationError):
            GeneratedRecipe(
                id=uuid4(),
                title="测试菜谱",
                prep_time_minutes=10,
                cook_time_minutes=15,
                servings=2,
                difficulty="invalid",
                ingredients=[RecipeIngredient(name="测试", quantity=1.0)],
                steps=["步骤1"],
                nutrition_info=NutritionInfo(calories=100, protein_g=0, carbs_g=0, fat_g=0),
            )
    
    def test_valid_difficulty_values(self):
        for difficulty in ["easy", "medium", "hard", "EASY", "Medium"]:
            recipe = GeneratedRecipe(
                id=uuid4(),
                title="测试菜谱",
                prep_time_minutes=10,
                cook_time_minutes=15,
                servings=2,
                difficulty=difficulty,
                ingredients=[RecipeIngredient(name="测试", quantity=1.0)],
                steps=["步骤1"],
                nutrition_info=NutritionInfo(calories=100, protein_g=0, carbs_g=0, fat_g=0),
            )
            assert recipe.difficulty == difficulty.lower()
    
    def test_invalid_negative_prep_time(self):
        with pytest.raises(ValidationError):
            GeneratedRecipe(
                id=uuid4(),
                title="测试菜谱",
                prep_time_minutes=-10,
                cook_time_minutes=15,
                servings=2,
                difficulty="easy",
                ingredients=[RecipeIngredient(name="测试", quantity=1.0)],
                steps=["步骤1"],
                nutrition_info=NutritionInfo(calories=100, protein_g=0, carbs_g=0, fat_g=0),
            )
    
    def test_invalid_zero_servings(self):
        with pytest.raises(ValidationError):
            GeneratedRecipe(
                id=uuid4(),
                title="测试菜谱",
                prep_time_minutes=10,
                cook_time_minutes=15,
                servings=0,
                difficulty="easy",
                ingredients=[RecipeIngredient(name="测试", quantity=1.0)],
                steps=["步骤1"],
                nutrition_info=NutritionInfo(calories=100, protein_g=0, carbs_g=0, fat_g=0),
            )
    
    def test_invalid_empty_ingredients(self):
        with pytest.raises(ValidationError) as exc_info:
            GeneratedRecipe(
                id=uuid4(),
                title="测试菜谱",
                prep_time_minutes=10,
                cook_time_minutes=15,
                servings=2,
                difficulty="easy",
                ingredients=[],
                steps=["步骤1"],
                nutrition_info=NutritionInfo(calories=100, protein_g=0, carbs_g=0, fat_g=0),
            )
        error_msg = get_validation_msg(exc_info)
        assert "non-empty list" in error_msg
    
    def test_invalid_empty_steps(self):
        with pytest.raises(ValidationError) as exc_info:
            GeneratedRecipe(
                id=uuid4(),
                title="测试菜谱",
                prep_time_minutes=10,
                cook_time_minutes=15,
                servings=2,
                difficulty="easy",
                ingredients=[RecipeIngredient(name="测试", quantity=1.0)],
                steps=[],
                nutrition_info=NutritionInfo(calories=100, protein_g=0, carbs_g=0, fat_g=0),
            )
        error_msg = get_validation_msg(exc_info)
        assert "non-empty list" in error_msg


class TestMealEntryValidation:
    def test_valid_meal_entry(self):
        recipe = create_valid_recipe()
        entry = MealEntry(
            day=DayOfWeek.MONDAY,
            slot=MealSlot.BREAKFAST,
            recipe=recipe,
        )
        assert entry.day == DayOfWeek.MONDAY
        assert entry.slot == MealSlot.BREAKFAST
        assert entry.recipe == recipe
    
    def test_meal_entry_case_insensitive_day(self):
        recipe = create_valid_recipe()
        entry = MealEntry(
            day="MONDAY",
            slot="BREAKFAST",
            recipe=recipe,
        )
        assert entry.day == DayOfWeek.MONDAY
        assert entry.slot == MealSlot.BREAKFAST
    
    def test_invalid_day(self):
        with pytest.raises(ValidationError):
            MealEntry(
                day="invalid_day",
                slot=MealSlot.BREAKFAST,
                recipe=create_valid_recipe(),
            )
    
    def test_invalid_slot(self):
        with pytest.raises(ValidationError):
            MealEntry(
                day=DayOfWeek.MONDAY,
                slot="invalid_slot",
                recipe=create_valid_recipe(),
            )


class TestWeeklyPlanSummaryValidation:
    def test_valid_summary(self):
        summary = WeeklyPlanSummary(
            total_calories_weekly=14700,
            average_calories_daily=2100,
            dietary_compliance=True,
            ingredient_utilization=0.85,
            variety_score=0.9,
            notes="符合用户健康目标",
            warnings=[],
        )
        assert summary.total_calories_weekly == 14700
        assert summary.average_calories_daily == 2100
        assert summary.dietary_compliance == True
    
    def test_invalid_negative_calories(self):
        with pytest.raises(ValidationError):
            WeeklyPlanSummary(
                total_calories_weekly=-1000,
                average_calories_daily=2100,
                dietary_compliance=True,
                ingredient_utilization=0.85,
                variety_score=0.9,
            )
    
    def test_invalid_utilization_above_1(self):
        with pytest.raises(ValidationError):
            WeeklyPlanSummary(
                total_calories_weekly=14700,
                average_calories_daily=2100,
                dietary_compliance=True,
                ingredient_utilization=1.5,
                variety_score=0.9,
            )
    
    def test_invalid_variety_below_0(self):
        with pytest.raises(ValidationError):
            WeeklyPlanSummary(
                total_calories_weekly=14700,
                average_calories_daily=2100,
                dietary_compliance=True,
                ingredient_utilization=0.85,
                variety_score=-0.1,
            )


class TestGeneratedWeeklyPlanValidation:
    def create_complete_meals(self) -> List[MealEntry]:
        meals = []
        recipe = create_valid_recipe()
        for day in DayOfWeek:
            for slot in MealSlot:
                meals.append(MealEntry(day=day, slot=slot, recipe=recipe))
        return meals
    
    def test_valid_weekly_plan(self):
        week_start = date(2024, 5, 1)
        meals = self.create_complete_meals()
        
        plan = GeneratedWeeklyPlan(
            week_start_date=week_start,
            meals=meals,
            summary=WeeklyPlanSummary(
                total_calories_weekly=14700,
                average_calories_daily=2100,
                dietary_compliance=True,
                ingredient_utilization=0.85,
                variety_score=0.9,
            ),
        )
        
        assert plan.week_start_date == week_start
        assert len(plan.meals) == 21
    
    def test_invalid_meals_count(self):
        week_start = date(2024, 5, 1)
        recipe = create_valid_recipe()
        
        meals = [
            MealEntry(day=DayOfWeek.MONDAY, slot=MealSlot.BREAKFAST, recipe=recipe),
        ]
        
        with pytest.raises(ValidationError) as exc_info:
            GeneratedWeeklyPlan(
                week_start_date=week_start,
                meals=meals,
                summary=WeeklyPlanSummary(
                    total_calories_weekly=14700,
                    average_calories_daily=2100,
                    dietary_compliance=True,
                    ingredient_utilization=0.85,
                    variety_score=0.9,
                ),
            )
        error_msg = get_validation_msg(exc_info)
        assert "Expected exactly 21 meals" in error_msg
    
    def test_invalid_duplicate_meals(self):
        week_start = date(2024, 5, 1)
        recipe = create_valid_recipe()
        
        meals = []
        for _ in range(21):
            meals.append(MealEntry(day=DayOfWeek.MONDAY, slot=MealSlot.BREAKFAST, recipe=recipe))
        
        with pytest.raises(ValidationError) as exc_info:
            GeneratedWeeklyPlan(
                week_start_date=week_start,
                meals=meals,
                summary=WeeklyPlanSummary(
                    total_calories_weekly=14700,
                    average_calories_daily=2100,
                    dietary_compliance=True,
                    ingredient_utilization=0.85,
                    variety_score=0.9,
                ),
            )
        error_msg = get_validation_msg(exc_info)
        assert "Missing meals" in error_msg
    
    def test_get_meal_method(self):
        week_start = date(2024, 5, 1)
        meals = self.create_complete_meals()
        
        plan = GeneratedWeeklyPlan(
            week_start_date=week_start,
            meals=meals,
            summary=WeeklyPlanSummary(
                total_calories_weekly=14700,
                average_calories_daily=2100,
                dietary_compliance=True,
                ingredient_utilization=0.85,
                variety_score=0.9,
            ),
        )
        
        recipe = plan.get_meal(DayOfWeek.MONDAY, MealSlot.BREAKFAST)
        assert recipe is not None
        assert recipe.title == "番茄炒蛋"
    
    def test_get_day_meals_method(self):
        week_start = date(2024, 5, 1)
        meals = self.create_complete_meals()
        
        plan = GeneratedWeeklyPlan(
            week_start_date=week_start,
            meals=meals,
            summary=WeeklyPlanSummary(
                total_calories_weekly=14700,
                average_calories_daily=2100,
                dietary_compliance=True,
                ingredient_utilization=0.85,
                variety_score=0.9,
            ),
        )
        
        monday_meals = plan.get_day_meals(DayOfWeek.MONDAY)
        assert len(monday_meals) == 3
    
    def test_get_nutrition_summary_method(self):
        week_start = date(2024, 5, 1)
        meals = self.create_complete_meals()
        
        plan = GeneratedWeeklyPlan(
            week_start_date=week_start,
            meals=meals,
            summary=WeeklyPlanSummary(
                total_calories_weekly=14700,
                average_calories_daily=2100,
                dietary_compliance=True,
                ingredient_utilization=0.85,
                variety_score=0.9,
            ),
        )
        
        nutrition = plan.get_nutrition_summary()
        assert nutrition["total_calories_weekly"] == 21 * 350
        assert nutrition["average_calories_daily"] == (21 * 350) // 7
