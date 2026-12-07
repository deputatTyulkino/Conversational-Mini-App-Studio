from typing import Annotated

from pydantic import StringConstraints

AppId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{1,63}$")]
