from pydantic import BaseModel, EmailStr, Field


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class ReportQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=300)
