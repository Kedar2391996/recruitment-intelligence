
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from pydantic import BaseModel

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import (
    AuthenticatedUser,
    get_current_user,
)

from app.database.connection import SessionLocal

from app.database.models import (
    Client,
    User,
    Role,
    UserRole,
    UserClient,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Identity and Access"],
)


CurrentUser = Annotated[
    AuthenticatedUser,
    Depends(get_current_user),
]


# --------------------------------------------------
# Response schemas
# --------------------------------------------------

class UserProfileResponse(BaseModel):

    user_id: int
    user_code: str
    first_name: str
    last_name: str
    full_name: str
    organization_type: str


class AuthorizedClientResponse(BaseModel):

    client_id: int
    client_code: str
    client_name: str
    country_code: str
    timezone: str
    roles: list[str]
    can_approve: bool


class AuthorizedClientsResponse(BaseModel):

    user_id: int
    client_count: int
    clients: list[AuthorizedClientResponse]


# --------------------------------------------------
# Authenticated user profile
# --------------------------------------------------

@router.get(
    "/me",
    response_model=UserProfileResponse,
)
def get_my_profile(
    current_user: CurrentUser,
):

    return {
        "user_id": current_user.user_id,
        "user_code": current_user.user_code,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "full_name": (
            f"{current_user.first_name} "
            f"{current_user.last_name}"
        ),
        "organization_type": (
            current_user.organization_type
        ),
    }


# --------------------------------------------------
# Authorized client assignments
# --------------------------------------------------

@router.get(
    "/me/clients",
    response_model=AuthorizedClientsResponse,
)
def get_my_clients(
    current_user: CurrentUser,
):

    try:

        with SessionLocal() as session:

            stmt = (
                select(
                    Client.client_id,
                    Client.client_code,
                    Client.client_name,
                    Client.country_code,
                    Client.timezone,
                    Role.role_code,
                )
                .select_from(User)
                .join(
                    UserClient,
                    UserClient.user_id
                    == User.user_id,
                )
                .join(
                    Client,
                    Client.client_id
                    == UserClient.client_id,
                )
                .join(
                    UserRole,
                    UserRole.user_id
                    == User.user_id,
                )
                .join(
                    Role,
                    Role.role_id
                    == UserRole.role_id,
                )
                .where(
                    User.user_id
                    == current_user.user_id,

                    User.organization_type
                    == "MSP",

                    Role.organization_type
                    == "MSP",

                    Role.role_code.in_(
                        [
                            "MSP_MANAGER",
                            "MSP_RECRUITER",
                        ]
                    ),

                    User.is_active.is_(True),
                    UserClient.is_active.is_(True),
                    Client.is_active.is_(True),
                    UserRole.is_active.is_(True),
                    Role.is_active.is_(True),
                )
                .distinct()
                .order_by(
                    Client.client_code,
                    Role.role_code,
                )
            )

            rows = session.execute(
                stmt
            ).mappings().all()

            clients_by_id = {}

            for row in rows:

                client_id = row["client_id"]

                if client_id not in clients_by_id:

                    clients_by_id[client_id] = {
                        "client_id": client_id,
                        "client_code": row[
                            "client_code"
                        ],
                        "client_name": row[
                            "client_name"
                        ],
                        "country_code": row[
                            "country_code"
                        ],
                        "timezone": row[
                            "timezone"
                        ],
                        "roles": [],
                        "can_approve": False,
                    }

                client = clients_by_id[
                    client_id
                ]

                role_code = row["role_code"]

                if role_code not in client["roles"]:

                    client["roles"].append(
                        role_code
                    )

                if role_code == "MSP_MANAGER":

                    client["can_approve"] = True

            clients = list(
                clients_by_id.values()
            )

            return {
                "user_id": current_user.user_id,
                "client_count": len(clients),
                "clients": clients,
            }

    except SQLAlchemyError as exc:

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to retrieve "
                "authorized client assignments."
            ),
        ) from exc
