from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class Settings(BaseModel):
    SMTP_SERVER: str
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    SMTP_PORT: int

settings = Settings(
    SMTP_SERVER="mail.igroupnet.com",
    SMTP_USERNAME="no-reply@igroup",
    SMTP_PASSWORD="plec6jn1",
    SMTP_PORT=25
)