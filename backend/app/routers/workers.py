"""Worker management endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Worker

router = APIRouter(prefix="/api/workers", tags=["workers"])


class WorkerOut(BaseModel):
    id: UUID
    name: str
    active: bool


class WorkerCreate(BaseModel):
    name: str


class WorkerUpdate(BaseModel):
    name: str | None = None
    active: bool | None = None


@router.get("", response_model=list[WorkerOut])
def list_workers(db: Session = Depends(get_db)):
    """Return all active workers for the home screen."""
    return db.query(Worker).filter(Worker.active == True).order_by(Worker.name).all()


@router.post("", response_model=WorkerOut, status_code=status.HTTP_201_CREATED)
def create_worker(payload: WorkerCreate, db: Session = Depends(get_db)):
    worker = Worker(name=payload.name)
    db.add(worker)
    db.commit()
    db.refresh(worker)
    return worker


@router.patch("/{worker_id}", response_model=WorkerOut)
def update_worker(worker_id: UUID, payload: WorkerUpdate, db: Session = Depends(get_db)):
    worker = db.query(Worker).filter(Worker.id == worker_id).first()
    if worker is None:
        raise HTTPException(status_code=404, detail="Worker not found")
    if payload.name is not None:
        worker.name = payload.name
    if payload.active is not None:
        worker.active = payload.active
    db.commit()
    db.refresh(worker)
    return worker
