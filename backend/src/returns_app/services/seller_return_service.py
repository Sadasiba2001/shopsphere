from src.returns_app.exceptions import ReturnNotFound
from src.returns_app.repositories.return_repository import ReturnRepository
from src.returns_app.services.return_workflow_service import ReturnWorkflowService
from src.shops_app.services.shop_service import ShopService


class SellerReturnService:

    def __init__(self, return_repository=ReturnRepository, workflow=None, shop_service=None):
        self._return_repository = return_repository
        self._workflow = workflow or ReturnWorkflowService()
        self._shop_service = shop_service or ShopService()

    def list_shop_returns(self, owner, status=None, ordering=None):
        shop = self._shop_service.get_my_shop(owner)
        return self._return_repository.list_for_shop(shop.id, status, ordering)

    def get_shop_return(self, owner, return_id):
        shop = self._shop_service.get_my_shop(owner)
        return_request = self._return_repository.get_for_shop(return_id, shop.id)
        if return_request is None:
            raise ReturnNotFound()
        return return_request

    def respond(self, owner, return_id, transition, note):
        self._workflow.apply(self.get_shop_return(owner, return_id), transition, owner, note)
        return self.get_shop_return(owner, return_id)
