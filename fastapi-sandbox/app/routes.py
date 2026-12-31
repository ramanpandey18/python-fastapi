from fastapi import FastAPI

app = FastAPI()


# In-memory users
users = [
    {"id": 1, "name": "Alice", "age": 25, "city": "Delhi"},
    {"id": 2, "name": "Bob", "age": 30, "city": "Pune"},
    {"id": 3, "name": "Charlie", "age": 28, "city": "Delhi"},
    {"id": 4, "name": "David", "age": 35, "city": "Pune"},
]


# 1. GET: Fetch all users with pagination and optional filters
@app.get("/users")
async def get_users(
    skip: int = 0,
    limit: int = 10,
    city: str | None = None,
):
    result = users

    if city:
        result = [
            user for user in result
            if user["city"].lower() == city.lower()
        ]

    return {
        "total": len(result),
        "skip": skip,
        "limit": limit,
        "users": result[skip:skip + limit],
    }


# 2. GET: Fetch one user using path parameter
@app.get("/users/{user_id}")
async def get_user(user_id: int):
    for user in users:
        if user["id"] == user_id:
            return user

    return {"message": "User not found"}


# 3. POST: Create a user
@app.post("/users")
async def create_user():
    return {"message": "User created"}


# 4. PUT: Update a user
@app.put("/users/{user_id}")
async def update_user(user_id: int):
    return {"message": f"User {user_id} updated"}


# 5. DELETE: Delete a user
@app.delete("/users/{user_id}")
async def delete_user(user_id: int):
    return {"message": f"User {user_id} deleted"}
