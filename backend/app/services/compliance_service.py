from app.compliance.compliance_engine import ComplianceEngine


engine = ComplianceEngine()



def check_compliance(
    sku,
    title,
    description,
    keywords
):

    listing = {

        "sku": sku,

        "title": title,

        "description": description,

        "keywords": keywords

    }


    return engine.validate_listing(
        listing
    )



def compliance_history():

    return engine.history()