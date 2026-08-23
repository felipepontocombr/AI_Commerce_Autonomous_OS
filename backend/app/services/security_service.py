from app.security.security_engine import SecurityEngine


engine = SecurityEngine()



def check_security(
    sku,
    title,
    description,
    keywords,
    marketplace
):


    product = {


        "sku":
        sku,


        "title":
        title,


        "description":
        description,


        "keywords":
        keywords,


        "marketplace":
        marketplace


    }



    return engine.validate(
        product
    )



def security_history():

    return engine.history()