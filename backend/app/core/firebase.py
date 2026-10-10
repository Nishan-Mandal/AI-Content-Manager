import os
from typing import Optional
import firebase_admin
from firebase_admin import credentials, firestore, storage
from app.config import settings
from app.core.logger import logger

class FirebaseClient:
    """
    Singleton Firebase Client providing access to Cloud Firestore and Firebase Cloud Storage.
    Supports automatic resolution of Service Account JSON, Application Default Credentials,
    or explicit environment configuration.
    """
    _instance: Optional["FirebaseClient"] = None
    _initialized: bool = False

    def __new__(cls) -> "FirebaseClient":
        if cls._instance is None:
            cls._instance = super(FirebaseClient, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._init_firebase()
            self._initialized = True

    def _init_firebase(self):
        try:
            if not firebase_admin._apps:
                cred = None
                
                # 1. Check explicit credentials path in settings
                if settings.FIREBASE_CREDENTIALS_PATH and os.path.exists(settings.FIREBASE_CREDENTIALS_PATH):
                    logger.info(f"Initializing Firebase with credentials from: {settings.FIREBASE_CREDENTIALS_PATH}")
                    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
                
                # 2. Check root directory for serviceAccountKey.json or firebase_credentials.json
                elif os.path.exists("serviceAccountKey.json"):
                    logger.info("Initializing Firebase using local 'serviceAccountKey.json'")
                    cred = credentials.Certificate("serviceAccountKey.json")
                elif os.path.exists("firebase_credentials.json"):
                    logger.info("Initializing Firebase using local 'firebase_credentials.json'")
                    cred = credentials.Certificate("firebase_credentials.json")
                
                # 3. Fallback to Application Default Credentials (ADC)
                else:
                    logger.info("Initializing Firebase with Application Default Credentials / Project ID")
                    cred = credentials.ApplicationDefault()

                options = {}
                if settings.FIREBASE_PROJECT_ID:
                    options["projectId"] = settings.FIREBASE_PROJECT_ID
                if settings.FIREBASE_STORAGE_BUCKET:
                    options["storageBucket"] = settings.FIREBASE_STORAGE_BUCKET

                firebase_admin.initialize_app(cred, options)
                logger.success("Firebase Admin initialized successfully")

            self._db = firestore.client()
            
            # Storage Bucket
            bucket_name = settings.FIREBASE_STORAGE_BUCKET
            self._bucket = storage.bucket(bucket_name) if bucket_name else None
            
        except Exception as e:
            logger.warning(f"Firebase initialization warning: {e}. Running without database connection.")
            self._db = None
            self._bucket = None

    @property
    def db(self):
        return self._db

    @property
    def bucket(self):
        return self._bucket

    def is_ready(self) -> bool:
        return self._db is not None

    @property
    def is_initialized(self) -> bool:
        return self.is_ready()

    def initialize(self):
        """Explicit re-initialization if needed during startup."""
        self._init_firebase()

# Singleton instance
firebase_client = FirebaseClient()
