from fastapi import APIRouter, HTTPException, Body
from typing import List
from app.crud import invigilators as crud_invigilators
from app.models.invigilator import Invigilator

router = APIRouter()

class InvigilatorResponse(Invigilator):
    id: int

@router.post("/invigilators/", response_model=Invigilator)
def create_invigilator(invigilator: Invigilator):
    crud_invigilators.create_invigilator(invigilator.name)
    return invigilator

@router.get("/invigilators/", response_model=List[InvigilatorResponse])
def get_invigilators():
    invigilators = crud_invigilators.get_invigilators()
    return [dict(invigilator) for invigilator in invigilators]

@router.get("/invigilators/{invigilator_id}", response_model=InvigilatorResponse)
def get_invigilator(invigilator_id: int):
    invigilator = crud_invigilators.get_invigilator(invigilator_id)
    if invigilator is None:
        raise HTTPException(status_code=404, detail="Invigilator not found")
    return dict(invigilator)

@router.put("/invigilators/{invigilator_id}", response_model=Invigilator)
def update_invigilator(invigilator_id: int, invigilator: Invigilator):
    db_invigilator = crud_invigilators.get_invigilator(invigilator_id)
    if db_invigilator is None:
        raise HTTPException(status_code=404, detail="Invigilator not found")
    crud_invigilators.update_invigilator(invigilator_id, invigilator.name)
    return invigilator

@router.delete("/invigilators/{invigilator_id}")
def delete_invigilator(invigilator_id: int):
    db_invigilator = crud_invigilators.get_invigilator(invigilator_id)
    if db_invigilator is None:
        raise HTTPException(status_code=404, detail="Invigilator not found")
    crud_invigilators.delete_invigilator(invigilator_id)
    return {"message": "Invigilator deleted successfully"} 