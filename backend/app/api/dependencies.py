from app.services.business_service import business_service, BusinessService
from app.services.article_service import article_service, ArticleService
from app.services.refinement_service import refinement_service, RefinementService
from app.repositories.log_repository import log_repository, LogRepository

def get_business_service() -> BusinessService:
    return business_service

def get_article_service() -> ArticleService:
    return article_service

def get_refinement_service() -> RefinementService:
    return refinement_service

def get_log_repository() -> LogRepository:
    return log_repository
