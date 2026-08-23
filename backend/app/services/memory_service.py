from app.intelligence.memory_engine import MemoryEngine


memory_engine = MemoryEngine()


def save_memory(
    agent,
    memory_type,
    content
):

    return memory_engine.remember(
        agent,
        memory_type,
        content
    )


def get_agent_memory(agent):

    return memory_engine.recall(agent)