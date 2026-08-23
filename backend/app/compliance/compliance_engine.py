from datetime import datetime


class ComplianceEngine:


    def __init__(self):

        self.validations = []



    def validate_listing(
        self,
        listing
    ):


        errors = []


        if not listing.get("title"):

            errors.append(
                "Título obrigatório"
            )


        if not listing.get("description"):

            errors.append(
                "Descrição obrigatória"
            )


        if not listing.get("keywords"):

            errors.append(
                "Palavras-chave obrigatórias"
            )


        approved = len(errors) == 0


        result = {

            "sku":
            listing.get("sku"),


            "approved":
            approved,


            "errors":
            errors,


            "compliance_status":
            "approved"
            if approved
            else
            "needs_revision",


            "validated_at":
            datetime.utcnow().isoformat()

        }


        self.validations.append(result)


        return result



    def history(self):

        return self.validations