from datetime import datetime, date
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID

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


class RecipeCard(BaseModel):
    id: UUID
    title: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    prep_time_minutes: Optional[int] = None
    cook_time_minutes: Optional[int] = None
    servings: Optional[int] = None
    tags: List[str] = Field(default_factory=list)
    difficulty: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)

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

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Description must be a string")
        if len(v) > 1000:
            raise ValueError("Description exceeds maximum length of 1000 characters")
        return v

    @field_validator("image_url", mode="before")
    @classmethod
    def validate_image_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Image URL must be a string")
        if len(v) > 500:
            raise ValueError("Image URL exceeds maximum length of 500 characters")
        return v

    @field_validator("difficulty", mode="before")
    @classmethod
    def validate_difficulty(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Difficulty must be a string")
        if v not in ("easy", "medium", "hard"):
            raise ValueError("Difficulty must be one of: 'easy', 'medium', 'hard'")
        return v

    @model_validator(mode="after")
    def validate_times(self) -> "RecipeCard":
        if self.prep_time_minutes is not None and self.prep_time_minutes < 0:
            raise ValueError("Prep time cannot be negative")
        if self.cook_time_minutes is not None and self.cook_time_minutes < 0:
            raise ValueError("Cook time cannot be negative")
        if self.servings is not None and self.servings < 1:
            raise ValueError("Servings must be at least 1")
        return self


class CalendarCell(BaseModel):
    day: DayOfWeek
    slot: MealSlot
    recipe: Optional[RecipeCard] = None
    notes: Optional[str] = None
    is_locked: bool = False

    @field_validator("notes", mode="before")
    @classmethod
    def validate_notes(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Notes must be a string")
        if len(v) > 500:
            raise ValueError("Notes exceeds maximum length of 500 characters")
        return v

    @model_validator(mode="after")
    def validate_locked_cell(self) -> "CalendarCell":
        if self.is_locked and self.recipe is None:
            raise ValueError("Locked cell must have a recipe assigned")
        return self


class WeeklyCalendar(BaseModel):
    week_start_date: date
    cells: List[CalendarCell]

    @model_validator(mode="before")
    @classmethod
    def validate_7x3_grid_structure(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        
        cells = data.get("cells", [])
        
        if not isinstance(cells, list):
            raise ValueError("Invalid 7x3 grid structure. cells must be a list")
        
        if len(cells) != 21:
            raise ValueError(f"Invalid 7x3 grid structure. Expected exactly 21 cells, got {len(cells)}")
        
        return data

    @model_validator(mode="after")
    def validate_7x3_grid_positions(self) -> "WeeklyCalendar":
        days = list(DayOfWeek)
        slots = list(MealSlot)
        
        expected_positions = {(day.value, slot.value) for day in days for slot in slots}
        actual_positions = {(cell.day.value, cell.slot.value) for cell in self.cells}
        
        if actual_positions != expected_positions:
            missing = expected_positions - actual_positions
            extra = actual_positions - expected_positions
            errors = []
            if missing:
                errors.append(f"Missing cells: {missing}")
            if extra:
                errors.append(f"Unexpected cells: {extra}")
            raise ValueError(f"Invalid 7x3 grid structure. {'; '.join(errors)}")
        
        return self


class CalendarUpdateType(str, Enum):
    MOVE = "move"
    ADD = "add"
    REMOVE = "remove"
    REPLACE = "replace"
    FULL_RESYNC = "full_resync"


class CalendarUpdateRequest(BaseModel):
    user_id: UUID
    update_type: CalendarUpdateType
    week_start_date: date
    full_calendar: Optional[WeeklyCalendar] = None
    source_cell: Optional[Dict[str, str]] = None
    target_cell: Optional[Dict[str, str]] = None
    recipe: Optional[RecipeCard] = None
    sync_timestamp: datetime = Field(default_factory=datetime.now)

    @model_validator(mode="after")
    def validate_update_structure(self) -> "CalendarUpdateRequest":
        if self.update_type == CalendarUpdateType.FULL_RESYNC:
            if self.full_calendar is None:
                raise ValueError("full_calendar is required for full_resync update")
            if self.full_calendar.week_start_date != self.week_start_date:
                raise ValueError("full_calendar week_start_date must match request week_start_date")
        
        elif self.update_type == CalendarUpdateType.MOVE:
            if self.source_cell is None or self.target_cell is None:
                raise ValueError("source_cell and target_cell are required for move update")
            self._validate_cell_position(self.source_cell, "source_cell")
            self._validate_cell_position(self.target_cell, "target_cell")
        
        elif self.update_type in [CalendarUpdateType.ADD, CalendarUpdateType.REPLACE]:
            if self.target_cell is None:
                raise ValueError("target_cell is required for add/replace update")
            if self.recipe is None:
                raise ValueError("recipe is required for add/replace update")
            self._validate_cell_position(self.target_cell, "target_cell")
        
        elif self.update_type == CalendarUpdateType.REMOVE:
            if self.target_cell is None:
                raise ValueError("target_cell is required for remove update")
            self._validate_cell_position(self.target_cell, "target_cell")
        
        return self

    def _validate_cell_position(self, cell: Dict[str, str], field_name: str) -> None:
        if "day" not in cell or "slot" not in cell:
            raise ValueError(f"{field_name} must contain 'day' and 'slot' keys")
        
        try:
            DayOfWeek(cell["day"])
        except ValueError:
            raise ValueError(f"Invalid day value in {field_name}: {cell['day']}")
        
        try:
            MealSlot(cell["slot"])
        except ValueError:
            raise ValueError(f"Invalid slot value in {field_name}: {cell['slot']}")


class CalendarUpdateResponse(BaseModel):
    user_id: UUID
    success: bool
    update_type: CalendarUpdateType
    week_start_date: date
    updated_cells: List[CalendarCell]
    errors: List[str] = Field(default_factory=list)
