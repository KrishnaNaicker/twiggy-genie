from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.engine import psycopg_url
from app.settings import Settings
from seed.load import load_catalogue


def main() -> None:
    engine = create_engine(psycopg_url(Settings().database_url))
    with Session(engine) as session, session.begin():
        restaurants, dishes = load_catalogue(session)
    print(f"Loaded {restaurants} restaurants and {dishes} dishes.")


if __name__ == "__main__":
    main()
