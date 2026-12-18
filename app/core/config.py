"""Application settings, loaded from environment / .env file."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------------------------------------------------------------- app
    APP_NAME: str = "DivinLink"
    APP_VERSION: str = "0.1.0"
    FRONTEND_URL: str = "https://divinlink.com"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "change-me"

    # CORS — comma separated list in .env, or `*` for every origin (NoDecode:
    # parsed by the validator below, not as JSON).
    ALLOWED_ORIGINS: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["*"])

    # --------------------------------------------------------- rate limiting
    RATE_LIMIT_ENABLED: bool = True

    # The one request header trusted for the caller's IP: the header our edge
    # proxy writes itself. Render (behind Cloudflare): cf-connecting-ip. Our own
    # server behind Caddy: x-real-ip. Empty: use only the TCP peer address.
    CLIENT_IP_HEADER: str = "cf-connecting-ip"

    # Run the reminder, cleanup and live-puja loops in this process. Turn off on
    # every server but one when two backends share a database.
    RUN_BACKGROUND_JOBS: bool = True

    # ------------------------------------------------------------- mongodb
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "astra_astrology"
    MONGODB_MAX_POOL_SIZE: int = 50
    MONGODB_MIN_POOL_SIZE: int = 0
    MONGODB_CONNECT_TIMEOUT_MS: int = 5_000
    MONGODB_SERVER_SELECTION_TIMEOUT_MS: int = 5_000
    MONGODB_SOCKET_TIMEOUT_MS: int = 12_000
    MONGODB_MAX_IDLE_TIME_MS: int = 45_000
    MONGODB_HEARTBEAT_FREQUENCY_MS: int = 10_000
    MONGODB_WAIT_QUEUE_TIMEOUT_MS: int = 5_000

    # ------------------------------------------------------ upstash redis
    UPSTASH_REDIS_REST_URL: str = ""
    UPSTASH_REDIS_REST_TOKEN: str = ""

    # ------------------------------------------------------------- health
    # Keep the health check fast so uptime monitors never time out on it.
    HEALTH_DB_TIMEOUT_SECONDS: float = 3.0

    # ----------------------------------------------------------------- jwt
    JWT_SECRET_KEY: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ----------------------------------------------------------------- otp
    OTP_LENGTH: int = 6
    OTP_EXPIRE_MINUTES: int = 10
    OTP_MAX_ATTEMPTS: int = 5
    OTP_RESEND_COOLDOWN_SECONDS: int = 60
    # When true the OTP comes back in the API response. Local development only.
    OTP_DEV_MODE: bool = False
    # How long a half-finished signup (awaiting its OTP) is kept.
    PENDING_REGISTRATION_EXPIRE_MINUTES: int = 30

    # ------------------------------------------------------------ firebase
    # Service account credentials. Use the PATH locally and the inline JSON on
    # hosts where you cannot upload a file (Render, Railway, ...).
    FIREBASE_CREDENTIALS_PATH: str = ""
    FIREBASE_CREDENTIALS_JSON: str = ""
    FIREBASE_PROJECT_ID: str = ""
    # Refuse to register anyone while Firebase is unreachable, rather than
    # creating a MongoDB user that has no Firebase twin.
    FIREBASE_REQUIRED: bool = True

    # -------------------------------------------------------- first admin
    # Used by: uv run python -m scripts.create_admin
    FIRST_ADMIN_NAME: str = "Super Admin"
    FIRST_ADMIN_EMAIL: str = ""
    FIRST_ADMIN_PASSWORD: str = ""

    # -------------------------------------------------------------- resend
    RESEND_API_KEY: str = ""
    RESEND_FROM_EMAIL: str = "noreply@divinlink.com"
    RESEND_FROM_NAME: str = "DivinLink"
    SUPPORT_EMAIL: str = "support@divinlink.com"

    # ---------------------------------------------------------- cloudinary
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_UPLOAD_FOLDER: str = "astra-astrology"
    CLOUDINARY_SECURE: bool = True
    MAX_UPLOAD_SIZE_MB: int = 10

    # Avatars are compressed by Cloudinary before being stored, not on delivery,
    # so the stored asset itself is the small one.
    AVATAR_MAX_DIMENSION: int = 512
    AVATAR_QUALITY: str = "auto:good"
    AVATAR_FORMAT: str = "webp"

    # ------------------------------------------------------------ razorpay
    # Money is held in integer paise everywhere; rupees appear only in the UI.
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    # Set in the Razorpay dashboard under Settings -> Webhooks. Without it the
    # webhook cannot be trusted, so it is refused rather than processed.
    RAZORPAY_WEBHOOK_SECRET: str = ""
    # Temporary UAT escape hatch: allow rzp_test_ keys when APP_ENV=production.
    # Always set back to False (or remove) once live Razorpay keys are configured.
    ALLOW_TEST_RAZORPAY: bool = False

    WALLET_CURRENCY: str = "INR"
    WALLET_MIN_RECHARGE_PAISE: int = 1_000  # Rs 10
    WALLET_MAX_RECHARGE_PAISE: int = 5_000_000  # Rs 50,000
    # Preset amounts offered on the recharge screen, in paise.
    RECHARGE_PACKS_PAISE: Annotated[list[int], NoDecode] = Field(
        default_factory=lambda: [10_000, 25_000, 50_000, 100_000, 200_000, 500_000]
    )
    # How many orders one user may open per hour, so the endpoint cannot be
    # used to hammer Razorpay.
    RECHARGE_ORDERS_PER_HOUR: int = 20

    # --------------------------------------------------- google calendar sync
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_CALENDAR_REDIRECT_URI: str = "http://localhost:3000/appointments?google_sync=callback"

    # ----------------------------------------------------------- zegocloud
    # Voice & video calling. The ServerSecret signs room tokens here on the
    # server; it must never be sent to a browser, so only the AppID and the
    # minted token cross the wire.
    ZEGO_APP_ID: int = 0
    ZEGO_SERVER_SECRET: str = ""
    # The mobile SDKs' own credential. Not used by the web flow.
    ZEGO_APP_SIGN: str = ""
    # Signs the room callbacks ZEGOCLOUD posts to us.
    ZEGO_CALLBACK_SECRET: str = ""
    ZEGO_SERVER_URL: str = ""
    ZEGO_SERVER_URL_BACKUP: str = ""
    ZEGO_TOKEN_TTL_SECONDS: int = 3600

    # Chat has the same three safety nets as a call, with longer patience:
    # people type slowly, and a quiet minute in a chat is normal.
    CHAT_REQUEST_TIMEOUT_SECONDS: int = 120
    CHAT_IDLE_GRACE_SECONDS: int = 300
    CHAT_MAX_DURATION_SECONDS: int = 2 * 60 * 60

    # A call nobody ended is closed by the sweeper once it goes quiet for this
    # long, so a dropped connection cannot leave a session open forever.
    CALL_HEARTBEAT_GRACE_SECONDS: int = 90
    # Nothing may run longer than this, whatever happens.
    CALL_MAX_DURATION_SECONDS: int = 2 * 60 * 60
    # How long an unanswered call keeps ringing.
    CALL_RING_TIMEOUT_SECONDS: int = 45

    # ------------------------------------------------------------- groq ai
    GROQ_API_KEY: str = ""
    GROQ_DEFAULT_MODEL: str = "openai/gpt-oss-120b"
    GROQ_FALLBACK_MODEL: str = "qwen/qwen3.8-27b"
    # Optional Bearer secret to protect /api/v1/mcp if configured; empty = public read-only MCP.
    MCP_API_KEY: str = ""

    @property
    def groq_configured(self) -> bool:
        return bool(self.GROQ_API_KEY)

    # ------------------------------------------------------------- bunny stream (lms)
    # Secrets must be supplied via runtime environment variables — never committed in source.
    BUNNY_STREAM_LIBRARY_ID: str = "803267"
    BUNNY_STREAM_API_KEY: str = ""
    BUNNY_STREAM_READONLY_API_KEY: str = ""
    BUNNY_STREAM_TOKEN_KEY: str = ""
    BUNNY_STREAM_CDN_HOSTNAME: str = "vz-70a46f7e-43a.b-cdn.net"
    # How long a signed embed URL stays usable (12 hours). Bunny serves its own 403
    # page the moment this passes, inside the player, so it has to outlast
    # any realistic sitting — a long lesson, a pause, lunch.
    BUNNY_EMBED_TOKEN_TTL_SECONDS: int = 12 * 60 * 60
    BUNNY_ACCOUNT_API_KEY: str = ""

    @property
    def bunny_stream_configured(self) -> bool:
        return bool(self.BUNNY_STREAM_LIBRARY_ID and self.BUNNY_STREAM_TOKEN_KEY)

    # ---------------------------------------------------------- monitoring
    # Sentry error tracking & APM performance
    SENTRY_DSN: str = ""
    SENTRY_TRACES_SAMPLE_RATE: float = 0.2
    SENTRY_PROFILES_SAMPLE_RATE: float = 0.0

    # Grafana Cloud Loki log aggregation
    GRAFANA_LOKI_URL: str = ""
    GRAFANA_LOKI_USER: str = ""
    GRAFANA_LOKI_TOKEN: str = ""

    # Grafana Cloud OpenTelemetry (Logs, Metrics, Traces, System RAM/CPU)
    OTEL_SERVICE_NAME: str = "divinlink"
    OTEL_EXPORTER_OTLP_ENDPOINT: str = ""
    OTEL_EXPORTER_OTLP_PROTOCOL: str = "http/protobuf"
    OTEL_EXPORTER_OTLP_HEADERS: str = ""

    @field_validator("RECHARGE_PACKS_PAISE", mode="before")
    @classmethod
    def _split_packs(cls, v: object) -> object:
        if isinstance(v, str):
            return [int(p.strip()) for p in v.split(",") if p.strip()]
        return v

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, v: object) -> object:
        if isinstance(v, str):
            if v.strip() == "*":
                return ["*"]
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("DEBUG", mode="after")
    @classmethod
    def _validate_debug_for_prod(cls, v: bool, info) -> bool:
        env = info.data.get("APP_ENV")
        if env == "production" and v is True:
            # Force safety in production to avoid leaking internal exception details
            return False
        return v

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def cloudinary_configured(self) -> bool:
        return bool(
            self.CLOUDINARY_CLOUD_NAME and self.CLOUDINARY_API_KEY and self.CLOUDINARY_API_SECRET
        )

    @property
    def resend_configured(self) -> bool:
        return bool(self.RESEND_API_KEY)

    @property
    def razorpay_configured(self) -> bool:
        return bool(self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET)

    @property
    def razorpay_webhook_configured(self) -> bool:
        return bool(self.RAZORPAY_WEBHOOK_SECRET)

    @property
    def razorpay_is_test_key(self) -> bool:
        return self.RAZORPAY_KEY_ID.startswith("rzp_test_")

    @property
    def zego_configured(self) -> bool:
        return bool(self.ZEGO_APP_ID and len(self.ZEGO_SERVER_SECRET) == 32)

    @property
    def ZEGOCLOUD_APP_ID(self) -> int:
        return self.ZEGO_APP_ID

    @property
    def firebase_configured(self) -> bool:
        return bool(self.FIREBASE_CREDENTIALS_PATH or self.FIREBASE_CREDENTIALS_JSON)

    @property
    def sentry_configured(self) -> bool:
        return bool(self.SENTRY_DSN)

    @property
    def loki_configured(self) -> bool:
        return bool(self.GRAFANA_LOKI_URL and self.GRAFANA_LOKI_USER and self.GRAFANA_LOKI_TOKEN)

    @property
    def otel_configured(self) -> bool:
        return bool(self.OTEL_EXPORTER_OTLP_ENDPOINT and self.OTEL_EXPORTER_OTLP_HEADERS)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
