import os

OPENWEATHER_API_KEY        = os.getenv("OPENWEATHER_API_KEY", "bd5e378503939ddaee76f12ad7a97608")
OWM_BASE                   = "https://api.openweathermap.org/data/2.5"
SECRET_KEY                 = os.getenv("JWT_SECRET", "aether_weather_secret_key_change_in_prod")
ALGORITHM                  = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7   # 7 days
CACHE_TTL_MINUTES          = 30
