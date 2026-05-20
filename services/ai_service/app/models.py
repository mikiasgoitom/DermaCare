# AI service models — reuses case models from case_service
# The AI service primarily reads/writes analysis_predictions and analysis_cases
# from the shared database. No additional models are needed.

from shared.db import Base

# Re-export Base for Alembic discovery — all tables are defined in other services.
# If AI-specific tables are needed in the future, define them here.
