from datetime import datetime
from typing import Dict, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.schemas.health_profile import (
    Allergen,
    AllergenCreate,
    AllergenUpdate,
    HealthProfileResponse,
    UserAllergensResponse,
    UserHealthProfile,
    UserHealthProfileCreate,
    UserHealthProfileUpdate,
)

router = APIRouter()

user_health_profiles: Dict[UUID, UserHealthProfile] = {}
user_allergens: Dict[UUID, List[Allergen]] = {}


@router.post(
    "/health-profile",
    response_model=UserHealthProfile,
    status_code=status.HTTP_201_CREATED,
)
async def create_health_profile(
    profile: UserHealthProfileCreate,
) -> UserHealthProfile:
    user_id = profile.user_id

    if user_id in user_health_profiles:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Health profile already exists for user {user_id}. Use PUT to update.",
        )

    now = datetime.now()
    new_profile = UserHealthProfile(
        user_id=user_id,
        height_cm=profile.height_cm,
        current_weight_kg=profile.current_weight_kg,
        target_weight_kg=profile.target_weight_kg,
        calorie_goal=profile.calorie_goal,
        protein_goal_g=profile.protein_goal_g,
        carb_goal_g=profile.carb_goal_g,
        fat_goal_g=profile.fat_goal_g,
        age=profile.age,
        gender=profile.gender,
        activity_level=profile.activity_level,
        dietary_restrictions=profile.dietary_restrictions,
        created_at=now,
        updated_at=now,
    )

    user_health_profiles[user_id] = new_profile

    if user_id not in user_allergens:
        user_allergens[user_id] = []

    return new_profile


@router.get(
    "/health-profile/{user_id}",
    response_model=HealthProfileResponse,
    status_code=status.HTTP_200_OK,
)
async def get_health_profile(user_id: UUID) -> HealthProfileResponse:
    if user_id not in user_health_profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No health profile found for user {user_id}",
        )

    profile = user_health_profiles[user_id]
    allergens = user_allergens.get(user_id, [])

    return HealthProfileResponse(
        profile=profile,
        allergens=allergens,
    )


@router.put(
    "/health-profile/{user_id}",
    response_model=UserHealthProfile,
    status_code=status.HTTP_200_OK,
)
async def update_health_profile(
    user_id: UUID,
    profile_update: UserHealthProfileUpdate,
) -> UserHealthProfile:
    if user_id not in user_health_profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No health profile found for user {user_id}",
        )

    existing_profile = user_health_profiles[user_id]
    update_data = profile_update.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(existing_profile, key, value)

    existing_profile.updated_at = datetime.now()

    return existing_profile


@router.delete(
    "/health-profile/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_health_profile(user_id: UUID) -> None:
    if user_id not in user_health_profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No health profile found for user {user_id}",
        )

    del user_health_profiles[user_id]

    if user_id in user_allergens:
        del user_allergens[user_id]


@router.post(
    "/health-profile/{user_id}/allergens",
    response_model=Allergen,
    status_code=status.HTTP_201_CREATED,
)
async def create_allergen(
    user_id: UUID,
    allergen: AllergenCreate,
) -> Allergen:
    if user_id not in user_health_profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No health profile found for user {user_id}",
        )

    if user_id not in user_allergens:
        user_allergens[user_id] = []

    existing_allergens = user_allergens[user_id]
    for a in existing_allergens:
        if a.name.lower() == allergen.name.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Allergen '{allergen.name}' already exists for user {user_id}",
            )

    now = datetime.now()
    new_allergen = Allergen(
        id=allergen.id,
        user_id=user_id,
        name=allergen.name,
        category=allergen.category,
        severity=allergen.severity,
        notes=allergen.notes,
        created_at=now,
        updated_at=now,
    )

    user_allergens[user_id].append(new_allergen)

    return new_allergen


@router.get(
    "/health-profile/{user_id}/allergens",
    response_model=UserAllergensResponse,
    status_code=status.HTTP_200_OK,
)
async def get_allergens(user_id: UUID) -> UserAllergensResponse:
    if user_id not in user_health_profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No health profile found for user {user_id}",
        )

    allergens = user_allergens.get(user_id, [])

    return UserAllergensResponse(
        user_id=user_id,
        allergens=allergens,
    )


@router.put(
    "/health-profile/{user_id}/allergens/{allergen_id}",
    response_model=Allergen,
    status_code=status.HTTP_200_OK,
)
async def update_allergen(
    user_id: UUID,
    allergen_id: UUID,
    allergen_update: AllergenUpdate,
) -> Allergen:
    if user_id not in user_health_profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No health profile found for user {user_id}",
        )

    if user_id not in user_allergens:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No allergens found for user {user_id}",
        )

    allergens = user_allergens[user_id]
    allergen_index = None

    for i, a in enumerate(allergens):
        if a.id == allergen_id:
            allergen_index = i
            break

    if allergen_index is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Allergen with id {allergen_id} not found",
        )

    existing_allergen = allergens[allergen_index]
    update_data = allergen_update.model_dump(exclude_unset=True)

    if "name" in update_data:
        new_name = update_data["name"]
        for i, a in enumerate(allergens):
            if i != allergen_index and a.name.lower() == new_name.lower():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Allergen '{new_name}' already exists for user {user_id}",
                )

    for key, value in update_data.items():
        setattr(existing_allergen, key, value)

    existing_allergen.updated_at = datetime.now()

    return existing_allergen


@router.delete(
    "/health-profile/{user_id}/allergens/{allergen_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_allergen(
    user_id: UUID,
    allergen_id: UUID,
) -> None:
    if user_id not in user_health_profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No health profile found for user {user_id}",
        )

    if user_id not in user_allergens:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No allergens found for user {user_id}",
        )

    allergens = user_allergens[user_id]
    allergen_index = None

    for i, a in enumerate(allergens):
        if a.id == allergen_id:
            allergen_index = i
            break

    if allergen_index is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Allergen with id {allergen_id} not found",
        )

    allergens.pop(allergen_index)
