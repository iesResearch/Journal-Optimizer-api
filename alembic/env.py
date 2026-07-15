import sys
from pathlib import Path

# 將項目根目錄添加到 Python 路徑
sys.path.append(str(Path(__file__).resolve().parents[1]))

from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context
from db import Base
from models.year_2024.jo_abstract import JOMetaAbstractModelModel
from models.jo_all_excel import JOMetaAllExcelModel
from models.year_2024.jo_log import JOMetaLogModel
from models.jo_country import JOMetaCountryModel
from models.year_2024.jo_elsevier_excel import JOMetaElsevierExcelModel
from models.year_2025.jo_scimagojr import JOScimagoJRModel
from models.year_2025.fields_of_study import FieldsOfStudyModel
from models.year_2024.jo_icr import JOMetaInternationalCollaborationRateModel
from models.jo_open_access import JOMetaOpenAccessModel
from models.year_2024.jo_springer_excel import JOMetaSpringerHybrid,JOMetaSpringerFullOpen
from models.jo_warning_journal import JOMetaWarningJournalModel
from models.year_2024.jo_user import JOMetaUserModel


# 從 config.py 導入 DB_URL
from config import DB_URL

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# 設置 sqlalchemy.url
config.set_main_option("sqlalchemy.url", DB_URL)

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()