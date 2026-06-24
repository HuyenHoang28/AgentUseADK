from functools import lru_cache

from app.config import get_settings
from app.services.exam_service import ExamService
from app.services.ingestion_service import IngestionService
from app.services.metadata_service import MetadataService
from app.services.retrieval_service import RetrievalService
from app.services.storage_service import StorageService


@lru_cache
def get_metadata_service() -> MetadataService:
    return MetadataService(get_settings())


@lru_cache
def get_retrieval_service() -> RetrievalService:
    return RetrievalService(get_settings(), get_metadata_service())


@lru_cache
def get_storage_service() -> StorageService:
    return StorageService(get_settings())


@lru_cache
def get_ingestion_service() -> IngestionService:
    return IngestionService(get_metadata_service(), get_retrieval_service())


@lru_cache
def get_exam_service() -> ExamService:
    return ExamService()

