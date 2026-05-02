from datetime import date, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.calendar import (
    CalendarCell,
    CalendarUpdateRequest,
    CalendarUpdateType,
    DayOfWeek,
    MealSlot,
    RecipeCard,
    WeeklyCalendar,
)


def get_validation_msg(exc_info: pytest.ExceptionInfo) -> str:
    errors = exc_info.value.errors()
    if errors and "msg" in errors[0]:
        return errors[0]["msg"]
    return str(exc_info.value)


class TestRecipeCardValidation:
    def test_valid_recipe_card(self):
        recipe = RecipeCard(
            id=uuid4(),
            title="Pasta Carbonara",
            description="Classic Italian pasta dish",
            prep_time_minutes=15,
            cook_time_minutes=20,
            servings=4,
            tags=["Italian", "Pasta", "Quick"],
            difficulty="medium",
        )
        assert recipe.title == "Pasta Carbonara"
        assert recipe.prep_time_minutes == 15
        assert recipe.servings == 4

    def test_valid_recipe_minimal(self):
        recipe = RecipeCard(
            id=uuid4(),
            title="Simple Salad",
        )
        assert recipe.title == "Simple Salad"
        assert recipe.prep_time_minutes is None

    def test_invalid_empty_title(self):
        with pytest.raises(ValidationError) as exc_info:
            RecipeCard(
                id=uuid4(),
                title="",
            )
        error_msg = get_validation_msg(exc_info)
        assert "Recipe title cannot be empty" in error_msg

    def test_invalid_whitespace_title(self):
        with pytest.raises(ValidationError) as exc_info:
            RecipeCard(
                id=uuid4(),
                title="   ",
            )
        error_msg = get_validation_msg(exc_info)
        assert "Recipe title cannot be empty" in error_msg

    def test_invalid_negative_prep_time(self):
        with pytest.raises(ValidationError):
            RecipeCard(
                id=uuid4(),
                title="Pasta",
                prep_time_minutes=-5,
            )

    def test_invalid_zero_servings(self):
        with pytest.raises(ValidationError):
            RecipeCard(
                id=uuid4(),
                title="Pasta",
                servings=0,
            )

    def test_invalid_difficulty(self):
        with pytest.raises(ValidationError):
            RecipeCard(
                id=uuid4(),
                title="Pasta",
                difficulty="expert",
            )

    def test_valid_difficulty_values(self):
        for diff in ["easy", "medium", "hard"]:
            recipe = RecipeCard(
                id=uuid4(),
                title="Test Recipe",
                difficulty=diff,
            )
            assert recipe.difficulty == diff


class TestCalendarCellValidation:
    def test_valid_empty_cell(self):
        cell = CalendarCell(
            day=DayOfWeek.MONDAY,
            slot=MealSlot.BREAKFAST,
            recipe=None,
        )
        assert cell.day == DayOfWeek.MONDAY
        assert cell.slot == MealSlot.BREAKFAST
        assert cell.recipe is None
        assert cell.is_locked is False

    def test_valid_cell_with_recipe(self):
        recipe = RecipeCard(id=uuid4(), title="Omelette")
        cell = CalendarCell(
            day=DayOfWeek.MONDAY,
            slot=MealSlot.BREAKFAST,
            recipe=recipe,
        )
        assert cell.recipe is not None
        assert cell.recipe.title == "Omelette"

    def test_valid_locked_cell_with_recipe(self):
        recipe = RecipeCard(id=uuid4(), title="Omelette")
        cell = CalendarCell(
            day=DayOfWeek.MONDAY,
            slot=MealSlot.BREAKFAST,
            recipe=recipe,
            is_locked=True,
        )
        assert cell.is_locked is True

    def test_invalid_locked_cell_without_recipe(self):
        with pytest.raises(ValidationError) as exc_info:
            CalendarCell(
                day=DayOfWeek.MONDAY,
                slot=MealSlot.BREAKFAST,
                recipe=None,
                is_locked=True,
            )
        error_msg = get_validation_msg(exc_info)
        assert "Locked cell must have a recipe assigned" in error_msg


