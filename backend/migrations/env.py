from alembic import context
from app.models import Base

# The application supplies a transaction and never puts a URL in alembic.ini.
connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=Base.metadata,
                  version_table="docmind_alembic_version")
with context.begin_transaction():
    context.run_migrations()
