class DelayPolicy:


    def __init__(self):

        self.counter = 0



    def calculate_delay(
        self
    ):


        delays = [

            10,

            12,

            14,

            11,

            15

        ]


        delay = delays[
            self.counter %
            len(delays)
        ]


        self.counter += 1


        return delay