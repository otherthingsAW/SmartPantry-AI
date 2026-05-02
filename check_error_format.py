import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from pydantic import ValidationError
from uuid import uuid4

print("=" * 60)
print("Checking ValidationError format")
print("=" * 60)

# Test 1: IngredientTag with empty name
from app.schemas.ingredients import IngredientTag

print("\n--- Test: IngredientTag with empty name ---")
try:
    IngredientTag(id=uuid4(), name="")
except ValidationError as e:
    print(f"str(e):")
    print(repr(str(e)))
    print()
    print(f"e.errors():")
    for err in e.errors():
        print(f"  {err}")
        print(f"    type: {err.get('type')}")
        print(f"    msg: {err.get('msg')}")

# Test 2: RecipeCard with empty title
from app.schemas.calendar import RecipeCard

print("\n--- Test: RecipeCard with empty title ---")
try:
    RecipeCard(id=uuid4(), title="")
except ValidationError as e:
    print(f"str(e):")
    print(repr(str(e)))
    print()
    print(f"e.errors():")
    for err in e.errors():
        print(f"  {err}")

# Test 3: IngredientTag with negative quantity
print("\n--- Test: IngredientTag with negative quantity (Field constraint) ---")
try:
    IngredientTag(id=uuid4(), name="Test", quantity=-5.0)
except ValidationError as e:
    print(f"str(e):")
    print(repr(str(e)))
    print()
    print(f"e.errors():")
    for err in e.errors():
        print(f"  {err}")

# Test 4: WeeklyCalendar missing cells
from app.schemas.calendar import (
    WeeklyCalendar,
    CalendarCell,
    DayOfWeek,
    MealSlot,
)
from datetime import date

print("\n--- Test: WeeklyCalendar missing cell ---")
try:
    week_start = date(2026, 5, 6)
    cells = []
    for day in DayOfWeek:
        for slot in MealSlot:
            if not (day == DayOfWeek.MONDAY and slot == MealSlot.BREAKFAST):
                cells.append(CalendarCell(day=day, slot=slot, recipe=None))
    
    WeeklyCalendar(week_start_date=week_start, cells=cells)
except ValidationError as e:
    print(f"str(e):")
    print(repr(str(e)))
    print()
    print(f"e.errors():")
    for err in e.errors():
        print(f"  {err}")

print("\n" + "=" * 60)
print("Done")
print("=" * 60)
