from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Provenance(BaseModel):
    model_config = ConfigDict(frozen=True)
    source_artifact: str
    parser_version: str
    ingested_at: datetime
    confidence_score: float