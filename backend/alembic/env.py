from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.database.base import Base
import app.models.user  # noqa: F401 - register models with Base.metadata
import app.models.citizen_profile  # noqa: F401 - register Module 2 profile model
import app.models.family_detail  # noqa: F401 - register Module 2 family model
import app.models.scheme_category  # noqa: F401 - register Module 3 category model
import app.models.scheme  # noqa: F401 - register Module 3 scheme & discovery models
import app.models.scheme_document  # noqa: F401 - register Module 3 scheme document models
import app.models.eligibility_rule  # noqa: F401 - register Module 4 eligibility rules
import app.models.eligibility_assessment  # noqa: F401 - register Module 4 assessments
import app.models.eligibility_assessment_detail  # noqa: F401 - register Module 4 assessment details
import app.models.citizen_document  # noqa: F401 - register Module 5 citizen documents
import app.models.scheme_document_requirement  # noqa: F401 - register Module 5 doc requirements
import app.models.document_verification  # noqa: F401 - register Module 5 verification audit trail
import app.models.document_ocr_job  # noqa: F401 - register Module 6 OCR jobs
import app.models.document_extracted_data  # noqa: F401 - register Module 6 extracted structured data
import app.models.scheme_application_form  # noqa: F401 - register Module 7 scheme forms
import app.models.scheme_application_form_field  # noqa: F401 - register Module 7 form fields
import app.models.citizen_application  # noqa: F401 - register Module 7 citizen applications
import app.models.application_tracking_record  # noqa: F401 - register Module 9 tracking records
import app.models.application_status_history  # noqa: F401 - register Module 9 status history
import app.models.application_notification  # noqa: F401 - register Module 9 notifications
import app.models.application_submission  # noqa: F401 - register Module 8 application submissions

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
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
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
