
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.supabase_client import supabase


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> User:

    # 1. Ensure the request contains a Bearer token.
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = credentials.credentials

    # 2. Verify the token through Supabase.
    try:
        response = supabase.auth.get_claims(access_token)

        if isinstance(response, dict):
            claims = response.get("claims", response)
        else:
            claims = response.claims

        if not isinstance(claims, dict):
            raise ValueError("Invalid claims response.")

        supabase_user_id = UUID(claims["sub"])
        email = claims.get("email")

        if not email:
            raise ValueError("Email claim missing.")

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 3. Find the corresponding local user.
    user = db.get(User, supabase_user_id)

    if user is None:
        # Prevent associating an existing account with a different
        # Supabase identity just because the email matches.
        email_owner = db.scalar(
            select(User).where(User.email == email)
        )

        if email_owner is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already associated with another account.",
            )

        user = User(
            id=supabase_user_id,
            email=email,
        )

        db.add(user)

        try:
            db.commit()
            db.refresh(user)

        except IntegrityError:
            db.rollback()

            # Another concurrent request may have created the user.
            user = db.get(User, supabase_user_id)

            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Unable to create local user account.",
                )

    else:
        # Synchronize the email if the user changed it in Supabase.
        if user.email != email:
            email_owner = db.scalar(
                select(User).where(
                    User.email == email,
                    User.id != supabase_user_id,
                )
            )

            if email_owner is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email is already associated with another account.",
                )

            user.email = email
            db.commit()
            db.refresh(user)

    return user
