from datetime import datetime


class WorkflowState:


    def __init__(self):

        self.states = {}



    def create(
        self,
        sku
    ):


        state = {

            "sku":
            sku,

            "current_stage":
            "IMPORTED",

            "completed_stages":
            [],

            "next_action":
            "analyze_product",

            "created_at":
            datetime.utcnow().isoformat()

        }


        self.states[sku] = state


        return state




    def update(
        self,
        sku,
        stage,
        next_action
    ):


        state = self.states.get(
            sku
        )


        if not state:

            return None



        state["current_stage"] = stage


        if stage not in state["completed_stages"]:

            state["completed_stages"].append(
                stage
            )


        state["next_action"] = next_action


        state["updated_at"] = (
            datetime.utcnow().isoformat()
        )


        return state




    def get(
        self,
        sku
    ):

        return self.states.get(
            sku
        )



    def history(self):

        return self.states