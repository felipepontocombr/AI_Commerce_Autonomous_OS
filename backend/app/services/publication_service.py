from app.publication.queue_engine import (
    PublicationQueueEngine
)



engine = PublicationQueueEngine()



def enqueue_product(
    sku,
    title,
    priority
):


    product = {

        "sku": sku,

        "title": title,

        "priority": priority

    }


    return engine.add_to_queue(
        product
    )



def process_queue():

    return engine.process_next()



def queue_history():

    return engine.history()