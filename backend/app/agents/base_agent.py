class BaseAgent:

    def __init__(
        self,
        name,
        role,
        department,
        objective
    ):
        self.name = name
        self.role = role
        self.department = department
        self.objective = objective
        self.status = "active"


    def profile(self):
        return {
            "name": self.name,
            "role": self.role,
            "department": self.department,
            "objective": self.objective,
            "status": self.status
        }