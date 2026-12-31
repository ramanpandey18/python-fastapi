from fastapi import Depends, FastAPI

app = FastAPI()


# Dependency
def get_database():
    print("Creating database connection...")
    database = {"name": "MyDatabase"}

    try:
        yield database
    finally:
        print("Closing database connection...")


# Endpoint 1
@app.get("/users")
def get_users(db=Depends(get_database)):
    return {"message": "Fetching users", "database": db["name"]}


# Endpoint 2
@app.post("/users")
def create_user(db=Depends(get_database)):
    return {"message": "Creating user", "database": db["name"]}


# Endpoint 3
@app.delete("/users/{user_id}")
def delete_user(user_id: int, db=Depends(get_database)):
    return {"message": f"Deleting user {user_id}", "database": db["name"]}
