from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.notification.models import (
    NotificationChannel,
    NotificationStatus,
)


class CreateUserRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=20)


class UserResponse(BaseModel):
    id: str
    name: str
    email: str | None
    phone: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateNotificationRequest(BaseModel):
    user_id: str = Field(min_length=1)
    event: str = Field(min_length=1, max_length=100)
    channel: NotificationChannel
    subject: str | None = Field(default=None, max_length=255)
    message: str = Field(min_length=1)

    # Same key = same logical request.
    #
    # This protects us from:
    # - client retries
    # - network retry
    # - user clicking submit twice
    # - API gateway retry
    idempotency_key: str = Field(
        min_length=1,
        max_length=100,
    )


class NotificationResponse(BaseModel):
    id: str
    status: NotificationStatus

    model_config = ConfigDict(from_attributes=True)


class NotificationDetailResponse(BaseModel):
    id: str
    idempotency_key: str
    user_id: str
    event: str
    channel: NotificationChannel
    subject: str | None
    message: str
    status: NotificationStatus
    retry_count: int
    max_retries: int
    next_retry_at: datetime | None
    created_at: datetime
    updated_at: datetime
    sent_at: datetime | None