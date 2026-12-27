from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.services.assistant_service import ask

router = APIRouter(prefix="/organizations/{organization_id}/assistant", tags=["Assistant"])


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


@router.post("/chat")
def chat(organization_id: UUID, data: Question, db: Session = Depends(get_db)):
    return ask(db, organization_id, data.question)
