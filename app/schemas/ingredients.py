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
    name: str = Field(..., min_length=1, max_length=100)
    quantity: Optional[float] = Field(None, ge=0)
    unit: Optional[IngredientUnit] = None
    category: Optional[str] = Field(None, max_length=50)
    expiry_date: Optional[datetime] = None
    added_at: datetime = Field(default_factory=datetime.now)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Ingredient name cannot be empty or whitespace")
        return stripped

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v < 0:
            raise ValueError("Quantity cannot be negative")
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
    sync_items: List[IngredientSyncItem] = Field(..., min_length=1)
    sync_timestamp: datetime = Field(default_factory=datetime.now)


class IngredientSyncResponse(BaseModel):
    user_id: UUID
    success: bool
    synced_count: int
    errors: List[str] = Field(default_factory=list)
    current_ingredients: List[IngredientTag]
