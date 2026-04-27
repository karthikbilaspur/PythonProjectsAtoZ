#!/usr/bin/env python3
"""
FastAPI Notes API - Async CRUD with Pydantic validation
Endpoints:
  GET /notes - List all notes
  GET /notes/{id} - Get single note
  POST /notes - Create note
  PUT /notes/{id} - Update note
  DELETE /notes/{id} - Delete note
  GET /health - Health check
"""

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from uuid import uuid4
import asyncio

app = FastAPI(
    title="Notes API",
    description="Async FastAPI with Pydantic validation",
    version="1.0.0"
)

# In-memory DB: {id: note_dict}
NOTES_DB = {}

# Pydantic Models for validation
class NoteBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="Note title")
    content: str = Field("", max_length=5000, description="Note body")
    tags: List[str] = Field(default_factory=list, description="List of tags")
    pinned: bool = Field(False, description="Pin note to top")

class NoteCreate(NoteBase):
    """Model for POST /notes"""
    pass

class NoteUpdate(BaseModel):
    """Model for PUT /notes/{id} - all fields optional"""
    model_config = ConfigDict(extra="forbid") # Reject unknown fields

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, max_length=5000)
    tags: Optional[List[str]] = None
    pinned: Optional[bool] = None

class Note(NoteBase):
    """Model for responses"""
    id: str = Field(..., description="Unique note ID")
    created_at: datetime
    updated_at: datetime

class NoteList(BaseModel):
    count: int
    notes: List[Note]

# Simulate async DB latency
async def fake_db_delay():
    await asyncio.sleep(0.01)

# Preload sample data
@app.on_event("startup")
async def startup():
    note_id = str(uuid4())
    now = datetime.now()
    NOTES_DB[note_id] = {
        "id": note_id,
        "title": "Welcome to FastAPI Notes",
        "content": "This is async and validated with Pydantic",
        "tags": ["fastapi", "python"],
        "pinned": True,
        "created_at": now,
        "updated_at": now
    }

@app.get("/health", tags=["System"])
async def health():
    """Health check endpoint"""
    return {"status": "ok", "timestamp": datetime.now()}

@app.get("/notes", response_model=NoteList, tags=["Notes"])
async def list_notes(
    tag: Optional[str] = Query(None, description="Filter by tag"),
    pinned: Optional[bool] = Query(None, description="Filter pinned notes"),
    search: Optional[str] = Query(None, description="Search in title/content")
):
    """GET /notes - List all notes with optional filters"""
    await fake_db_delay()

    results = list(NOTES_DB.values())

    if tag:
        results = [n for n in results if tag.lower() in [t.lower() for t in n["tags"]]]
    if pinned is not None:
        results = [n for n in results if n["pinned"] == pinned]
    if search:
        s = search.lower()
        results = [n for n in results if s in n["title"].lower() or s in n["content"].lower()]

    # Sort: pinned first, then by updated_at desc
    results.sort(key=lambda x: (not x["pinned"], x["updated_at"]), reverse=False)
    results = sorted(results, key=lambda x: x["updated_at"], reverse=True)
    results = sorted(results, key=lambda x: not x["pinned"])

    return {"count": len(results), "notes": results}

@app.get("/notes/{note_id}", response_model=Note, tags=["Notes"])
async def get_note(note_id: str):
    """GET /notes/{id} - Get single note"""
    await fake_db_delay()

    note = NOTES_DB.get(note_id)
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} not found"
        )
    return note

@app.post("/notes", response_model=Note, status_code=status.HTTP_201_CREATED, tags=["Notes"])
async def create_note(note: NoteCreate):
    """POST /notes - Create new note"""
    await fake_db_delay()

    note_id = str(uuid4())
    now = datetime.now()

    new_note = {
        "id": note_id,
        **note.model_dump(),
        "created_at": now,
        "updated_at": now
    }

    NOTES_DB[note_id] = new_note
    return new_note

@app.put("/notes/{note_id}", response_model=Note, tags=["Notes"])
async def update_note(note_id: str, note_update: NoteUpdate):
    """PUT /notes/{id} - Update existing note"""
    await fake_db_delay()

    if note_id not in NOTES_DB:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} not found"
        )

    stored_note = NOTES_DB[note_id]
    update_data = note_update.model_dump(exclude_unset=True) # Only provided fields

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update"
        )

    updated_note = {**stored_note, **update_data}
    updated_note["updated_at"] = datetime.now()

    NOTES_DB[note_id] = updated_note
    return updated_note

@app.delete("/notes/{note_id}", tags=["Notes"])
async def delete_note(note_id: str):
    """DELETE /notes/{id} - Delete note"""
    await fake_db_delay()

    note = NOTES_DB.pop(note_id, None)
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} not found"
        )
    return {"message": f"Note {note_id} deleted", "note": note}

# Custom exception handler for 404/422
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Endpoint not found", "status": 404}
    )

if __name__ == "__main__":
    import uvicorn
    print("Starting FastAPI Notes API...")
    print("Docs: http://localhost:8000/docs")
    uvicorn.run("fastapi_notes:app", host="0.0.0.0", port=8000, reload=True)