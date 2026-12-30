from typing import Annotated

from pydantic import BaseModel, Field

MAX_PASSWORD_LENGTH = 200


class SignInRequest(BaseModel):
    username: Annotated[str, Field(min_length=1, max_length=100)]
    password: Annotated[str, Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)]
