from pydantic import BaseModel


class ErrorResponse(BaseModel):
    code: str
    message: str


class ReloadResponse(BaseModel):
    status: str
    skills_count: int
