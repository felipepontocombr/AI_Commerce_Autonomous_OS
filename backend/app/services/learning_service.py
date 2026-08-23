from app.learning.learning_repository import (
    LearningRepository
)


from app.learning.learning_engine import (
    LearningEngine
)



repository = LearningRepository()

engine = LearningEngine()



class LearningService:



    def analyze(self):


        executions = repository.history()


        analysis = engine.analyze(
            executions
        )


        return {


            "total_executions":

            len(
                executions
            ),


            "marketplace_analysis":

            analysis

        }



    def history(self):


        return repository.history()