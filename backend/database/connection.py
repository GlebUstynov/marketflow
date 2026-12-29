import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, URL



def get_engine() -> Engine:
    password = os.environ["MARKETFLOW_DB_PASSWORD"]
    url = URL.create(
        drivername="postgresql+psycopg2",
        username="marketflow_user",
        password=password,
        host="localhost",
        port=5432,
        database="marketflow"
    )
    engine = create_engine(url)
    return engine

    