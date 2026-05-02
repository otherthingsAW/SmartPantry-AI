from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.ingredients import (
    IngredientTag,
    IngredientUnit,
    IngredientSyncAction,
    IngredientSyncItem,
    IngredientSyncRequest,
)


def get_validation_msg(exc_info: pytest.ExceptionInfo) -> str:
    errors = exc_info.value.errors()
    if errors and "msg" in errors[0]:
        return errors[0]["msg"]
    return str(exc_info.value)


class TestIngredientTagValidation:
    def test_valid_ingredient_tag(self):
        tag = IngredientTag(
            id=uuid4(),
            name="Tomato",
            quantity=500.0,
            unit=IngredientUnit.GRAM,
            category="Vegetable",
            expiry_date=datetime.now() + timedelta(days=7),
        )
        assert tag.name == "Tomato"
        assert tag.quantity == 500.0
        assert tag.unit == IngredientUnit.GRAM

    def test_valid_ingredient_with_minimal_fields(self):
        tag = IngredientTag(
            id=uuid4(),
            name="Eggs",
        )
        assert tag.name == "Eggs"
        assert tag.quantity is None
        assert tag.unit is None

    def test_invalid_empty_name(self):
        with pytest.raises(ValidationError) as exc_info:
            IngredientTag(
                id=uuid4(),
                name="",
            )
        error_msg = get_validation_msg(exc_info)
        assert "Ingredient name cannot be empty" in error_msg

    def test_invalid_whitespace_name(self):
        with pytest.raises(ValidationError) as exc_info:
            IngredientTag(
                id=uuid4(),
                name="   ",
            )
        error_msg = get_validation_msg(exc_info)
        assert "Ingredient name cannot be empty" in error_msg

    def test_invalid_negative_quantity(self):
        with pytest.raises(ValidationError) as exc_info:
            IngredientTag(
                id=uuid4(),
                name="Milk",
                quantity=-100.0,
            )
        error_msg = get_validation_msg(exc_info)
        assert "Quantity cannot be negative" in error_msg

    def test_name_stripping(self):
        tag = IngredientTag(
            id=uuid4(),
            name="  Chicken Breast  ",
        )
        assert tag.name == "Chicken Breast"

    def test_invalid_unit_value(self):
        with pytest.raises(ValidationError):
            IngredientTag(
                id=uuid4(),
                name="Milk",
                unit="invalid_unit",
            )


class TestIngredientSyncRequestValidation:
    def test_valid_sync_request(self):
        user_id = uuid4()
        ingredient = IngredientTag(id=uuid4(), name="Tomato")
        
        request = IngredientSyncRequest(
            user_id=user_id,
            sync_items=[
                IngredientSyncItem(
                    action=IngredientSyncAction.ADD,
                    ingredient=ingredient,
                )
            ],
        )
        
        assert request.user_id == user_id
        assert len(request.sync_items) == 1
        assert request.sync_items[0].action == IngredientSyncAction.ADD

    def test_invalid_empty_sync_items(self):
        with pytest.raises(ValidationError) as exc_info:
            IngredientSyncRequest(
                user_id=uuid4(),
                sync_items=[],
            )
        error_msg = get_validation_msg(exc_info)
        assert "non-empty list" in error_msg

    def test_invalid_action_value(self):
        with pytest.raises(ValidationError):
            IngredientSyncRequest(
                user_id=uuid4(),
                sync_items=[
                    IngredientSyncItem(
                        action="invalid_action",
                        ingredient=IngredientTag(id=uuid4(), name="Tomato"),
                    )
                ],
            )

    def test_valid_multiple_sync_items(self):
        user_id = uuid4()
        request = IngredientSyncRequest(
            user_id=user_id,
            sync_items=[
                IngredientSyncItem(
                    action=IngredientSyncAction.ADD,
                    ingredient=IngredientTag(id=uuid4(), name="Tomato"),
                ),
                IngredientSyncItem(
                    action=IngredientSyncAction.ADD,
                    ingredient=IngredientTag(id=uuid4(), name="Onion"),
                ),
                IngredientSyncItem(
                    action=IngredientSyncAction.DELETE,
                    ingredient=IngredientTag(id=uuid4(), name="Garlic"),
                ),
            ],
        )
        
        assert len(request.sync_items) == 3
        assert request.sync_items[0].action == IngredientSyncAction.ADD
        assert request.sync_items[1].action == IngredientSyncAction.ADD
        assert request.sync_items[2].action == IngredientSyncAction.DELETE
