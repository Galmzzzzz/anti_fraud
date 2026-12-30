from authx import AuthX, AuthXConfig

from app.core.config import settings


authx_config = AuthXConfig()
authx_config.JWT_ACCESS_COOKIE_NAME = settings.jwt_access_cookie_name
authx_config.JWT_TOKEN_LOCATION = ["cookies"]
authx_config.JWT_SECRET_KEY = settings.jwt_secret_key
authx_config.JWT_COOKIE_CSRF_PROTECT = settings.jwt_cookie_csrf_protect

security = AuthX(config=authx_config)

