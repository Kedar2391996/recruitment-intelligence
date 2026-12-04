
import json
import os
import secrets

from dataclasses import dataclass
from pathlib import Path as FilePath
from typing import Annotated

from dotenv import load_dotenv

from fastapi import (
    Depends,
    HTTPException,
    Path,
    status,
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import SessionLocal
from app.database.models import User

from app.repositories.workforce_repository import (
    WorkforceRepository,
)


# --------------------------------------------------
# Environment configuration
# --------------------------------------------------

load_dotenv(
    FilePath(__file__).resolve().parents[2] / ".env"
)


bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="UserBearerToken",
)


# --------------------------------------------------
# Authenticated user context
# --------------------------------------------------

@dataclass(frozen=True)
class AuthenticatedUser:

    user_id: int
    user_code: str
    first_name: str
    last_name: str
    organization_type: str


@dataclass(frozen=True)
class ClientAccess:

    user: AuthenticatedUser
    client_id: int
    roles: frozenset[str]


# --------------------------------------------------
# Authentication configuration
# --------------------------------------------------

def load_api_user_tokens() -> dict[int, str]:

    raw_config = os.getenv(
        "API_USER_TOKENS",
        "",
    )

    try:

        parsed = json.loads(raw_config)

        if not isinstance(parsed, dict) or not parsed:
            raise ValueError(
                "Invalid token configuration."
            )

        tokens = {}

        for raw_user_id, token in parsed.items():

            user_id = int(raw_user_id)

            if (
                user_id <= 0
                or str(user_id) != raw_user_id
                or not isinstance(token, str)
                or len(token) < 32
                or not token.isascii()
                or token.strip() != token
                or any(c.isspace() for c in token)
            ):

                raise ValueError(
                    "Invalid user token configuration."
                )

            tokens[user_id] = token

        if len(set(tokens.values())) != len(tokens):

            raise ValueError(
                "Duplicate API tokens."
            )

        return tokens

    except (ValueError, TypeError) as exc:

        raise HTTPException(
            status_code=503,
            detail=(
                "Authentication service "
                "is not configured correctly."
            ),
        ) from exc


# --------------------------------------------------
# Standard authentication error
# --------------------------------------------------

def authentication_error() -> HTTPException:

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication token.",
        headers={
            "WWW-Authenticate": "Bearer",
        },
    )


# --------------------------------------------------
# Authenticate individual user
# --------------------------------------------------

def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> AuthenticatedUser:

    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
        or not credentials.credentials.isascii()
    ):

        raise authentication_error()

    tokens = load_api_user_tokens()

    supplied_token = (
        credentials.credentials
    )

    matched_user_id = None

    for user_id, configured_token in tokens.items():

        if secrets.compare_digest(
            supplied_token,
            configured_token,
        ):

            matched_user_id = user_id

    if matched_user_id is None:

        raise authentication_error()

    try:

        with SessionLocal() as session:

            user = session.scalar(
                select(User).where(
                    User.user_id == matched_user_id,
                    User.is_active.is_(True),
                )
            )

            if user is None:

                raise authentication_error()

            if user.organization_type != "MSP":

                raise HTTPException(
                    status_code=403,
                    detail=(
                        "Only MSP users can access "
                        "the intelligence platform."
                    ),
                )

            return AuthenticatedUser(
                user_id=user.user_id,
                user_code=user.user_code,
                first_name=user.first_name,
                last_name=user.last_name,
                organization_type=(
                    user.organization_type
                ),
            )

    except SQLAlchemyError as exc:

        raise HTTPException(
            status_code=503,
            detail=(
                "Authentication database "
                "operation failed."
            ),
        ) from exc


# --------------------------------------------------
# Client-level authorization
# --------------------------------------------------

def require_client_access(
    client_id: Annotated[
        int,
        Path(gt=0),
    ],

    current_user: Annotated[
        AuthenticatedUser,
        Depends(get_current_user),
    ],

) -> ClientAccess:

    allowed_roles = (
        "MSP_MANAGER",
        "MSP_RECRUITER",
    )

    assigned_roles = set()

    try:

        with SessionLocal() as session:

            repository = WorkforceRepository(
                session
            )

            for role_code in allowed_roles:

                eligible_users = (
                    repository.get_users_by_role(
                        client_id,
                        role_code,
                    )
                )

                if any(
                    user["user_id"]
                    == current_user.user_id
                    for user in eligible_users
                ):

                    assigned_roles.add(
                        role_code
                    )

    except SQLAlchemyError as exc:

        raise HTTPException(
            status_code=503,
            detail=(
                "Authorization database "
                "operation failed."
            ),
        ) from exc

    if not assigned_roles:

        raise HTTPException(
            status_code=403,
            detail=(
                "You are not authorized "
                "to access this client."
            ),
        )

    return ClientAccess(
        user=current_user,
        client_id=client_id,
        roles=frozenset(assigned_roles),
    )


# --------------------------------------------------
# Manager-level authorization
# --------------------------------------------------

def require_msp_manager(
    access: Annotated[
        ClientAccess,
        Depends(require_client_access),
    ],
) -> ClientAccess:

    if "MSP_MANAGER" not in access.roles:

        raise HTTPException(
            status_code=403,
            detail=(
                "MSP Operations Manager "
                "authorization is required."
            ),
        )

    return access
