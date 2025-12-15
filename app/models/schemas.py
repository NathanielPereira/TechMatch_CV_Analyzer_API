from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class SummaryItem(BaseModel):
    filename: str
    summary: str


class QueryResult(BaseModel):
    matching_cvs: List[Dict[str, Any]]
    justification: str


class ProcessRequest(BaseModel):
    files: List[str]
    query: Optional[str] = None
    request_id: str
    user_id: str


class ProcessResponse(BaseModel):
    request_id: str
    user_id: str
    timestamp: str
    query: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    summaries: Optional[List[SummaryItem]] = None
    files_processed: List[str]


class SummaryResponse(BaseModel):
    request_id: str
    user_id: str
    timestamp: str
    summaries: List[SummaryItem]
    files_processed: List[str]


class LogEntry(BaseModel):
    request_id: str
    user_id: str
    timestamp: datetime
    query: Optional[str] = None
    result: Any

