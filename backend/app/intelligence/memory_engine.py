from datetime import datetime


class MemoryEngine:

    def __init__(self):
        self.memories = []


    def remember(
        self,
        agent,
        memory_type,
        content
    ):

        memory = {
            "agent": agent,
            "type": memory_type,
            "content": content,
            "created_at": datetime.utcnow().isoformat()
        }

        self.memories.append(memory)

        return memory


    def recall(self, agent):

        return [
            memory
            for memory in self.memories
            if memory["agent"] == agent
        ]


    def all_memories(self):

        return self.memories