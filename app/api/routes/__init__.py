# Import all route modules
from app.api.routes import auth, users, papers, admin, chat

# Export all route modules
__all__ = ["auth", "users", "papers", "admin", "chat"]