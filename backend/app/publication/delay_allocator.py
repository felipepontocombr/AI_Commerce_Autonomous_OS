from random import randint



class DelayAllocator:


    def __init__(self):

        self.minimum = 10

        self.maximum = 15



    def allocate(
        self,
        position
    ):


        base_delay = self.minimum + (
            position % 3
        )


        if base_delay > self.maximum:

            base_delay = self.maximum



        return {

            "queue_position":
            position,


            "delay_minutes":
            base_delay

        }