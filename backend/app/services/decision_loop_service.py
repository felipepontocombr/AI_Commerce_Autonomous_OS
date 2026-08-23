from app.decision_loop.loop_engine import (
    DecisionLoopEngine
)

from app.decision_loop.strategy_engine import (
    StrategyEngine
)

from app.decision_loop.result_learning import (
    ResultLearningEngine
)


loop_engine = DecisionLoopEngine()

strategy_engine = StrategyEngine()

learning_engine = ResultLearningEngine()



def run_decision_loop(
    product
):

    return loop_engine.run(
        product
    )



def create_strategy(
    analysis
):

    return strategy_engine.create_strategy(
        analysis
    )



def register_learning(
    sku,
    result
):

    return learning_engine.register_result(
        sku,
        result
    )



def decision_history():

    return loop_engine.history()