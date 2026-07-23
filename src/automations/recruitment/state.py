from typing import TypedDict, Optional, Annotated
import operator

class RecruitmentState(TypedDict):
    messages: Annotated[list, operator.add]  # Chat history/system logs
    procedural_json: Optional[dict]          # The extracted workflow rules
    current_step_index: int                  # Tracks the step number
    hr_approval_status: str                  # Pending, Approved, etc.
    tool_status: str                         # Success/Fail logs for webhooks
    custom_email_draft: Optional[str]  # <-- Add this new field
    assessment_test_link: Optional[str] # <-- Add this