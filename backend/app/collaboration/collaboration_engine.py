from datetime import datetime


class CollaborationEngine:


    def __init__(self):

        self.sessions = []


    def collaborate(
        self,
        task,
        agents
    ):


        responses = []


        for agent in agents:

            responses.append({

                "agent": agent,

                "analysis":
                f"{agent} analisou a tarefa: {task}"

            })


        result = {

            "task": task,

            "participants":
            len(agents),

            "responses":
            responses,

            "created_at":
            datetime.utcnow().isoformat()

        }


        self.sessions.append(result)


        return result



    def history(self):

        return self.sessions