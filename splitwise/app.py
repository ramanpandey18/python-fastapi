# FastAPI layer over main_1.py
# main_1.py is copied VERBATIM from ~/Documents/l-l-d/splitwise/main_1.py
# No logic changed, no issue fixed. This file only does:
# routing + request/response objects + JSON (de)serialization.

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from main import Expense

app = FastAPI(title="Splitwise")

# single in-memory object, same as expense = Expense() in main_1.py __main__
expense = Expense()


# ---- request object -------------------------------------------------------
# Pydantic: types only, no extra constraints.
# Wrong types / missing fields -> FastAPI returns 422 automatically.
# Stricter rules (amount > 0 etc.) are deliberately NOT added here,
# so addExpense() keeps its original behaviour (returns False / True).
class AddExpenseRequest(BaseModel):
    paidBy: str
    amount: float = Field(gt=0)
    participants: list[str] = Field(min_length=2)


class CreateUserRequest(BaseModel):
    name: str = Field(min_length=2, max_length=50)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Name must contain at least 2 characters")

        return value


# ---- 4 routes, 1 per method in main_1.py ----------------------------------


@app.post("/users")
def create_user(req: CreateUserRequest):
    user = expense.create_user(req.name)
    if user is None:
        raise HTTPException(status_code=400, detail="User already exists.")

    return {"id": user.id, "name": user.name, "balance": user.balance}


@app.post("/expenses")
def add_expense(req: AddExpenseRequest):
    # req is the validated JSON body: {"paidBy": 1, "amount": 400, "participants": [1,2,3,4]}
    success = expense.addExpense(req.paidBy, req.amount, req.participants)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid operation.")
    return {"success": success}


@app.get("/balances")
def show_balances():
    return expense.showBalances()


@app.get("/transactions/{user_id}")
def show_transactions(user_id: str):
    # user_id comes from the URL path, e.g. /transactions/1
    # str(...) only converts uuid -> JSON text; logic untouched.
    transactions = expense.showTransactions(user_id)
    return {"transactions": [str(t) for t in transactions]}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
