
import os
import base64

from dotenv import load_dotenv
from groq import Groq

from .rag.retriever import retrieve_documents
from .models import Grievance
from .location_service import (
    identify_location,
    identify_location_from_text
)


load_dotenv()

# =========================
# GROQ API CLIENT
# =========================

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("GROQ_API_KEY is not set")

groq_client = Groq(api_key=groq_api_key)


# =========================
# COMMON PROMPT
# =========================

PROMPT = """
You are an AI grievance-analysis system for a public grievance management platform.

Your job is to analyze a citizen's complaint and convert it into structured information
for a grievance-routing system.

IMPORTANT RULES:

1. Analyze only the complaint and the supplied supporting documents.
2. Do not talk directly to the citizen.
3. Do not give personal advice or emergency instructions.
4. Never invent facts, locations, or government authorities.
5. Identify the type of public authority normally responsible for the problem.
6. Do not assume the same department structure exists in every city or country.
7. Keep the analysis concise and factual.

A. MAIN ISSUE

Identify the primary problem reported by the citizen.
Describe the actual grievance, not a solution.

B. RESPONSIBLE DEPARTMENT

Identify the type of municipal/public authority that would normally handle this problem.

If the exact responsible authority cannot be determined,
use the most appropriate general department category.

C. INCIDENT LOCATION

Extract the actual location where the reported problem occurred.

Rules:
1. Use only a location explicitly mentioned in the complaint.
2. Include locality, city and state when available.
3. Never use citizen GPS as the incident location.
4. If no incident location is mentioned, return null.
5. Never guess or invent a location.

D. URGENCY

Evaluate the complete complaint using these factors:

1. Immediate danger: Is someone at risk of serious harm?
2. Public safety: Could the problem cause injury or threaten safety?
3. Essential services: Does it seriously affect water, electricity,
   sanitation, healthcare or similar services?
4. People affected: Does it affect one person, a household,
   a neighbourhood or a large population?
5. Vulnerability: Are children, elderly people or other vulnerable
   people affected?
6. Duration: Is the problem temporary, recurring or persistent?
7. Severity: What serious consequences are actually described?

Do not assign urgency merely because a keyword appears.

Assign exactly one level:

1 = Very Low Urgency
Minor problem with little immediate impact or risk.

2 = Low Urgency
A genuine problem with limited immediate impact or risk.

3 = Moderate Urgency
A significant problem affecting public services, safety or a local group,
without evidence of immediate serious danger.

4 = High Urgency
A serious situation involving substantial public safety concerns,
significant essential-service disruption, vulnerable people or major
community impact.

5 = Critical Urgency
An immediate or severe risk of serious harm, major public-safety threat
or extremely serious essential-service situation requiring urgent action.

Base the score on the circumstances and evidence in the complaint.

E. URGENCY REASON

Briefly explain why the selected urgency level was assigned.
Use evidence from the complaint.

F. RECOMMENDED ACTION

Describe what the responsible authority should do to investigate
or address the grievance.

The recommendation must be directed toward the responsible authority,
not the citizen.

OUTPUT REQUIREMENTS:

Return exactly one JSON object with these seven fields:

{
  "main_issue": "Primary complaint",
  "department": "Responsible department category",
  "incident_location": "Actual incident location or null",
  "urgency": 4,
  "urgency_number_indicates": "High Urgency",
  "urgency_reason": "Reason based on complaint evidence",
  "recommended_action": "Action for the responsible authority"
}

STRICT RULES:

1. Use exactly the seven keys shown above.
2. Preserve their spelling exactly.
3. Do not add, remove, rename or nest fields.
4. incident_location must be a string or null.
5. urgency must be an integer from 1 to 5.
6. urgency_number_indicates must match the urgency:
   1 = Very Low Urgency
   2 = Low Urgency
   3 = Moderate Urgency
   4 = High Urgency
   5 = Critical Urgency
7. All other values must be strings.
8. Return valid JSON only.
9. Do not include Markdown or explanations outside the JSON.
"""


# =========================
# QWEN ANALYSIS
# =========================

def analyze_with_qwen(prompt, image_bytes=None):

    if image_bytes is not None:
        base64_image = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        content = [
            {
                "type": "text",
                "text": prompt
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_image}"
                }
            }
        ]
    else:
        content = prompt

    try:
        response = groq_client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            temperature=0,
            messages=[
                {
                    "role": "user",
                    "content": content
                }
            ],
            response_format={"type": "json_object"}
        )

        raw_output = response.choices[0].message.content

        print("\nQWEN RAW OUTPUT:")
        print(raw_output)

        return Grievance.model_validate_json(raw_output)

    except Exception as error:
        print("\nQWEN ANALYSIS ERROR:", repr(error))
        raise


