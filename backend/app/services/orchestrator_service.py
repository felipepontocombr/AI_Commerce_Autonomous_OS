from app.orchestrator.publication_orchestrator import (
    PublicationOrchestrator
)


engine = PublicationOrchestrator()



def execute_publication(
    product,
    marketplace
):

    return engine.execute(
        product,
        marketplace
    )



def execution_history():

    return engine.history()