class PerformanceMemory:



    def analyze(
        self,
        publication
    ):


        success = (

            publication.get(
                "status"
            )
            ==
            "published"

        )



        return {


            "success":
            success,


            "score":
            100 if success else 0,


            "learning":

            "Estratégia registrada"

        }