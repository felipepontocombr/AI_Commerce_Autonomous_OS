class ProductClassifier:


    def classify(
        self,
        name,
        category
    ):


        text = (

            str(name) +
            " " +
            str(category)

        ).lower()



        if any(

            word in text

            for word in [

                "fone",
                "headset",
                "mouse",
                "teclado",
                "gamer",
                "smartwatch",
                "bluetooth"

            ]

        ):

            return {

                "category_group":
                "electronics",


                "product_type":
                "technology",


                "selling_style":
                "demonstration"

            }



        if any(

            word in text

            for word in [

                "camera",
                "wifi",
                "segurança",
                "alarme"

            ]

        ):


            return {

                "category_group":
                "security",


                "product_type":
                "smart_home",


                "selling_style":
                "problem_solution"

            }



        if any(

            word in text

            for word in [

                "camisa",
                "vestido",
                "calça",
                "blusa",
                "moda"

            ]

        ):


            return {


                "category_group":
                "fashion",


                "product_type":
                "apparel",


                "selling_style":
                "ugc"

            }




        return {


            "category_group":
            "general",


            "product_type":
            "general_product",


            "selling_style":
            "standard"


        }