from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List

class Settings(BaseSettings):
    APP_NAME: str = "Expense & Budget Tracker"
    SECRET_KEY: str = "CHANGE_ME_SUPER_SECRET"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_DB: str = "expense_budget"
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = ""

    CORS_ORIGINS: str = "http://localhost:8501"

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        # If password is empty, omit ":" part after user? SQLAlchemy expects user:pass@.
        # We keep it as user:password where password can be empty.
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"
            f"?charset=utf8mb4"
        )

    @property
    def cors_origins_list(self) -> List[str]:
        return [x.strip() for x in self.CORS_ORIGINS.split(",") if x.strip()]

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
