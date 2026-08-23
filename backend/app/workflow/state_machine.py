class WorkflowStateMachine:


    transitions = {


        "IMPORTED":
        "ANALYZING",


        "ANALYZING":
        "OPTIMIZING",


        "OPTIMIZING":
        "COMPLIANCE_CHECK",


        "COMPLIANCE_CHECK":
        "SECURITY_CHECK",


        "SECURITY_CHECK":
        "QUEUED",


        "QUEUED":
        "EXECUTING",


        "EXECUTING":
        "WAITING_SCHEDULE",


        "WAITING_SCHEDULE":
        "PUBLISHED",


        "PUBLISHED":
        "LEARNING"

    }



    def next_state(
        self,
        current_state
    ):


        return self.transitions.get(
            current_state
        )