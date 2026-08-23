from datetime import datetime



class CreativeIntelligenceService:



    def analyze(

        self,

        product,

        intelligence

    ):



        category_group = (

            intelligence

            .get(

                "classification",

                {}

            )

            .get(

                "category_group",

                "general"

            )

        )



        product_type = (

            intelligence

            .get(

                "classification",

                {}

            )

            .get(

                "product_type",

                "product"

            )

        )



        selling_style = (

            intelligence

            .get(

                "classification",

                {}

            )

            .get(

                "selling_style",

                "benefit"

            )

        )





        creative_strategy = []



        if selling_style == "problem_solution":


            creative_strategy = [

                "problem_solution",

                "trust",

                "explanation"

            ]


            hook_style = "dor_problema_solução"


            emotion = "segurança"




        elif selling_style == "demonstration":


            creative_strategy = [

                "UGC",

                "demonstração",

                "benefit_focus"

            ]


            hook_style = "demonstração"


            emotion = "curiosidade"




        else:


            creative_strategy = [

                "benefit_focus",

                "UGC"

            ]


            hook_style = "benefício"


            emotion = "desejo"






        return {



            "creative_source":

            "creative_intelligence_engine",



            "category":

            category_group,



            "product_type":

            product_type,



            "selling_style":

            selling_style,



            "hook_style":

            hook_style,



            "creative_strategy":

            creative_strategy,



            "emotion":

            emotion,



            "created_at":

            datetime.utcnow().isoformat()

        }