from enum import Enum

class PipelineState(str, Enum):
    PENDING = "pending"
    RESEARCHING = "researching"
    RESEARCHED = "researched"
    VERIFYING = "verifying"
    VERIFIED = "verified"
    NEEDS_HUMAN = "needs_human"
    FAILED = "failed"
