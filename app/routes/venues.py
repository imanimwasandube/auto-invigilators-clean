from fastapi import APIRouter, HTTPException, Body
from typing import List
from app.crud import venues as crud_venues
from app.models.venue import Venue

router = APIRouter()

class VenueResponse(Venue):
    id: int

@router.post("/venues/", response_model=Venue)
def create_venue(venue: Venue):
    crud_venues.create_venue(venue.name)
    return venue

@router.get("/venues/", response_model=List[VenueResponse])
def get_venues():
    venues = crud_venues.get_venues()
    return [dict(venue) for venue in venues]

@router.get("/venues/{venue_id}", response_model=VenueResponse)
def get_venue(venue_id: int):
    venue = crud_venues.get_venue(venue_id)
    if venue is None:
        raise HTTPException(status_code=404, detail="Venue not found")
    return dict(venue)

@router.put("/venues/{venue_id}", response_model=Venue)
def update_venue(venue_id: int, venue: Venue):
    db_venue = crud_venues.get_venue(venue_id)
    if db_venue is None:
        raise HTTPException(status_code=404, detail="Venue not found")
    crud_venues.update_venue(venue_id, venue.name)
    return venue

@router.delete("/venues/{venue_id}")
def delete_venue(venue_id: int):
    db_venue = crud_venues.get_venue(venue_id)
    if db_venue is None:
        raise HTTPException(status_code=404, detail="Venue not found")
    crud_venues.delete_venue(venue_id)
    return {"message": "Venue deleted successfully"} 