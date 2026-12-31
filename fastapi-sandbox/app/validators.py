from fastapi import FastAPI
from pydantic import BaseModel, EmailStr, Field, field_validator

app = FastAPI()


class UserCreate(BaseModel):
    name: str = Field(min_length=2)
    age: int = Field(gt=0)
    email: EmailStr
    password: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str):
        if " " in value:
            raise ValueError("Name cannot contain spaces")

        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str):
        if not value.endswith("@company.com"):
            raise ValueError("Only company emails are allowed")
        lower_val = value.lower()
        return lower_val

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str):
        if " " in value:
            raise ValueError("Password cannot contain spaces.")
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if not any(ch.isupper() for ch in value):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(ch.isdigit() for ch in value):
            raise ValueError("Password must contain at least one one digit")
        return value


@app.post("/users")
async def create_user(user: UserCreate):
    return {"message": "User created", "user": user.model_dump()}
