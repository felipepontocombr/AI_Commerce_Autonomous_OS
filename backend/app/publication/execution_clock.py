from datetime import datetime, timedelta



class ExecutionClock:



    def calculate_execution_time(
        self,
        delay_minutes
    ):


        now = datetime.utcnow()


        return (
            now
            +
            timedelta(
                minutes=delay_minutes
            )
        ).isoformat()