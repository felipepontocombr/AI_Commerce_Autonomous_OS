from fastapi import APIRouter


from app.schemas.compliance_schema import (
    ComplianceCheck
)


from app.services.compliance_service import (
    check_compliance,
    compliance_history
)


router = APIRouter()



@router.post("/compliance/check")
def validate(
    data: ComplianceCheck
):

    return check_compliance(
        data.sku,
        data.title,
        data.description,
        data.keywords
    )



@router.get("/compliance")
def history():

    return {

        "validations":
        compliance_history()

    }