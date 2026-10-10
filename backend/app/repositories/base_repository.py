from typing import Dict, Any, Optional, List
from app.core.firebase import firebase_client
from app.core.logger import logger

class BaseRepository:
    """
    Base Repository providing common Firestore access methods.
    Does not use mock data or offline storage.
    """
    def __init__(self, collection_name: str):
        self.collection_name = collection_name

    @property
    def db(self):
        return firebase_client.db

    @property
    def is_connected(self) -> bool:
        return firebase_client.is_ready()

    async def get_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        if not self.is_connected:
            logger.warning(f"Firestore not connected. Unable to fetch doc '{doc_id}' from '{self.collection_name}'.")
            return None
        try:
            doc_ref = self.db.collection(self.collection_name).document(doc_id)
            doc = doc_ref.get()
            if doc.exists:
                data = doc.to_dict()
                data["id"] = doc.id
                return data
            return None
        except Exception as e:
            logger.error(f"Error reading doc {doc_id} from {self.collection_name}: {e}")
            return None

    async def set_doc(self, doc_id: str, data: Dict[str, Any], merge: bool = True) -> bool:
        if not self.is_connected:
            logger.warning(f"Firestore not connected. Unable to write doc '{doc_id}' to '{self.collection_name}'.")
            return False
        try:
            doc_ref = self.db.collection(self.collection_name).document(doc_id)
            doc_ref.set(data, merge=merge)
            return True
        except Exception as e:
            logger.error(f"Error setting doc {doc_id} in {self.collection_name}: {e}")
            return False

    async def update_doc(self, doc_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not self.is_connected:
            logger.warning(f"Firestore not connected. Unable to update doc '{doc_id}' in '{self.collection_name}'.")
            return None
        try:
            doc_ref = self.db.collection(self.collection_name).document(doc_id)
            doc_ref.update(data)
            return await self.get_by_id(doc_id)
        except Exception as e:
            logger.error(f"Error updating doc {doc_id} in {self.collection_name}: {e}")
            return None

    async def list_all(self, limit: int = 50) -> List[Dict[str, Any]]:
        if not self.is_connected:
            logger.warning(f"Firestore not connected. Returning empty list for collection '{self.collection_name}'.")
            return []
        try:
            docs = self.db.collection(self.collection_name).limit(limit).stream()
            results = []
            for d in docs:
                item = d.to_dict()
                item["id"] = d.id
                results.append(item)
            return results
        except Exception as e:
            logger.error(f"Error listing docs from {self.collection_name}: {e}")
            return []

    async def query_by_field(self, field: str, value: Any, limit: int = 50) -> List[Dict[str, Any]]:
        if not self.is_connected:
            logger.warning(f"Firestore not connected. Returning empty list for query on '{self.collection_name}'.")
            return []
        try:
            query = self.db.collection(self.collection_name).where(field, "==", value).limit(limit)
            docs = query.stream()
            results = []
            for d in docs:
                item = d.to_dict()
                item["id"] = d.id
                results.append(item)
            return results
        except Exception as e:
            logger.error(f"Error querying {self.collection_name} where {field}=={value}: {e}")
            return []
