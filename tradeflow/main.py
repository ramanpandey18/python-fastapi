from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field 

app = FastAPI(
    title = "TradeFlow API",
    description = "Trading Order Management and Execution Service",
)

# ---------------------------------------------------------
# Request model
# ---------------------------------------------------------

class CreateOrderRequest(BaseModel):
    symbol : str = Field(..., min_length = 1)
    side: Literal["BUY", "SELL"]
    quantity: float = Field(..., gt = 0)
    price: float | None = Field(default = None, gt = 0)

# ---------------------------------------------------------
# In-memory storage
# ---------------------------------------------------------
orders = []
next_order_id = 1

# ---------------------------------------------------------
# Health / root
# ---------------------------------------------------------
@app.get("/")
def root():
    return {
        "message": "TradeFlow API",
        "description": "Trading Order Management and Execution Service",
    }

# ---------------------------------------------------------
# Create order
# ---------------------------------------------------------
@app.post("/orders")
def create_order(order: CreateOrderRequest):
    global next_order_id
    order = {
        "id" : next_order_id,
        "side": order.side,
        "quantity": order.quantity,
        "price": order.price,
        "status": "NEW"
    }
    next_order_id += 1
    orders.append(order)
    return order


# ---------------------------------------------------------
# Get all orders
# ---------------------------------------------------------
@app.get("/orders")
def get_orders():
    return orders

# ---------------------------------------------------------
# Get order by ID
# ---------------------------------------------------------
@app.get("/orders/{id}")
def get_order(order_id: int):
    for order in orders:
        if order["id"] == order_id:
            return order
            break
    raise HTTPException(
        status_code=404,
        detail="Order not found"
    )
