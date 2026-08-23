from abc import ABC, abstractmethod



class MarketplaceAdapter(ABC):


    @abstractmethod
    def publish_product(
        self,
        product
    ):

        pass



    @abstractmethod
    def update_product(
        self,
        product_id,
        data
    ):

        pass



    @abstractmethod
    def remove_product(
        self,
        product_id
    ):

        pass