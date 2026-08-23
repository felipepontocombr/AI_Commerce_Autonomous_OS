from enum import Enum



class PublicationStatus(str, Enum):


    WAITING_SCHEDULE = "WAITING_SCHEDULE"


    READY_TO_EXECUTE = "READY_TO_EXECUTE"


    EXECUTING = "EXECUTING"


    PUBLISHED = "PUBLISHED"


    FAILED = "FAILED"