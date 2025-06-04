from pymongo import MongoClient
import logging
from datetime import datetime, timezone
import configparser

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class MongoHelper:
    def __init__(self, config):
        self.mongo_uri = config.get("mongo_uri")
        self.database_name = config.get("database_name", "st2")
        self.collection_name = config.get("collection_name", "action_executions")

        # Fallback to st2.docker.conf if no config present
        if not self.mongo_uri:
            fallback_config = self._load_st2_docker_config()
            self.mongo_uri = self.mongo_uri or fallback_config.get("mongo_uri")
            self.database_name = self.database_name or fallback_config.get("database_name")

        # Initialize MongoDB client
        self.client = MongoClient(self.mongo_uri)
        self.db = self.client[self.database_name]
        self.collection = self.db[self.collection_name]

    @staticmethod
    def _load_st2_docker_config(path="/etc/st2/st2.docker.conf"):
        logger.info("....Reading st2.docker.conf Mongo...")
        """Reads and parses st2.docker.conf file for MongoDB connection without using os."""
        fallback = {
            "mongo_uri": "mongodb://mongo:27017",
            "database_name": "st2"
        }

        try:
            config_parser = configparser.ConfigParser()
            with open(path, "r") as f:
                config_parser.read_file(f)

            db_section = config_parser["database"]

            host = db_section.get("host", fallback["mongo_uri"])
            username = db_section.get("username", "")
            password = db_section.get("password", "")
            db_name = db_section.get("db_name", fallback["database_name"])

            if username and password:
                if "@" not in host and "://" in host:
                    scheme, rest = host.split("://", 1)
                    host = f"{scheme}://{username}:{password}@{rest}"
            else:
                logger.info("No MongoDB credentials found in st2.docker.conf, proceeding without auth.")

            return {
                "mongo_uri": host,
                "database_name": db_name
            }

        except Exception as e:
            logger.warning(f"Failed to load or parse {path}: {str(e)}. Using fallback config.")
            return fallback

    @staticmethod
    def build_execution_document(action_execution_id, execution_id, status):
        """Constructs an execution document with default values."""
        now = datetime.now(timezone.utc)
        return {
            "action_execution_id": action_execution_id,
            "execution_id": execution_id,
            "status": status,
            "created_on": now,
            "updated_on": now,
            "update_sent": False  # Default Boolean value
        }

    def save_execution(self, action_execution_id, execution_id, status):
        """Save execution details to MongoDB."""
        try:
            document = self.build_execution_document(action_execution_id,execution_id, status)
            self.collection.insert_one(document)
            logger.info(f"Saved execution record to MongoDB: {document}")
        except Exception as e:
            logger.error(f"Failed to save execution record to MongoDB: {str(e)}")

    def find_execution_by_id(self, execution_id):
        """Find an execution by its execution_id."""
        try:
            return self.collection.find_one({"execution_id": execution_id})
        except Exception as e:
            logger.error(f"Failed to find execution record for execution_id {execution_id}: {str(e)}")
            return None

    def get_all_executions(self):
        """Fetch all execution records from MongoDB."""
        try:
            return list(self.collection.find({}, {"_id": 0}))  # Exclude MongoDB's internal `_id` field
        except Exception as e:
            logger.error(f"Failed to fetch execution records: {str(e)}")
            return []

    def delete_executions_by_ids(self, execution_ids):
        """Delete executions from MongoDB based on execution IDs."""
        try:
            result = self.collection.delete_many({"execution_id": {"$in": execution_ids}})
            logger.info(f"Deleted {result.deleted_count} execution(s) from MongoDB.")
            return result.deleted_count
        except Exception as e:
            logger.error(f"Failed to delete execution records: {str(e)}")
            return 0