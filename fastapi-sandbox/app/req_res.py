from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()


# Request model
class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    age: int = Field(gt=0, lt=120)
    city: str


# Response model
class UserResponse(BaseModel):
    id: int
    name: str
    age: int
    city: str


# In-memory storage
users = []
next_user_id = 1


# 1. Create user
@app.post("/users", response_model=UserResponse, status_code=201)
async def create_user(user: UserCreate):
    global next_user_id

    new_user = {
        "id": next_user_id,
        **user.model_dump()
    }

    users.append(new_user)
    next_user_id += 1

    return new_user


# 2. Get all users
@app.get("/users", response_model=list[UserResponse])
async def get_users():
    return users


# 3. Get user by ID
@app.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int):
    for user in users:
        if user["id"] == user_id:
            return user

    raise HTTPException(status_code=404, detail="User not found")


# 4. Update user
@app.put("/users/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user: UserCreate):
    for existing_user in users:
        if existing_user["id"] == user_id:
            existing_user.update(user.model_dump())
            return existing_user

    raise HTTPException(status_code=404, detail="User not found")


# 5. Delete user
@app.delete("/users/{user_id}")
async def delete_user(user_id: int):
    for index, user in enumerate(users):
        if user["id"] == user_id:
            users.pop(index)
            return {"message": "User deleted"}

    raise HTTPException(status_code=404, detail="User not found")
