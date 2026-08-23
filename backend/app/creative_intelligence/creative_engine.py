from datetime import datetime



class CreativeIntelligenceEngine:



    def __init__(self):

        self.creatives = []





    def analyze(

        self,

        classification

    ):


        category = classification.get(

            "category_group",

            ""

        )


        product_type = classification.get(

            "product_type",

            ""

        )


        selling_style = classification.get(

            "selling_style",

            ""

        )




        result = {



            "creative_source":

            "creative_intelligence_engine",



            "category":

            category,



            "product_type":

            product_type,



            "selling_style":

            selling_style,



            "hook_style":

            self.define_hook_style(

                selling_style

            ),



            "creative_format":

            self.define_format(

                category

            ),



            "emotion":

            self.define_emotion(

                category

            ),



            "created_at":

            datetime.utcnow().isoformat()



        }




        self.creatives.append(

            result

        )



        return result





    def define_hook_style(

        self,

        selling_style

    ):



        mapping = {



            "problem_solution":

            "dor_problema_solução",



            "demonstration":

            "demonstração_benefício",



            "benefit_focus":

            "benefício_direto",



            "comparison":

            "comparação"

        }



        return mapping.get(

            selling_style,

            "benefício_direto"

        )






    def define_format(

        self,

        category

    ):



        if category in [

            "security",

            "smart_home"

        ]:


            return [

                "UGC",

                "demonstração",

                "explicação"

            ]




        if category in [

            "fashion"

        ]:


            return [

                "influencer",

                "lifestyle",

                "provador"

            ]




        if category in [

            "beauty"

        ]:


            return [

                "transformação",

                "prova_social",

                "rotina"

            ]




        return [

            "UGC",

            "benefício",

            "demonstração"

        ]







    def define_emotion(

        self,

        category

    ):


        emotions = {



            "security":

            "segurança",



            "fashion":

            "desejo",



            "beauty":

            "autoestima",



            "electronics":

            "curiosidade"

        }



        return emotions.get(

            category,

            "curiosidade"

        )