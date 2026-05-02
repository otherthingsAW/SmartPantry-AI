from fastapi import FastAPI
from app.routers import ingredients, calendar, health_profile

app = FastAPI(
    title="SmartPantry AI API",
    version="0.1.0",
    description="A modular web planner that utilizes LLMs to generate tailored weekly meal plans"
)

app.include_router(ingredients.router, prefix="/api/v1", tags=["ingredients"])
app.include_router(calendar.router, prefix="/api/v1", tags=["calendar"])
app.include_router(health_profile.router, prefix="/api/v1", tags=["health-profile"])


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
