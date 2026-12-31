from datetime import date

from fastapi import FastAPI
from pydantic import BaseModel, model_validator

app = FastAPI()


class BookingRequest(BaseModel):
    start_date: date
    end_date: date
    guests: int
    max_guests: int

    @model_validator(mode="after")
    def validate_dates(self):

        if self.end_date <= self.start_date:
            raise ValueError("End date must be after start date")
        if self.guests < 1:
            raise ValueError("Guests must be at least 1")
        if self.guests > self.max_guests:
            raise ValueError("Guests must not exceed max_guests")
        return self


@app.post("/bookings")
async def create_booking(booking: BookingRequest):
    return {
        "message": "Booking created",
        "booking": booking.model_dump()
    }
