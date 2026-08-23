from app.workflow.workflow_manager import WorkflowManager



manager = WorkflowManager()



class WorkflowEngine:



    def execute(
        self,
        product
    ):


        started = manager.start(
            product
        )


        return {


            "workflow":

            "started",


            "state":

            started

        }




    def next(
        self,
        sku,
        stage
    ):


        return manager.advance(

            sku,

            stage

        )



    def status(
        self,
        sku
    ):


        return manager.status(
            sku
        )