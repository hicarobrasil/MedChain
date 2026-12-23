import os

# Set dummy environment variables for testing
os.environ["JWT_SECRET"] = (
    "this-is-a-very-long-secret-key-that-is-at-least-32-chars-long"
)
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
# Disable background tasks
os.environ["DISABLE_BACKGROUND_TASKS"] = "1"
os.environ["POSTGRES_PORT"] = "5432"
os.environ["POSTGRES_USER"] = "test"
os.environ["POSTGRES_PASSWORD"] = "test"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["MEDICAL_RECORDS_API_AMAZON_S3_ACCESS_KEY_ID"] = "test"
os.environ["MEDICAL_RECORDS_API_AMAZON_S3_SECRET_ACCESS_KEY"] = "test"
os.environ["MEDICAL_RECORDS_API_AMAZON_S3_MEDICAL_RECORD_FILES_BUCKET_ID"] = "test"
os.environ["SMTP_SERVER"] = "localhost"
os.environ["SMTP_PORT"] = "25"
os.environ["SMTP_USER"] = "test"
os.environ["SMTP_PASSWORD"] = "test"
os.environ["EMAIL_FROM"] = "test"
os.environ["MEDICAL_RECORDS_API_CRYPTO_KEY"] = (
    "Jjthyc8s3G18ZiSIHJbZnnuziy3Wh9I7TFjmc9jI6ag="
)

# Carrega a aplicação com o banco de teste antes da coleta dos módulos.
from app.tests import app
