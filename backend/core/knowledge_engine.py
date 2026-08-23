class KnowledgeEngine:
    def __init__(self):
        self.memory=[]

    def store(self,data):
        self.memory.append(data)