class TestWeeklyCalendarValidation:
    def _create_valid_7x3_calendar(self, week_start: date) -> WeeklyCalendar:
        cells = []
        for day in DayOfWeek:
            for slot in MealSlot:
                cells.append(CalendarCell(day=day, slot=slot, recipe=None))
        return WeeklyCalendar(week_start_date=week_start, cells=cells)

    def test_valid_7x3_calendar(self):
        week_start = date(2026, 5, 6)
        calendar = self._create_valid_7x3_calendar(week_start)
        
        assert calendar.week_start_date == week_start
        assert len(calendar.cells) == 21
        
        expected_positions = set()
        for day in DayOfWeek:
            for slot in MealSlot:
                expected_positions.add((day.value, slot.value))
        
        actual_positions = {(cell.day.value, cell.slot.value) for cell in calendar.cells}
        assert actual_positions == expected_positions

    def test_invalid_missing_cells(self):
        week_start = date(2026, 5, 6)
        cells = []
        
        for day in DayOfWeek:
            for slot in MealSlot:
                if not (day == DayOfWeek.MONDAY and slot == MealSlot.BREAKFAST):
                    cells.append(CalendarCell(day=day, slot=slot, recipe=None))
        
        with pytest.raises(ValidationError) as exc_info:
            WeeklyCalendar(week_start_date=week_start, cells=cells)
        
        error_msg = get_validation_msg(exc_info)
        assert "Invalid 7x3 grid structure" in error_msg

    def test_invalid_extra_cells(self):
        week_start = date(2026, 5, 6)
        cells = []
        
        for day in DayOfWeek:
            for slot in MealSlot:
                cells.append(CalendarCell(day=day, slot=slot, recipe=None))
        
        cells.append(CalendarCell(day=DayOfWeek.MONDAY, slot=MealSlot.BREAKFAST, recipe=None))
        
        with pytest.raises(ValidationError) as exc_info:
            WeeklyCalendar(week_start_date=week_start, cells=cells)
        
        error_msg = get_validation_msg(exc_info)
        assert "Invalid 7x3 grid structure" in error_msg

    def test_invalid_duplicate_cell_positions(self):
        week_start = date(2026, 5, 6)
        cells = []
        
        for day in DayOfWeek:
            for slot in MealSlot:
                cells.append(CalendarCell(day=day, slot=slot, recipe=None))
        
        cells[0] = CalendarCell(day=DayOfWeek.TUESDAY, slot=MealSlot.LUNCH, recipe=None)
        
        with pytest.raises(ValidationError) as exc_info:
            WeeklyCalendar(week_start_date=week_start, cells=cells)
        
        error_msg = get_validation_msg(exc_info)
        assert "Invalid 7x3 grid structure" in error_msg


