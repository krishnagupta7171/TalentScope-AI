
from pydantic import BaseModel, Field


class RoleValidation(BaseModel):
    is_specific: bool = Field(description="Whether the job title identifies a sufficiently specific occupation.")

    clarification_question: str | None = Field(default=None,
        description="A concise question asking the user to specify the occupation, if ambiguous.")
