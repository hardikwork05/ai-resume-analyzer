"""Resume document model for MongoDB persistence.

WHY THIS EXISTS:
---------------
Models define the SHAPE of data stored in the database. Without models,
you'd be working with raw dictionaries everywhere, which is error-prone
and hard to maintain.

Think of a model as a "contract" — it guarantees that every resume document
in MongoDB has exactly these fields with these types.

PYDANTIC vs DATACLASS:
----------------------
We use Pydantic (not Python dataclasses) because:
1. Pydantic validates data at runtime — bad data raises clear errors
2. Pydantic integrates natively with FastAPI
3. Pydantic can serialize to/from JSON automatically

MODEL vs SCHEMA:
----------------
- Models (this file) represent what's STORED in the database
- Schemas (app/schemas/) represent what's SENT/RECEIVED via the API

They're often similar but serve different purposes. For example, the model
has 'text' (full resume content) but the API schema might exclude it to
keep responses small.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class ResumeDocument(BaseModel):
    """Internal representation of a resume stored in MongoDB.

    Fields:
        id: MongoDB ObjectId converted to string
        user_id: The owner's user ID (for authorization checks)
        filename: Original uploaded filename (e.g., "resume_2025.pdf")
        content_type: MIME type (e.g., "application/pdf")
        text: Extracted plain text from the resume
        text_length: Character count of extracted text
        created_at: When the resume was uploaded
    """

    id: str
    user_id: str
    filename: str
    content_type: str
    text: str
    text_length: int
    created_at: datetime
