from collections import defaultdict



class LearningEngine:



    def analyze(
        self,
        executions
    ):


        marketplace_stats = defaultdict(
            lambda:{
                "total":0,
                "success":0
            }
        )



        for execution in executions:


            marketplace = execution.get(
                "marketplace"
            )


            status = execution.get(
                "status"
            )



            marketplace_stats[marketplace]["total"] += 1



            if status == "published":

                marketplace_stats[marketplace]["success"] += 1





        result = []



        for marketplace, stats in marketplace_stats.items():


            total = stats["total"]

            success = stats["success"]



            success_rate = (
                success /
                total
            ) * 100



            result.append({

                "marketplace":
                marketplace,


                "total_executions":
                total,


                "successful":
                success,


                "success_rate":
                round(
                    success_rate,
                    2
                ),


                "confidence":
                round(
                    success_rate / 100,
                    2
                )

            })



        return sorted(

            result,

            key=lambda x:
            x["success_rate"],

            reverse=True

        )