from app.collaboration.collaboration_engine import CollaborationEngine


engine = CollaborationEngine()



def execute_collaboration(
    task,
    agents
):

    return engine.collaborate(
        task,
        agents
    )



def collaboration_history():

    return engine.history()