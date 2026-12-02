from sqlmodel import SQLModel, create_engine, Session
from pathlib import Path
from sqlalchemy import event
from sqlmodel import SQLModel, create_engine, Session

# Nom du fichier de la base de données SQLite
sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

# Création du moteur de connexion
engine = create_engine(sqlite_url, echo=True)

def create_db_and_tables():
    """Crée toutes les tables définies avec SQLModel"""
    SQLModel.metadata.create_all(engine)

def get_session():
    """Fournit une session de base de données (utile pour les dépendances FastAPI)"""
    with Session(engine) as session:
        yield session
        
        
# # Chemin vers la base de données SQLite
# DB_PATH = Path(__file__).resolve().parent.parent.parent / "4a-isi-projet-db" / "data.db"
# DB_PATH.parent.mkdir(parents=True, exist_ok=True)
# sqlite_url = f"sqlite:///{DB_PATH}"

# # Création du moteur de connexion
# engine = create_engine(sqlite_url, echo=True, connect_args={"check_same_thread": False})


# @event.listens_for(engine, "connect")
# def set_sqlite_pragma(dbapi_connection, connection_record):
#     cursor = dbapi_connection.cursor()
#     cursor.execute("PRAGMA foreign_keys=ON")
#     cursor.close()

# def create_db_and_tables():
#     """Crée toutes les tables définies avec SQLModel"""
#     SQLModel.metadata.create_all(engine)

# def get_session():
#     """Fournit une session de base de données (utile pour les dépendances FastAPI)"""
#     with Session(engine) as session:
#         yield session
