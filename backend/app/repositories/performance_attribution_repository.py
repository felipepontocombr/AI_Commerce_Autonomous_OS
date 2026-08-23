from app.database.connection import SessionLocal
from app.models.product import ProductModel
from app.models.publication_execution import PublicationExecutionModel
from app.models.publication_queue import PublicationQueueModel
from app.models.workflow_execution import WorkflowExecutionModel
from app.repositories.execution_repository import ExecutionRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.publication_repository import PublicationRepository
from app.repositories.workflow_execution_repository import WorkflowExecutionRepository


class PerformanceAttributionRepository:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def workflow_by_run_id(self, run_id):
        if not run_id:
            return None
        db = self.session_factory()
        try:
            record = (
                db.query(WorkflowExecutionModel)
                .filter(WorkflowExecutionModel.run_id == run_id)
                .one_or_none()
            )
            return (
                WorkflowExecutionRepository.to_dict(record)
                if record
                else None
            )
        finally:
            db.close()

    def latest_workflow_by_sku(self, sku):
        db = self.session_factory()
        try:
            record = (
                db.query(WorkflowExecutionModel)
                .filter(WorkflowExecutionModel.sku == sku)
                .order_by(
                    WorkflowExecutionModel.created_at.desc(),
                    WorkflowExecutionModel.id.desc(),
                )
                .first()
            )
            return (
                WorkflowExecutionRepository.to_dict(record)
                if record
                else None
            )
        finally:
            db.close()

    def queue_by_id(self, queue_id):
        if not queue_id:
            return None
        db = self.session_factory()
        try:
            record = (
                db.query(PublicationQueueModel)
                .filter(PublicationQueueModel.id == queue_id)
                .one_or_none()
            )
            return PublicationRepository.to_dict(record) if record else None
        finally:
            db.close()

    def queue_by_run_id(self, run_id):
        if not run_id:
            return None
        db = self.session_factory()
        try:
            record = (
                db.query(PublicationQueueModel)
                .filter(PublicationQueueModel.workflow_run_id == run_id)
                .one_or_none()
            )
            return PublicationRepository.to_dict(record) if record else None
        finally:
            db.close()

    def latest_queue_by_sku(self, sku):
        db = self.session_factory()
        try:
            record = (
                db.query(PublicationQueueModel)
                .filter(PublicationQueueModel.sku == sku)
                .order_by(PublicationQueueModel.id.desc())
                .first()
            )
            return PublicationRepository.to_dict(record) if record else None
        finally:
            db.close()

    def execution_by_id(self, execution_id):
        if not execution_id:
            return None
        db = self.session_factory()
        try:
            record = (
                db.query(PublicationExecutionModel)
                .filter(PublicationExecutionModel.id == execution_id)
                .one_or_none()
            )
            return ExecutionRepository.to_dict(record) if record else None
        finally:
            db.close()

    def latest_execution_by_queue_id(self, queue_id, marketplace=None):
        if not queue_id:
            return None
        db = self.session_factory()
        try:
            query = db.query(PublicationExecutionModel).filter(
                PublicationExecutionModel.publication_queue_id == queue_id
            )
            if marketplace:
                query = query.filter(
                    PublicationExecutionModel.marketplace == marketplace
                )
            record = (
                query.order_by(
                    PublicationExecutionModel.execution_time.desc(),
                    PublicationExecutionModel.id.desc(),
                )
                .first()
            )
            return ExecutionRepository.to_dict(record) if record else None
        finally:
            db.close()

    def latest_execution_by_sku_marketplace(self, sku, marketplace):
        db = self.session_factory()
        try:
            record = (
                db.query(PublicationExecutionModel)
                .filter(
                    PublicationExecutionModel.sku == sku,
                    PublicationExecutionModel.marketplace == marketplace,
                )
                .order_by(
                    PublicationExecutionModel.execution_time.desc(),
                    PublicationExecutionModel.id.desc(),
                )
                .first()
            )
            return ExecutionRepository.to_dict(record) if record else None
        finally:
            db.close()

    def product_by_sku(self, sku):
        db = self.session_factory()
        try:
            record = (
                db.query(ProductModel)
                .filter(ProductModel.sku == sku)
                .one_or_none()
            )
            return ProductRepository.to_dict(record) if record else None
        finally:
            db.close()
