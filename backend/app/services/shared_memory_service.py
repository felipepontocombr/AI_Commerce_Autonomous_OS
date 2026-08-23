from app.shared_memory.shared_memory_engine import (
    SharedMemoryEngine
)


engine = SharedMemoryEngine()



def save_shared_memory(
    agent,
    category,
    content
):

    return engine.store(
        agent,
        category,
        content
    )



def get_shared_memory(
    category=None
):

    return engine.search(
        category
    )