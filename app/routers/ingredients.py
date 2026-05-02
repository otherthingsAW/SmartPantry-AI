from typing import Dict, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.schemas.ingredients import (
    IngredientSyncRequest,
    IngredientSyncResponse,
    IngredientTag,
    IngredientSyncAction,
)

router = APIRouter()

user_ingredients: Dict[UUID, List[IngredientTag]] = {}


@router.post(
    "/ingredients/sync",
    response_model=IngredientSyncResponse,
    status_code=status.HTTP_200_OK,
)
async def sync_ingredients(request: IngredientSyncRequest) -> IngredientSyncResponse:
    user_id = request.user_id
    errors: List[str] = []
    synced_count = 0

    if user_id not in user_ingredients:
        user_ingredients[user_id] = []

    current_ingredients = user_ingredients[user_id]
    ingredient_map = {ing.id: ing for ing in current_ingredients}

    for item in request.sync_items:
        try:
            if item.action == IngredientSyncAction.ADD:
                if item.ingredient.id in ingredient_map:
                    raise ValueError(f"Ingredient with id {item.ingredient.id} already exists")
                ingredient_map[item.ingredient.id] = item.ingredient
                synced_count += 1

            elif item.action == IngredientSyncAction.UPDATE:
                if item.ingredient.id not in ingredient_map:
                    raise ValueError(f"Ingredient with id {item.ingredient.id} not found")
                ingredient_map[item.ingredient.id] = item.ingredient
                synced_count += 1

            elif item.action == IngredientSyncAction.DELETE:
                if item.ingredient.id not in ingredient_map:
                    raise ValueError(f"Ingredient with id {item.ingredient.id} not found")
                del ingredient_map[item.ingredient.id]
                synced_count += 1

        except ValueError as e:
            errors.append(str(e))

    user_ingredients[user_id] = list(ingredient_map.values())

    return IngredientSyncResponse(
        user_id=user_id,
        success=len(errors) == 0,
        synced_count=synced_count,
        errors=errors,
        current_ingredients=user_ingredients[user_id],
    )


@router.get(
    "/ingredients/{user_id}",
    response_model=List[IngredientTag],
    status_code=status.HTTP_200_OK,
)
async def get_ingredients(user_id: UUID) -> List[IngredientTag]:
    if user_id not in user_ingredients:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No ingredients found for user {user_id}",
        )
    return user_ingredients[user_id]
