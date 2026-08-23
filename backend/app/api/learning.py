from fastapi import APIRouter


from app.services.execution_history_service import (
    ExecutionHistoryService
)


from app.services.learning_service import (
    LearningService
)



router = APIRouter(
    prefix="/learning",
    tags=["Learning"]
)



history_service = ExecutionHistoryService()


learning_service = LearningService()



@router.get("/history")
def history():


    data = history_service.history()


    return {


        "status":
        "success",


        "total":
        len(
            data
        ),


        "data":
        data

    }




@router.get("/analyze")
def analyze():


    return {


        "status":
        "success",


        "learning":

        learning_service.analyze()

    }