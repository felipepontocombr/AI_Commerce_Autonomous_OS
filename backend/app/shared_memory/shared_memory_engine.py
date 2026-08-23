from datetime import datetime


class SharedMemoryEngine:


    def __init__(self):

        self.memories = []


    def store(
        self,
        agent,
        category,
        content
    ):


        memory = {

            "agent": agent,

            "category": category,

            "content": content,

            "created_at":
            datetime.utcnow().isoformat()

        }


        self.memories.append(memory)


        return memory



    def search(
        self,
        category=None
    ):


        if category:

            return [

                memory

                for memory in self.memories

                if memory["category"] == category

            ]


        return self.memories