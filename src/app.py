"""
Slalom Capabilities Management System API

A FastAPI application that enables Slalom consultants to register their
capabilities and manage consulting expertise across the organization.
"""

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from typing import Any, Dict, Optional
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets

app = FastAPI(title="Slalom Capabilities Management API",
              description="API for managing consulting capabilities and consultant expertise")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")


class LoginRequest(BaseModel):
    username: str
    password: str


def load_auth_users() -> Dict[str, Dict[str, Any]]:
    """Load local auth users used by the app demo environment."""
    auth_file = current_dir / "practice_leads.json"
    if not auth_file.exists():
        raise RuntimeError("Missing practice_leads.json authentication file")

    with auth_file.open("r", encoding="utf-8") as f:
        data = json.load(f)

    users = {}
    for user in data.get("users", []):
        username = user.get("username")
        if username:
            users[username] = user
    return users


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    provided_hash = hashlib.sha256(f"{salt}{password}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(provided_hash, expected_hash)


def get_current_user(
    x_session_token: Optional[str] = Header(default=None, alias="X-Session-Token")
) -> Dict[str, Any]:
    if not x_session_token:
        return {
            "username": "anonymous",
            "role": "anonymous",
            "email": None,
            "practice_areas": [],
        }

    session = active_sessions.get(x_session_token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session token")
    return session


def ensure_practice_lead_can_manage(
    current_user: Dict[str, Any], capability_name: str, capability: Dict[str, Any]
) -> None:
    if current_user["role"] != "practice_lead":
        raise HTTPException(
            status_code=403,
            detail="Only practice leads can unregister consultants",
        )

    allowed_practice_areas = current_user.get("practice_areas", [])
    capability_practice_area = capability.get("practice_area")
    if allowed_practice_areas and capability_practice_area not in allowed_practice_areas:
        raise HTTPException(
            status_code=403,
            detail="Practice lead does not have access to this capability practice area",
        )


auth_users = load_auth_users()
active_sessions: Dict[str, Dict[str, Any]] = {}

# In-memory capabilities database
capabilities = {
    "Cloud Architecture": {
        "description": "Design and implement scalable cloud solutions using AWS, Azure, and GCP",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["AWS Solutions Architect", "Azure Architect Expert"],
        "industry_verticals": ["Healthcare", "Financial Services", "Retail"],
        "capacity": 40,  # hours per week available across team
        "consultants": ["alice.smith@slalom.com", "bob.johnson@slalom.com"]
    },
    "Data Analytics": {
        "description": "Advanced data analysis, visualization, and machine learning solutions",
        "practice_area": "Technology", 
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Tableau Desktop Specialist", "Power BI Expert", "Google Analytics"],
        "industry_verticals": ["Retail", "Healthcare", "Manufacturing"],
        "capacity": 35,
        "consultants": ["emma.davis@slalom.com", "sophia.wilson@slalom.com"]
    },
    "DevOps Engineering": {
        "description": "CI/CD pipeline design, infrastructure automation, and containerization",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"], 
        "certifications": ["Docker Certified Associate", "Kubernetes Admin", "Jenkins Certified"],
        "industry_verticals": ["Technology", "Financial Services"],
        "capacity": 30,
        "consultants": ["john.brown@slalom.com", "olivia.taylor@slalom.com"]
    },
    "Digital Strategy": {
        "description": "Digital transformation planning and strategic technology roadmaps",
        "practice_area": "Strategy",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Digital Transformation Certificate", "Agile Certified Practitioner"],
        "industry_verticals": ["Healthcare", "Financial Services", "Government"],
        "capacity": 25,
        "consultants": ["liam.anderson@slalom.com", "noah.martinez@slalom.com"]
    },
    "Change Management": {
        "description": "Organizational change leadership and adoption strategies",
        "practice_area": "Operations",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Prosci Certified", "Lean Six Sigma Black Belt"],
        "industry_verticals": ["Healthcare", "Manufacturing", "Government"],
        "capacity": 20,
        "consultants": ["ava.garcia@slalom.com", "mia.rodriguez@slalom.com"]
    },
    "UX/UI Design": {
        "description": "User experience design and digital product innovation",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Adobe Certified Expert", "Google UX Design Certificate"],
        "industry_verticals": ["Retail", "Healthcare", "Technology"],
        "capacity": 30,
        "consultants": ["amelia.lee@slalom.com", "harper.white@slalom.com"]
    },
    "Cybersecurity": {
        "description": "Information security strategy, risk assessment, and compliance",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["CISSP", "CISM", "CompTIA Security+"],
        "industry_verticals": ["Financial Services", "Healthcare", "Government"],
        "capacity": 25,
        "consultants": ["ella.clark@slalom.com", "scarlett.lewis@slalom.com"]
    },
    "Business Intelligence": {
        "description": "Enterprise reporting, data warehousing, and business analytics",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Microsoft BI Certification", "Qlik Sense Certified"],
        "industry_verticals": ["Retail", "Manufacturing", "Financial Services"],
        "capacity": 35,
        "consultants": ["james.walker@slalom.com", "benjamin.hall@slalom.com"]
    },
    "Agile Coaching": {
        "description": "Agile transformation and team coaching for scaled delivery",
        "practice_area": "Operations",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Certified Scrum Master", "SAFe Agilist", "ICAgile Certified"],
        "industry_verticals": ["Technology", "Financial Services", "Healthcare"],
        "capacity": 20,
        "consultants": ["charlotte.young@slalom.com", "henry.king@slalom.com"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/capabilities")
def get_capabilities():
    return capabilities


@app.post("/auth/login")
def login(payload: LoginRequest):
    user = auth_users.get(payload.username)
    if not user or not verify_password(payload.password, user["salt"], user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = secrets.token_urlsafe(32)
    session_user = {
        "username": user["username"],
        "role": user["role"],
        "email": user.get("email"),
        "practice_areas": user.get("practice_areas", []),
    }
    active_sessions[token] = session_user
    return {"token": token, "user": session_user}


@app.post("/auth/logout")
def logout(x_session_token: Optional[str] = Header(default=None, alias="X-Session-Token")):
    if x_session_token:
        active_sessions.pop(x_session_token, None)
    return {"message": "Logged out"}


@app.get("/auth/me")
def auth_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    return current_user


@app.post("/capabilities/{capability_name}/register")
def register_for_capability(
    capability_name: str,
    email: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Register a consultant for a capability"""
    if current_user["role"] == "anonymous":
        raise HTTPException(status_code=401, detail="Login is required to register")

    # Validate capability exists
    if capability_name not in capabilities:
        raise HTTPException(status_code=404, detail="Capability not found")

    # Get the specific capability
    capability = capabilities[capability_name]

    if current_user["role"] == "practice_lead":
        ensure_practice_lead_can_manage(current_user, capability_name, capability)
    elif current_user["role"] == "consultant":
        if current_user.get("email") != email:
            raise HTTPException(
                status_code=403,
                detail="Consultants can only register their own email",
            )
    else:
        raise HTTPException(status_code=403, detail="Unsupported user role")

    # Validate consultant is not already registered
    if email in capability["consultants"]:
        raise HTTPException(
            status_code=400,
            detail="Consultant is already registered for this capability"
        )

    # Add consultant
    capability["consultants"].append(email)
    return {"message": f"Registered {email} for {capability_name}"}


@app.delete("/capabilities/{capability_name}/unregister")
def unregister_from_capability(
    capability_name: str,
    email: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Unregister a consultant from a capability"""
    if current_user["role"] == "anonymous":
        raise HTTPException(status_code=401, detail="Login is required to unregister")

    # Validate capability exists
    if capability_name not in capabilities:
        raise HTTPException(status_code=404, detail="Capability not found")

    # Get the specific capability
    capability = capabilities[capability_name]

    ensure_practice_lead_can_manage(current_user, capability_name, capability)

    # Validate consultant is registered
    if email not in capability["consultants"]:
        raise HTTPException(
            status_code=400,
            detail="Consultant is not registered for this capability"
        )

    # Remove consultant
    capability["consultants"].remove(email)
    return {"message": f"Unregistered {email} from {capability_name}"}
