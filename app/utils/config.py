import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class Config:
    APP_NAME = os.getenv("APP_NAME", "Jugal FinOps App")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Base directories
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    INPUT_DIR = os.path.join(BASE_DIR, os.getenv("INPUT_DIR", "data/input"))
    OUTPUT_DIR = os.path.join(BASE_DIR, os.getenv("OUTPUT_DIR", "data/output"))
    PROCESSED_LOG = os.path.join(BASE_DIR, os.getenv("PROCESSED_LOG", "data/processed/processed_files.json"))
    KNOWLEDGE_BASE = os.path.join(BASE_DIR, os.getenv("KNOWLEDGE_BASE", "knowledge_base.json"))

    @classmethod
    def ensure_dirs(cls):
        """Ensure all required directories exist."""
        for path in [cls.INPUT_DIR, cls.OUTPUT_DIR, os.path.dirname(cls.PROCESSED_LOG)]:
            if not os.path.exists(path):
                os.makedirs(path, exist_ok=True)
