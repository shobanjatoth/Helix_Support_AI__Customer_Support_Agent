
# from pydantic import BaseModel, EmailStr, Field


# class SignupRequest(BaseModel):
#     email: EmailStr

#     password: str = Field(
#         min_length=8,
#         max_length=128,
#     )

#     full_name: str = Field(
#         min_length=2,
#         max_length=150,
#     )

#     phone: str | None = Field(
#         default=None,
#         max_length=20,
#     )


# class LoginRequest(BaseModel):
#     email: EmailStr

#     password: str = Field(
#         min_length=1,
#         max_length=128,
#     )


# class UserResponse(BaseModel):
#     id: str
#     email: str
#     role: str
#     is_active: bool
#     is_verified: bool

#     model_config = {
#         "from_attributes": True,
#     }


# class AuthResponse(BaseModel):
#     message: str
#     user: UserResponse










from uuid import UUID
from pydantic import BaseModel, EmailStr, Field


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: UUID
    email: str
    role: str
    is_active: bool
    is_verified: bool

    model_config = {
        "from_attributes": True,
    }


class AuthResponse(BaseModel):
    message: str
    user: UserResponse