class TestCalendarUpdateRequestValidation:
    def test_valid_full_resync_request(self):
        week_start = date(2026, 5, 6)
        cells = []
        for day in DayOfWeek:
            for slot in MealSlot:
                cells.append(CalendarCell(day=day, slot=slot, recipe=None))
        
        calendar = WeeklyCalendar(week_start_date=week_start, cells=cells)
        
        request = CalendarUpdateRequest(
            user_id=uuid4(),
            update_type=CalendarUpdateType.FULL_RESYNC,
            week_start_date=week_start,
            full_calendar=calendar,
        )
        
        assert request.update_type == CalendarUpdateType.FULL_RESYNC
        assert request.full_calendar is not None

    def test_invalid_full_resync_missing_calendar(self):
        with pytest.raises(ValidationError) as exc_info:
            CalendarUpdateRequest(
                user_id=uuid4(),
                update_type=CalendarUpdateType.FULL_RESYNC,
                week_start_date=date(2026, 5, 6),
                full_calendar=None,
            )
        
        error_msg = get_validation_msg(exc_info)
        assert "full_calendar is required for full_resync" in error_msg

    def test_invalid_full_resync_mismatched_week_date(self):
        week_start1 = date(2026, 5, 6)
        week_start2 = date(2026, 5, 13)
        
        cells = []
        for day in DayOfWeek:
            for slot in MealSlot:
                cells.append(CalendarCell(day=day, slot=slot, recipe=None))
        
        calendar = WeeklyCalendar(week_start_date=week_start1, cells=cells)
        
        with pytest.raises(ValidationError) as exc_info:
            CalendarUpdateRequest(
                user_id=uuid4(),
                update_type=CalendarUpdateType.FULL_RESYNC,
                week_start_date=week_start2,
                full_calendar=calendar,
            )
        
        error_msg = get_validation_msg(exc_info)
        assert "must match request week_start_date" in error_msg

    def test_valid_move_request(self):
        request = CalendarUpdateRequest(
            user_id=uuid4(),
            update_type=CalendarUpdateType.MOVE,
            week_start_date=date(2026, 5, 6),
            source_cell={"day": "monday", "slot": "breakfast"},
            target_cell={"day": "tuesday", "slot": "lunch"},
        )
        
        assert request.update_type == CalendarUpdateType.MOVE
        assert request.source_cell == {"day": "monday", "slot": "breakfast"}
        assert request.target_cell == {"day": "tuesday", "slot": "lunch"}

    def test_invalid_move_missing_source(self):
        with pytest.raises(ValidationError) as exc_info:
            CalendarUpdateRequest(
                user_id=uuid4(),
                update_type=CalendarUpdateType.MOVE,
                week_start_date=date(2026, 5, 6),
                target_cell={"day": "tuesday", "slot": "lunch"},
            )
        
        error_msg = get_validation_msg(exc_info)
        assert "source_cell and target_cell are required" in error_msg

    def test_invalid_cell_invalid_day(self):
        with pytest.raises(ValidationError) as exc_info:
            CalendarUpdateRequest(
                user_id=uuid4(),
                update_type=CalendarUpdateType.MOVE,
                week_start_date=date(2026, 5, 6),
                source_cell={"day": "invalid_day", "slot": "breakfast"},
                target_cell={"day": "tuesday", "slot": "lunch"},
            )
        
        error_msg = get_validation_msg(exc_info)
        assert "Invalid day value" in error_msg

    def test_invalid_cell_invalid_slot(self):
        with pytest.raises(ValidationError) as exc_info:
            CalendarUpdateRequest(
                user_id=uuid4(),
                update_type=CalendarUpdateType.MOVE,
                week_start_date=date(2026, 5, 6),
                source_cell={"day": "monday", "slot": "invalid_slot"},
                target_cell={"day": "tuesday", "slot": "lunch"},
            )
        
        error_msg = get_validation_msg(exc_info)
        assert "Invalid slot value" in error_msg

    def test_valid_add_request(self):
        recipe = RecipeCard(id=uuid4(), title="Pasta")
        
        request = CalendarUpdateRequest(
            user_id=uuid4(),
            update_type=CalendarUpdateType.ADD,
            week_start_date=date(2026, 5, 6),
            target_cell={"day": "monday", "slot": "dinner"},
            recipe=recipe,
        )
        
        assert request.update_type == CalendarUpdateType.ADD
        assert request.recipe is not None

    def test_invalid_add_missing_recipe(self):
        with pytest.raises(ValidationError) as exc_info:
            CalendarUpdateRequest(
                user_id=uuid4(),
                update_type=CalendarUpdateType.ADD,
                week_start_date=date(2026, 5, 6),
                target_cell={"day": "monday", "slot": "dinner"},
                recipe=None,
            )
        
        error_msg = get_validation_msg(exc_info)
        assert "recipe is required for add/replace" in error_msg

    def test_valid_remove_request(self):
        request = CalendarUpdateRequest(
            user_id=uuid4(),
            update_type=CalendarUpdateType.REMOVE,
            week_start_date=date(2026, 5, 6),
            target_cell={"day": "monday", "slot": "dinner"},
        )
        
        assert request.update_type == CalendarUpdateType.REMOVE
