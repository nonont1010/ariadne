from datetime import datetime

from pydantic import BaseModel


class Provenance(BaseModel):
    source_artifact: str
    parser_version: str
    ingested_at: datetime
    confidence_score: float