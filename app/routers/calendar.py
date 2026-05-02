from datetime import date
from typing import Dict, List, Optional, Tuple
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.schemas.calendar import (
    CalendarCell,
    CalendarUpdateRequest,
    CalendarUpdateResponse,
    CalendarUpdateType,
    DayOfWeek,
    MealSlot,
    WeeklyCalendar,
)

router = APIRouter()

UserCalendarKey = Tuple[UUID, date]
user_calendars: Dict[UserCalendarKey, WeeklyCalendar] = {}


def _create_empty_calendar(week_start: date) -> WeeklyCalendar:
    cells: List[CalendarCell] = []
    for day in DayOfWeek:
        for slot in MealSlot:
            cells.append(CalendarCell(day=day, slot=slot, recipe=None))
    return WeeklyCalendar(week_start_date=week_start, cells=cells)


def _find_cell(calendar: WeeklyCalendar, day: DayOfWeek, slot: MealSlot) -> CalendarCell:
    for cell in calendar.cells:
        if cell.day == day and cell.slot == slot:
            return cell
    raise ValueError(f"Cell not found: {day.value}/{slot.value}")


def _get_or_create_calendar(user_id: UUID, week_start: date) -> WeeklyCalendar:
    key = (user_id, week_start)
    if key not in user_calendars:
        user_calendars[key] = _create_empty_calendar(week_start)
    return user_calendars[key]


@router.post(
    "/calendar/update",
    response_model=CalendarUpdateResponse,
    status_code=status.HTTP_200_OK,
)
async def update_calendar(request: CalendarUpdateRequest) -> CalendarUpdateResponse:
    user_id = request.user_id
    week_start = request.week_start_date
    errors: List[str] = []
    updated_cells: List[CalendarCell] = []

    try:
        calendar = _get_or_create_calendar(user_id, week_start)

        if request.update_type == CalendarUpdateType.FULL_RESYNC:
            if request.full_calendar is None:
                raise ValueError("full_calendar is required for full_resync")
            
            key = (user_id, week_start)
            user_calendars[key] = request.full_calendar
            updated_cells = list(request.full_calendar.cells)

        elif request.update_type == CalendarUpdateType.MOVE:
            if request.source_cell is None or request.target_cell is None:
                raise ValueError("source_cell and target_cell required for move")
            
            source_day = DayOfWeek(request.source_cell["day"])
            source_slot = MealSlot(request.source_cell["slot"])
            target_day = DayOfWeek(request.target_cell["day"])
            target_slot = MealSlot(request.target_cell["slot"])

            source_cell = _find_cell(calendar, source_day, source_slot)
            target_cell = _find_cell(calendar, target_day, target_slot)

            if source_cell.recipe is None:
                raise ValueError("Source cell has no recipe to move")
            
            if target_cell.is_locked:
                raise ValueError("Cannot move recipe to locked cell")

            target_cell.recipe = source_cell.recipe
            source_cell.recipe = None
            updated_cells = [source_cell, target_cell]

        elif request.update_type == CalendarUpdateType.ADD:
            if request.target_cell is None or request.recipe is None:
                raise ValueError("target_cell and recipe required for add")
            
            target_day = DayOfWeek(request.target_cell["day"])
            target_slot = MealSlot(request.target_cell["slot"])

            target_cell = _find_cell(calendar, target_day, target_slot)
            
            if target_cell.recipe is not None:
                raise ValueError("Target cell already has a recipe - use replace instead")
            
            if target_cell.is_locked:
                raise ValueError("Cannot add recipe to locked cell")

            target_cell.recipe = request.recipe
            updated_cells = [target_cell]

        elif request.update_type == CalendarUpdateType.REPLACE:
            if request.target_cell is None or request.recipe is None:
                raise ValueError("target_cell and recipe required for replace")
            
            target_day = DayOfWeek(request.target_cell["day"])
            target_slot = MealSlot(request.target_cell["slot"])

            target_cell = _find_cell(calendar, target_day, target_slot)
            
            if target_cell.is_locked:
                raise ValueError("Cannot replace recipe in locked cell")

            target_cell.recipe = request.recipe
            updated_cells = [target_cell]

        elif request.update_type == CalendarUpdateType.REMOVE:
            if request.target_cell is None:
                raise ValueError("target_cell required for remove")
            
            target_day = DayOfWeek(request.target_cell["day"])
            target_slot = MealSlot(request.target_cell["slot"])

            target_cell = _find_cell(calendar, target_day, target_slot)
            
            if target_cell.is_locked:
                raise ValueError("Cannot remove recipe from locked cell")

            target_cell.recipe = None
            updated_cells = [target_cell]

    except ValueError as e:
        errors.append(str(e))

    return CalendarUpdateResponse(
        user_id=user_id,
        success=len(errors) == 0,
        update_type=request.update_type,
        week_start_date=week_start,
        updated_cells=updated_cells,
        errors=errors,
    )


@router.get(
    "/calendar/{user_id}/{week_start}",
    response_model=WeeklyCalendar,
    status_code=status.HTTP_200_OK,
)
async def get_calendar(user_id: UUID, week_start: date) -> WeeklyCalendar:
    key = (user_id, week_start)
    if key not in user_calendars:
        return _create_empty_calendar(week_start)
    return user_calendars[key]
