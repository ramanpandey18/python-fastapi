from app.core.database import Base, engine
from app.notification import models


Base.metadata.create_all(bind=engine)

print("Tables created.")