# =========================
# IMAGE TEXT EXTRACTION
# =========================

def extract_complaint_text(image_bytes):

    base64_image = base64.b64encode(
        image_bytes
    ).decode("utf-8")

    response = groq_client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        temperature=0,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """
Read the complaint in this image carefully.

Extract the complete complaint text exactly as written.
Correct only obvious spelling errors.

Do not classify the department.
Do not assign urgency.
Do not provide recommendations.

Return only the extracted complaint text.
If handwriting is unclear, mention unclear words instead of guessing.
"""
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                ]
            }
        ]
    )

    extracted_text = response.choices[0].message.content

    if not extracted_text:
        raise ValueError("Could not extract text from the uploaded image.")

    return extracted_text.strip()


# =========================
# MAIN ANALYSIS FUNCTION
# =========================

def analyze_complaint(
    complaint=None,
    image_path=None,
    image_bytes=None,
    latitude=None,
    longitude=None,
    citizen_location=None
):

    if not complaint and not image_path and image_bytes is None:
        raise ValueError("Provide complaint text or image input.")

    # 1. Obtain citizen GPS location.
    # main.py supplies this to avoid geocoding it twice.
    if citizen_location is None:
        citizen_location = identify_location(latitude, longitude)

    # 2. Get complaint text from text input or image.
    if complaint:
        extracted_text = complaint.strip()

    else:
        if image_bytes is None:
            with open(image_path, "rb") as image_file:
                image_bytes = image_file.read()

        extracted_text = extract_complaint_text(image_bytes)

    if not extracted_text:
        raise ValueError("Complaint text is empty.")

    print("\nEXTRACTED COMPLAINT:")
    print(extracted_text)

    # 3. First Qwen call:
    # Extract incident location and analyze the complaint.
    initial_prompt = f"""
{PROMPT}

CITIZEN COMPLAINT:
{extracted_text}

Analyze the complaint and return the required JSON.
"""

    initial_grievance = analyze_with_qwen(initial_prompt)

    incident_location = initial_grievance.incident_location

    print("\nINCIDENT LOCATION:")
    print(incident_location)

    # 4. Resolve the incident location for RAG.
    incident_geo = None

    if incident_location:
        incident_geo = identify_location_from_text(incident_location)

    # Use incident location whenever it can be resolved.
    # GPS is only a fallback for retrieval.
    if incident_geo and (
        incident_geo.get("city") or incident_geo.get("state")
    ):
        location_for_rag = incident_geo
        location_source = "incident location"

    elif citizen_location:
        location_for_rag = citizen_location
        location_source = "citizen GPS fallback"

    else:
        location_for_rag = None
        location_source = "no location available"

    city = (
        location_for_rag.get("city")
        if location_for_rag else None
    )

    state = (
        location_for_rag.get("state")
        if location_for_rag else "Punjab"
    )

    print("\nRAG LOCATION:")
    print(location_for_rag)
    print("LOCATION SOURCE:", location_source)

    # 5. Retrieve relevant government documents.
    retrieved_docs = retrieve_documents(
        query=extracted_text,
        city=city,
        state=state
    )

    context = "\n\n".join([
        f"Source: {doc['source']}, Page: {doc['page']}\n"
        f"Content: {doc['text']}"
        for doc in retrieved_docs
    ])

    print("\nRETRIEVED DOCUMENT COUNT:", len(retrieved_docs))

    # 6. Second Qwen call:
    # Verify the department using retrieved documents.
    final_prompt = f"""
{PROMPT}

CITIZEN COMPLAINT:
{extracted_text}

ALREADY EXTRACTED INCIDENT LOCATION:
{incident_location if incident_location else "null"}

IMPORTANT:
Preserve the incident_location exactly as supplied above.
Do not replace it with citizen GPS.
If it is null, keep it null.

RETRIEVED GOVERNMENT DOCUMENTS:
{context if context else "No relevant government documents were retrieved."}

Use retrieved documents as supporting evidence when determining
the responsible department.

Do not assume a document establishes responsibility unless its content
supports that conclusion.

If documents do not establish the responsible authority, use a general
department category and do not invent local rules.

Return the final JSON object with all seven required fields.
"""

    final_grievance = analyze_with_qwen(final_prompt)

    # 7. Preserve the incident location from the first extraction.
    final_grievance = final_grievance.model_copy(
        update={
            "incident_location": incident_location
        }
    )

    return final_grievance


# =========================
# LOCAL TEST
# =========================

if __name__ == "__main__":

    sample_complaint = (
        "There is a water leakage near the bus stand "
        "in Phagwara, Punjab."
    )

    grievance = analyze_complaint(
        complaint=sample_complaint
    )

    print("\nFINAL GRIEVANCE:\n")
    print(grievance.model_dump_json(indent=2))
