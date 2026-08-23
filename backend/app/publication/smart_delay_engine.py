from datetime import datetime, timedelta


class SmartDelayEngine:


    def __init__(self):

        self.counter = 0

        self.delay_sequence = [

            10,

            12,

            14,

            11,

            15

        ]



    def calculate_delay(self):


        delay = self.delay_sequence[
            self.counter %
            len(self.delay_sequence)
        ]


        self.counter += 1


        return delay



    def calculate_schedule(self):


        delay = self.calculate_delay()


        scheduled_at = (

            datetime.utcnow()

            +

            timedelta(
                minutes=delay
            )

        )


        return {


            "delay_minutes":
            delay,


            "scheduled_at":
            scheduled_at.isoformat()

        }