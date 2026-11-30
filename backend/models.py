
from pydantic import BaseModel, Field


class ComplaintRequest(BaseModel):
    complaint: str
    latitude: float | None = None
    longitude: float | None = None
    
class Grievance(BaseModel):
    main_issue: str
    department: str
    urgency: int = Field(ge=1, le=5)
    incident_location: str | None = None
    urgency_number_indicates: str
    urgency_reason: str
    recommended_action: str

