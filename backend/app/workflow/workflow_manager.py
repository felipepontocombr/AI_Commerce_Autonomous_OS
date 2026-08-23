from app.workflow.workflow_state import WorkflowState

from app.workflow.state_machine import WorkflowStateMachine



state_manager = WorkflowState()

state_machine = WorkflowStateMachine()



class WorkflowManager:



    def start(
        self,
        product
    ):


        sku = product.get(
            "sku"
        )


        return state_manager.create(
            sku
        )



    def advance(
        self,
        sku,
        stage
    ):


        next_stage = state_machine.next_state(
            stage
        )


        return state_manager.update(

            sku,

            next_stage,

            "continue_workflow"

        )



    def status(
        self,
        sku
    ):

        return state_manager.get(
            sku
        )