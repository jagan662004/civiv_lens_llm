
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .models import ComplaintRequest
from .ai_analyze import analyze_complaint
from .location_service import identify_location
from .database import (
    create_table,
    save_complaint,
    get_all_complaints,
    delete_complaint
)


app = FastAPI(title="CivicLens API")


@app.on_event("startup")
def startup():
    create_table()


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "CivicLens backend is running"}


@app.post("/analyze")
def analyze(request: ComplaintRequest):
    try:
        # Identify citizen GPS once
        citizen_location = identify_location(
            request.latitude,
            request.longitude
        )

        grievance = analyze_complaint(
            complaint=request.complaint,
            latitude=request.latitude,
            longitude=request.longitude,
            citizen_location=citizen_location
        )

        complaint_id = save_complaint(
            request.complaint,
            grievance,
            citizen_location
        )

        # Do not return citizen GPS to the frontend
        return {
            "id": complaint_id,
            **grievance.model_dump()
        }

    except Exception as error:
        print("TEXT ANALYSIS ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Unable to analyze the complaint."
        )


@app.post("/analyze-image")
async def analyze_image(
    file: UploadFile = File(...),
    latitude: float | None = Form(None),
    longitude: float | None = Form(None)
):
    try:
        image_bytes = await file.read()

        if not image_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty."
            )

        # Identify citizen GPS once
        citizen_location = identify_location(latitude, longitude)

        grievance = analyze_complaint(
            image_bytes=image_bytes,
            latitude=latitude,
            longitude=longitude,
            citizen_location=citizen_location
        )

        complaint_id = save_complaint(
            None,
            grievance,
            citizen_location
        )

        # Only incident location is returned
        return {
            "id": complaint_id,
            **grievance.model_dump()
        }

    except HTTPException:
        raise

    except Exception as error:
        print("IMAGE ANALYSIS ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Unable to analyze the uploaded image."
        )


@app.get("/complaints")
def list_complaints():
    complaints = get_all_complaints()

    # Keep citizen GPS in the database, but don't expose it
    # through the dashboard API.
    for complaint in complaints:
        complaint.pop("city", None)
        complaint.pop("state", None)
        complaint.pop("country", None)

    return complaints


@app.delete("/complaints/{complaint_id}")
def remove_complaint(complaint_id: int):
    deleted = delete_complaint(complaint_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found."
        )

    return {
        "message": "Complaint deleted successfully.",
        "id": complaint_id
    }
