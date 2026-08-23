from app.intelligence.decision_engine import DecisionEngine


decision_engine = DecisionEngine()


def create_decision(
    agent,
    problem,
    context
):

    return decision_engine.decide(
        agent,
        problem,
        context
    )


def get_decisions():

    return decision_engine.history()