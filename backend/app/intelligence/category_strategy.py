class CategoryStrategy:



    def generate(
        self,
        intelligence
    ):


        group = intelligence.get(
            "category_group"
        )



        if group == "electronics":


            return {


                "priority_marketplaces":

                [

                    "tiktok_shop",

                    "amazon",

                    "mercado_livre"

                ],


                "creative_strategy":

                [

                    "ugc",

                    "demonstration",

                    "benefit_focus"

                ]


            }




        if group == "security":


            return {


                "priority_marketplaces":

                [

                    "mercado_livre",

                    "amazon",

                    "shopify"

                ],


                "creative_strategy":

                [

                    "problem_solution",

                    "trust",

                    "explanation"

                ]

            }





        if group == "fashion":


            return {


                "priority_marketplaces":

                [

                    "tiktok_shop",

                    "shopee",

                    "shopify"

                ],


                "creative_strategy":

                [

                    "ugc",

                    "try_on",

                    "lifestyle"

                ]

            }





        return {


            "priority_marketplaces":

            [

                "tiktok_shop",

                "mercado_livre"

            ],


            "creative_strategy":

            [

                "standard"

            ]

        }