from datetime import datetime


class DecisionEngine:

    def __init__(self):
        self.decisions = []


    def decide(
        self,
        agent,
        problem,
        context
    ):

        decision = {

            "agent": agent,

            "problem": problem,

            "context": context,

            "decision":
            "Analisar dados e criar plano de ação",

            "reason":
            "Decisão baseada nas informações disponíveis",

            "confidence":
            0.75,

            "created_at":
            datetime.utcnow().isoformat()
        }


        self.decisions.append(decision)

        return decision


    def history(self):

        return self.decisions