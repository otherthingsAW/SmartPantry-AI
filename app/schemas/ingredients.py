from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class IngredientUnit(str, Enum):
    GRAM = "g"
    KILOGRAM = "kg"
    MILLILITER = "ml"
    LITER = "l"
    PIECE = "piece"
    CUP = "cup"
    TEASPOON = "tsp"
    TABLESPOON = "tbsp"


class IngredientTag(BaseModel):
    id: UUID
    name: str
    quantity: Optional[float] = None
    unit: Optional[IngredientUnit] = None
    category: Optional[str] = None
    expiry_date: Optional[datetime] = None
    added_at: datetime = Field(default_factory=datetime.now)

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
    def validate_quantity(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        try:
            num = float(v)
        except (TypeError, ValueError):
            raise ValueError("Quantity must be a valid number")
        if num < 0:
            raise ValueError("Quantity cannot be negative")
        return num

    @field_validator("category", mode="before")
    @classmethod
    def validate_category(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Category must be a string")
        if len(v) > 50:
            raise ValueError("Category exceeds maximum length of 50 characters")
        return v


class IngredientSyncAction(str, Enum):
    ADD = "add"
    UPDATE = "update"
    DELETE = "delete"


class IngredientSyncItem(BaseModel):
    action: IngredientSyncAction
    ingredient: IngredientTag


class IngredientSyncRequest(BaseModel):
    user_id: UUID
    sync_items: List[IngredientSyncItem]
    sync_timestamp: datetime = Field(default_factory=datetime.now)

    @field_validator("sync_items", mode="before")
    @classmethod
    def validate_sync_items(cls, v: List) -> List:
        if not isinstance(v, list) or len(v) == 0:
            raise ValueError("sync_items must be a non-empty list")
        return v


class IngredientSyncResponse(BaseModel):
    user_id: UUID
    success: bool
    synced_count: int
    errors: List[str] = Field(default_factory=list)
    current_ingredients: List[IngredientTag]
