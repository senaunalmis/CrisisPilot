from typing import Annotated

from pydantic import Field

PortCode = Annotated[str, Field(max_length=10)]
# Ids or names. The services check that they exist.
PassageList = Annotated[list[Annotated[str, Field(max_length=50)]], Field(max_length=20)]
