from fastapi import APIRouter

from app.agents.agent_executor import AgentExecutor


router = APIRouter()


executor = AgentExecutor()



@router.get("/agents/brain")
def list_agents():

    return {

        "agents":
        executor.agents()

    }



@router.post("/agents/execute")
def execute_agent(
    data: dict
):

    return executor.execute(

        data.get("agent"),

        data.get("task")

    )



@router.get("/agents/history")
def agent_history():

    return {

        "history":
        executor.history()

    }