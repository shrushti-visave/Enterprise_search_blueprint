from app.ingestion.models import IngestionResult
from app.security.models import Principal


def can_read_document(principal: Principal, document: IngestionResult) -> bool:
    if principal.tenant_id != document.tenant_id:
        return False
    if not principal.can_read_classification(document.metadata.classification):
        return False
    return (
        principal.subject == document.owner_id
        or bool(principal.roles.intersection(document.access_roles))
        or (
            principal.department is not None
            and principal.department == document.access_department
        )
    )
