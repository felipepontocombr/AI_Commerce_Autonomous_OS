from fastapi import APIRouter


from app.schemas.security_schema import (
    SecurityCheck
)


from app.services.security_service import (
    check_security,
    security_history
)


router = APIRouter()



@router.post("/security/check")
def check(
    data: SecurityCheck
):

    return check_security(
        data.sku,
        data.marketplace
    )



@router.get("/security")
def history():

    return {

        "security":
        security_history()

    }