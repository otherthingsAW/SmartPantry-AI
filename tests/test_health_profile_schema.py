from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.health_profile import (
    Allergen,
    AllergenCategory,
    AllergenCreate,
    DietRestrictionSeverity,
    DietRestrictionType,
    UserHealthProfile,
    UserHealthProfileCreate,
    UserHealthProfileUpdate,
)


def get_validation_msg(exc_info: pytest.ExceptionInfo) -> str:
    errors = exc_info.value.errors()
    if errors and "msg" in errors[0]:
        return errors[0]["msg"]
    return str(exc_info.value)


class TestUserHealthProfileValidation:
    def test_valid_health_profile_creation(self):
        user_id = uuid4()
        profile = UserHealthProfileCreate(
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
            dietary_restrictions=[DietRestrictionType.VEGETARIAN, DietRestrictionType.LOW_SUGAR],
        )
        assert profile.user_id == user_id
        assert profile.height_cm == 175.5
        assert profile.current_weight_kg == 70.0
        assert profile.calorie_goal == 2000
        assert profile.dietary_restrictions == [DietRestrictionType.VEGETARIAN, DietRestrictionType.LOW_SUGAR]

    def test_valid_health_profile_minimal(self):
        user_id = uuid4()
        profile = UserHealthProfileCreate(
            user_id=user_id,
        )
        assert profile.user_id == user_id
        assert profile.height_cm is None
        assert profile.current_weight_kg is None

    def test_invalid_height_negative(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                height_cm=-10.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 300 cm" in error_msg

    def test_invalid_height_too_high(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                height_cm=400.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 300 cm" in error_msg

    def test_invalid_weight_negative(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                current_weight_kg=-5.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 600 kg" in error_msg

    def test_invalid_weight_too_high(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                current_weight_kg=700.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 600 kg" in error_msg

    def test_invalid_calorie_goal_negative(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                calorie_goal=-500,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 20000 kcal" in error_msg

    def test_invalid_calorie_goal_too_high(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                calorie_goal=50000,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 20000 kcal" in error_msg

    def test_invalid_age_negative(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                age=-5,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 150 years" in error_msg

    def test_invalid_age_too_high(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                age=200,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 150 years" in error_msg

    def test_invalid_gender_value(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                gender="invalid_gender",
            )
        error_msg = get_validation_msg(exc_info)
        assert "Gender must be one of" in error_msg

    def test_valid_gender_values(self):
        valid_genders = ["male", "female", "other", "prefer_not_to_say"]
        for gender in valid_genders:
            profile = UserHealthProfileCreate(
                user_id=uuid4(),
                gender=gender,
            )
            assert profile.gender == gender

    def test_invalid_activity_level(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                activity_level="super_active",
            )
        error_msg = get_validation_msg(exc_info)
        assert "Activity level must be one of" in error_msg

    def test_valid_activity_levels(self):
        valid_levels = ["sedentary", "light", "moderate", "active", "very_active"]
        for level in valid_levels:
            profile = UserHealthProfileCreate(
                user_id=uuid4(),
                activity_level=level,
            )
            assert profile.activity_level == level

    def test_invalid_macro_goal_negative(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                protein_goal_g=-10,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 2000 grams" in error_msg

    def test_invalid_macro_goal_too_high(self):
        with pytest.raises(ValidationError) as exc_info:
            UserHealthProfileCreate(
                user_id=uuid4(),
                carb_goal_g=3000,
            )
        error_msg = get_validation_msg(exc_info)
        assert "between 0 and 2000 grams" in error_msg

    def test_health_profile_update_partial(self):
        update = UserHealthProfileUpdate(
            current_weight_kg=68.5,
            calorie_goal=1800,
        )
        assert update.current_weight_kg == 68.5
        assert update.calorie_goal == 1800
        assert update.height_cm is None

    def test_invalid_diet_restriction_type(self):
        with pytest.raises(ValidationError):
            UserHealthProfileCreate(
                user_id=uuid4(),
                dietary_restrictions=["invalid_restriction"],
            )

    def test_valid_diet_restriction_types(self):
        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            dietary_restrictions=[
                DietRestrictionType.VEGAN,
                DietRestrictionType.GLUTEN_FREE,
                DietRestrictionType.LOW_CARB,
            ],
        )
        assert len(profile.dietary_restrictions) == 3
        assert DietRestrictionType.VEGAN in profile.dietary_restrictions


class TestAllergenValidation:
    def test_valid_allergen_creation(self):
        user_id = uuid4()
        allergen_id = uuid4()
        allergen = AllergenCreate(
            id=allergen_id,
            name="Peanuts",
            category=AllergenCategory.FOOD,
            severity=DietRestrictionSeverity.SEVERE,
            notes="Cross-contamination is a risk",
        )
        assert allergen.id == allergen_id
        assert allergen.name == "Peanuts"
        assert allergen.category == AllergenCategory.FOOD
        assert allergen.severity == DietRestrictionSeverity.SEVERE

    def test_valid_allergen_minimal(self):
        allergen = AllergenCreate(
            id=uuid4(),
            name="Dairy",
        )
        assert allergen.name == "Dairy"
        assert allergen.category == AllergenCategory.FOOD
        assert allergen.severity == DietRestrictionSeverity.MODERATE

    def test_invalid_allergen_name_empty(self):
        with pytest.raises(ValidationError) as exc_info:
            AllergenCreate(
                id=uuid4(),
                name="",
            )
        error_msg = get_validation_msg(exc_info)
        assert "cannot be empty or whitespace" in error_msg

    def test_invalid_allergen_name_whitespace(self):
        with pytest.raises(ValidationError) as exc_info:
            AllergenCreate(
                id=uuid4(),
                name="   ",
            )
        error_msg = get_validation_msg(exc_info)
        assert "cannot be empty or whitespace" in error_msg

    def test_invalid_allergen_name_too_long(self):
        long_name = "A" * 150
        with pytest.raises(ValidationError) as exc_info:
            AllergenCreate(
                id=uuid4(),
                name=long_name,
            )
        error_msg = get_validation_msg(exc_info)
        assert "exceeds maximum length of 100 characters" in error_msg

    def test_allergen_name_stripping(self):
        allergen = AllergenCreate(
            id=uuid4(),
            name="  Shellfish  ",
        )
        assert allergen.name == "Shellfish"

    def test_invalid_allergen_category(self):
        with pytest.raises(ValidationError):
            AllergenCreate(
                id=uuid4(),
                name="Pollen",
                category="invalid_category",
            )

    def test_valid_allergen_categories(self):
        categories = [
            AllergenCategory.FOOD,
            AllergenCategory.DRUG,
            AllergenCategory.ENVIRONMENTAL,
            AllergenCategory.OTHER,
        ]
        for category in categories:
            allergen = AllergenCreate(
                id=uuid4(),
                name="Test",
                category=category,
            )
            assert allergen.category == category

    def test_invalid_allergen_severity(self):
        with pytest.raises(ValidationError):
            AllergenCreate(
                id=uuid4(),
                name="Test",
                severity="invalid_severity",
            )

    def test_valid_allergen_severities(self):
        severities = [
            DietRestrictionSeverity.MILD,
            DietRestrictionSeverity.MODERATE,
            DietRestrictionSeverity.SEVERE,
            DietRestrictionSeverity.LIFE_THREATENING,
        ]
        for severity in severities:
            allergen = AllergenCreate(
                id=uuid4(),
                name="Test",
                severity=severity,
            )
            assert allergen.severity == severity

    def test_invalid_allergen_notes_too_long(self):
        long_notes = "A" * 600
        with pytest.raises(ValidationError) as exc_info:
            AllergenCreate(
                id=uuid4(),
                name="Test",
                notes=long_notes,
            )
        error_msg = get_validation_msg(exc_info)
        assert "exceeds maximum length of 500 characters" in error_msg

    def test_allergen_with_valid_notes(self):
        notes = "Patient experiences hives and difficulty breathing within 30 minutes of exposure."
        allergen = AllergenCreate(
            id=uuid4(),
            name="Peanuts",
            notes=notes,
        )
        assert allergen.notes == notes


class TestBoundaryDataValidation:
    def test_boundary_height_valid(self):
        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            height_cm=0.0,
        )
        assert profile.height_cm == 0.0

        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            height_cm=300.0,
        )
        assert profile.height_cm == 300.0

    def test_boundary_weight_valid(self):
        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            current_weight_kg=0.0,
        )
        assert profile.current_weight_kg == 0.0

        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            current_weight_kg=600.0,
        )
        assert profile.current_weight_kg == 600.0

    def test_boundary_calorie_goal_valid(self):
        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            calorie_goal=0,
        )
        assert profile.calorie_goal == 0

        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            calorie_goal=20000,
        )
        assert profile.calorie_goal == 20000

    def test_boundary_age_valid(self):
        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            age=0,
        )
        assert profile.age == 0

        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            age=150,
        )
        assert profile.age == 150

    def test_boundary_macro_goal_valid(self):
        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            protein_goal_g=0,
            carb_goal_g=0,
            fat_goal_g=0,
        )
        assert profile.protein_goal_g == 0
        assert profile.carb_goal_g == 0
        assert profile.fat_goal_g == 0

        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            protein_goal_g=2000,
            carb_goal_g=2000,
            fat_goal_g=2000,
        )
        assert profile.protein_goal_g == 2000
        assert profile.carb_goal_g == 2000
        assert profile.fat_goal_g == 2000

    def test_boundary_allergen_name_length(self):
        name_100_chars = "A" * 100
        allergen = AllergenCreate(
            id=uuid4(),
            name=name_100_chars,
        )
        assert allergen.name == name_100_chars

    def test_boundary_allergen_notes_length(self):
        notes_500_chars = "A" * 500
        allergen = AllergenCreate(
            id=uuid4(),
            name="Test",
            notes=notes_500_chars,
        )
        assert allergen.notes == notes_500_chars

    def test_gender_case_insensitive(self):
        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            gender="MALE",
        )
        assert profile.gender == "male"

        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            gender="Female",
        )
        assert profile.gender == "female"

    def test_activity_level_case_insensitive(self):
        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            activity_level="MODERATE",
        )
        assert profile.activity_level == "moderate"

        profile = UserHealthProfileCreate(
            user_id=uuid4(),
            activity_level="Very_Active",
        )
        assert profile.activity_level == "very_active"
