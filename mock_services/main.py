"""
Mock microservice — run one service per container via SERVICE_NAME env.

Example: SERVICE_NAME=users uvicorn mock_services.main:app --port 8002
"""

import os
from typing import Any

from fastapi import FastAPI, HTTPException

SERVICE_NAME = os.getenv("SERVICE_NAME", "auth")
PORT = int(os.getenv("PORT", "8001"))

app = FastAPI(title=f"Mock {SERVICE_NAME} service", version="0.1.0")

# In-memory fixtures per service
_FIXTURES: dict[str, dict[str, Any]] = {
    "auth": {
        "/api/v1/login": {"token": "mock-auth-token", "service": "auth"},
    },
    "users": {
        "users": [
            {"id": 1, "email": "alice@example.com", "name": "Alice"},
            {"id": 2, "email": "bob@example.com", "name": "Bob"},
        ],
    },
    "courses": {
        "courses": [
            {"id": 1, "title": "FastAPI Fundamentals", "price": 49.99},
            {"id": 2, "title": "System Design 101", "price": 79.99},
        ],
    },
    "payments": {
        "payments": [
            {"id": 1, "user_id": 1, "amount": 49.99, "status": "completed"},
        ],
    },
    "notifications": {
        "notifications": [
            {"id": 1, "user_id": 1, "message": "Welcome to the platform!"},
        ],
    },
}


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "service": SERVICE_NAME}


# --- Auth ---
@app.post("/api/v1/login")
async def auth_login(body: dict[str, Any]) -> dict[str, Any]:
    return {"access_token": "mock-from-auth-service", "email": body.get("email")}


# --- Users ---
@app.get("/api/v1/users")
async def list_users() -> dict[str, Any]:
    return {"data": _FIXTURES["users"]["users"]}


@app.get("/api/v1/users/{user_id}")
async def get_user(user_id: int) -> dict[str, Any]:
    for user in _FIXTURES["users"]["users"]:
        if user["id"] == user_id:
            return {"data": user}
    raise HTTPException(status_code=404, detail="User not found")


@app.get("/api/v1/profile")
async def profile() -> dict[str, Any]:
    return {"data": {"id": 1, "email": "alice@example.com", "bio": "Gateway learner"}}


# --- Courses ---
@app.get("/api/v1/courses")
async def list_courses() -> dict[str, Any]:
    return {"data": _FIXTURES["courses"]["courses"]}


@app.get("/api/v1/courses/{course_id}")
async def get_course(course_id: int) -> dict[str, Any]:
    for course in _FIXTURES["courses"]["courses"]:
        if course["id"] == course_id:
            return {"data": course}
    raise HTTPException(status_code=404, detail="Course not found")


# --- Payments ---
@app.get("/api/v1/payments")
async def list_payments() -> dict[str, Any]:
    return {"data": _FIXTURES["payments"]["payments"]}


# --- Notifications ---
@app.get("/api/v1/notifications")
async def list_notifications() -> dict[str, Any]:
    return {"data": _FIXTURES["notifications"]["notifications"]}
