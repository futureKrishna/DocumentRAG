import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import sessionmaker

load_dotenv()

DATABASE_URL = URL.create(
    drivername="mysql+mysqldb",  # mysqlclient driver
    username=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD") or None,
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=int(os.getenv("DB_PORT", "3306")),
    database=os.getenv("DB_NAME", "pdfrag"),
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


if __name__ == "__main__":
    with engine.connect() as conn:
        print(conn.execute(text("SELECT DATABASE(), VERSION()")).one())
