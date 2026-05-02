from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class DietRestrictionSeverity(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    LIFE_THREATENING = "life_threatening"


class AllergenCategory(str, Enum):
    FOOD = "food"
    DRUG = "drug"
    ENVIRONMENTAL = "environmental"
    OTHER = "other"


class DietRestrictionType(str, Enum):
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    KETO = "keto"
    LOW_CARB = "low_carb"
    LOW_SUGAR = "low_sugar"
    LOW_SALT = "low_salt"
    GLUTEN_FREE = "gluten_free"
    LACTOSE_FREE = "lactose_free"
    HALAL = "halal"
    KOSHER = "kosher"
    PESCATARIAN = "pescatarian"
    OTHER = "other"


class UserHealthProfileBase(BaseModel):
    height_cm: Optional[float] = None
    current_weight_kg: Optional[float] = None
    target_weight_kg: Optional[float] = None
    calorie_goal: Optional[int] = None
    protein_goal_g: Optional[int] = None
    carb_goal_g: Optional[int] = None
    fat_goal_g: Optional[int] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    activity_level: Optional[str] = None
    dietary_restrictions: List[DietRestrictionType] = Field(default_factory=list)

    @field_validator("height_cm", mode="before")
    @classmethod
    def validate_height(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        try:
            num = float(v)
        except (TypeError, ValueError):
            raise ValueError("Height must be a valid number")
        if num < 0 or num > 300:
            raise ValueError("Height must be between 0 and 300 cm")
        return num

    @field_validator("current_weight_kg", mode="before")
    @classmethod
    def validate_current_weight(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        try:
            num = float(v)
        except (TypeError, ValueError):
            raise ValueError("Weight must be a valid number")
        if num < 0 or num > 600:
            raise ValueError("Weight must be between 0 and 600 kg")
        return num

    @field_validator("target_weight_kg", mode="before")
    @classmethod
    def validate_target_weight(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        try:
            num = float(v)
        except (TypeError, ValueError):
            raise ValueError("Target weight must be a valid number")
        if num < 0 or num > 600:
            raise ValueError("Target weight must be between 0 and 600 kg")
        return num

    @field_validator("calorie_goal", mode="before")
    @classmethod
    def validate_calorie_goal(cls, v: Optional[int]) -> Optional[int]:
        if v is None:
            return None
        try:
            num = int(v)
        except (TypeError, ValueError):
            raise ValueError("Calorie goal must be a valid integer")
        if num < 0 or num > 20000:
            raise ValueError("Calorie goal must be between 0 and 20000 kcal")
        return num

    @field_validator("protein_goal_g", "carb_goal_g", "fat_goal_g", mode="before")
    @classmethod
    def validate_macro_goal(cls, v: Optional[int]) -> Optional[int]:
        if v is None:
            return None
        try:
            num = int(v)
        except (TypeError, ValueError):
            raise ValueError("Macro goal must be a valid integer")
        if num < 0 or num > 2000:
            raise ValueError("Macro goal must be between 0 and 2000 grams")
        return num

    @field_validator("age", mode="before")
    @classmethod
    def validate_age(cls, v: Optional[int]) -> Optional[int]:
        if v is None:
            return None
        try:
            num = int(v)
        except (TypeError, ValueError):
            raise ValueError("Age must be a valid integer")
        if num < 0 or num > 150:
            raise ValueError("Age must be between 0 and 150 years")
        return num

    @field_validator("gender", mode="before")
    @classmethod
    def validate_gender(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Gender must be a string")
        valid_genders = ["male", "female", "other", "prefer_not_to_say"]
        if v.lower() not in valid_genders:
            raise ValueError(f"Gender must be one of: {', '.join(valid_genders)}")
        return v.lower()

    @field_validator("activity_level", mode="before")
    @classmethod
    def validate_activity_level(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Activity level must be a string")
        valid_levels = ["sedentary", "light", "moderate", "active", "very_active"]
        if v.lower() not in valid_levels:
            raise ValueError(f"Activity level must be one of: {', '.join(valid_levels)}")
        return v.lower()


class UserHealthProfileCreate(UserHealthProfileBase):
    user_id: UUID


class UserHealthProfileUpdate(BaseModel):
    height_cm: Optional[float] = None
    current_weight_kg: Optional[float] = None
    target_weight_kg: Optional[float] = None
    calorie_goal: Optional[int] = None
    protein_goal_g: Optional[int] = None
    carb_goal_g: Optional[int] = None
    fat_goal_g: Optional[int] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    activity_level: Optional[str] = None
    dietary_restrictions: Optional[List[DietRestrictionType]] = None


class UserHealthProfile(UserHealthProfileBase):
    user_id: UUID
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


class AllergenBase(BaseModel):
    name: str
    category: AllergenCategory = AllergenCategory.FOOD
    severity: DietRestrictionSeverity = DietRestrictionSeverity.MODERATE
    notes: Optional[str] = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("Allergen name must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("Allergen name cannot be empty or whitespace")
        if len(stripped) > 100:
            raise ValueError("Allergen name exceeds maximum length of 100 characters")
        return stripped

    @field_validator("notes", mode="before")
    @classmethod
    def validate_notes(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Notes must be a string")
        if len(v) > 500:
            raise ValueError("Notes exceed maximum length of 500 characters")
        return v


class AllergenCreate(AllergenBase):
    id: UUID = Field(default_factory=uuid4)


class AllergenUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[AllergenCategory] = None
    severity: Optional[DietRestrictionSeverity] = None
    notes: Optional[str] = None


class Allergen(AllergenBase):
    id: UUID
    user_id: UUID
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


class UserAllergensResponse(BaseModel):
    user_id: UUID
    allergens: List[Allergen]


class HealthProfileResponse(BaseModel):
    profile: UserHealthProfile
    allergens: List[Allergen]
