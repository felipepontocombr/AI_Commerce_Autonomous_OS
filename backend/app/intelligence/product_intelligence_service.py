from app.intelligence.product_classifier import (
    ProductClassifier
)


from app.intelligence.category_strategy import (
    CategoryStrategy
)




classifier = ProductClassifier()

strategy = CategoryStrategy()



class ProductIntelligenceService:



    def analyze(
        self,
        product
    ):


        classification = classifier.classify(

            product.get(
                "name"
            ),

            product.get(
                "category"
            )

        )



        category_strategy = strategy.generate(

            classification

        )



        return {


            "sku":

            product.get(
                "sku"
            ),


            "classification":

            classification,



            "strategy":

            category_strategy


        }