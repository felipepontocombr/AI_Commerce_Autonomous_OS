from datetime import datetime


class KnowledgeEngine:

    def __init__(self):
        self.knowledge = []


    def add_knowledge(
        self,
        category,
        title,
        content
    ):

        item = {
            "category": category,
            "title": title,
            "content": content,
            "created_at": datetime.utcnow().isoformat()
        }

        self.knowledge.append(item)

        return item


    def search(
        self,
        category=None
    ):

        if category:

            return [
                item
                for item in self.knowledge
                if item["category"] == category
            ]

        return self.knowledge