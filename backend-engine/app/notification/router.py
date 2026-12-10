from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.notification.producer import publish_notification
from app.notification.schemas import (
    CreateNotificationRequest,
    CreateUserRequest,
    NotificationDetailResponse,
    NotificationResponse,
    UserResponse,
)
from app.notification.service import notification_service


router = APIRouter(
    prefix="/api/v1",
    tags=["Notifications"],
)


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    request: CreateUserRequest,
    db: Session = Depends(get_db),
):
    return notification_service.create_user(
        db=db,
        request=request,
    )


@router.post(
    "/notifications",
    response_model=NotificationResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_notification(
    request: CreateNotificationRequest,
    db: Session = Depends(get_db),
):
    try:
        notification, already_exists = (
            notification_service.create_notification(
                db=db,
                request=request,
            )
        )

        # Duplicate request:
        # notification is already in RabbitMQ or may already
        # have been processed. Don't publish it again.
        if already_exists:
            return notification

        # New notification:
        # send work to RabbitMQ.
        publish_notification(
            notification.id
        )

        return notification

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


def build_notification_response(
    notification,
):
    """
    Convert the database model into the API representation.

    DB:
        notification_type_id

    API:
        event = ORDER_PLACED
    """

    return NotificationDetailResponse(
        id=notification.id,
        idempotency_key=notification.idempotency_key,
        user_id=notification.user_id,
        event=notification.notification_type.name,
        channel=notification.channel,
        subject=notification.subject,
        message=notification.message,
        status=notification.status,
        retry_count=notification.retry_count,
        max_retries=notification.max_retries,
        next_retry_at=notification.next_retry_at,
        created_at=notification.created_at,
        updated_at=notification.updated_at,
        sent_at=notification.sent_at,
    )


@router.get(
    "/notifications/{notification_id}",
    response_model=NotificationDetailResponse,
)
def get_notification(
    notification_id: str,
    db: Session = Depends(get_db),
):
    notification = notification_service.get_notification(
        db=db,
        notification_id=notification_id,
    )

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    return build_notification_response(
        notification
    )


@router.get(
    "/users/{user_id}/notifications",
    response_model=list[NotificationDetailResponse],
)
def list_user_notifications(
    user_id: str,
    db: Session = Depends(get_db),
):
    notifications = (
        notification_service.list_user_notifications(
            db=db,
            user_id=user_id,
        )
    )

    return [
        build_notification_response(notification)
        for notification in notifications
    ]
