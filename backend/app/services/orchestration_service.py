from app.orchestration.orchestrator import AutonomousOrchestrator


orchestrator = AutonomousOrchestrator()



def process_request(
    request,
    agent
):

    return orchestrator.execute(
        request,
        agent
    )



def get_history():

    return orchestrator.history()