from app.agents.agent_manager import AgentManager



manager = AgentManager()



class AgentExecutor:


    def execute(
        self,
        agent,
        task
    ):


        return manager.register_action(

            agent,

            task

        )


    def agents(self):

        return manager.get_agents()


    def history(self):

        return manager.history()