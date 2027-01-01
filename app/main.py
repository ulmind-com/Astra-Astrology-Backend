"""Astra Astrology API — application factory and entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from loguru import logger

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import register_middleware
from app.core.sentry import init_sentry
from app.core.telemetry import init_telemetry, shutdown_telemetry
from app.db.mongodb import close_mongo_connection, connect_to_mongo
from app.services.firebase import init_firebase
from app.services.storage import configure_cloudinary

DESCRIPTION = """
Backend for the **DivinLink** platform — astrology, numerology and
astrologer consultations.

* `auth` — registration via email+password (OTP verified) and Google sign-in,
  kept in sync between MongoDB and Firebase Auth
* `health` — liveness and readiness
"""


def _check_config() -> None:
    """Refuses to start a production deploy that is misconfigured.

    These are failures that are silent and expensive in production — leaked
    OTPs, forgeable tokens — so the deploy stops rather than serving traffic
    with them.
    """
    problems: list[str] = []
    warnings: list[str] = []

    # Wrong in every environment: the app cannot do anything without a database,
    # and an empty or malformed URI is always a mistake rather than an outage.
    # Failing here means the host keeps the last working deploy running.
    uri = settings.MONGODB_URI.strip()
    if not uri:
        problems.append(
            "MONGODB_URI is empty. Set it to your connection string "
            "(mongodb+srv://... from Atlas > Connect > Drivers)."
        )
    elif not uri.startswith(("mongodb://", "mongodb+srv://")):
        problems.append(
            "MONGODB_URI must start with 'mongodb://' or 'mongodb+srv://' — "
            f"got '{uri.split(':')[0]}...'."
        )

    if settings.is_production:
        if settings.OTP_DEV_MODE:
            problems.append(
                "OTP_DEV_MODE is true — verification codes would be returned in API "
                "responses, letting anyone register as anyone. Set it to false."
            )
        if settings.SECRET_KEY == "change-me":
            problems.append("SECRET_KEY is still the default value.")
        if settings.JWT_SECRET_KEY == "change-me":
            problems.append("JWT_SECRET_KEY is still the default value.")
        if len(settings.JWT_SECRET_KEY) < 32:
            problems.append(
                "JWT_SECRET_KEY is shorter than 32 characters, which weakens every "
                'access token. Generate one with: python -c "import secrets; '
                'print(secrets.token_urlsafe(48))"'
            )
        if settings.DEBUG:
            warnings.append("DEBUG is true in production — error responses leak internals.")
        if "*" in settings.ALLOWED_ORIGINS:
            warnings.append("ALLOWED_ORIGINS is '*' in production.")
        if settings.FIREBASE_REQUIRED and not settings.firebase_configured:
            problems.append(
                "FIREBASE_REQUIRED is true but no Firebase credentials are set, so "
                "nobody would be able to register."
            )
        if not settings.resend_configured:
            problems.append("RESEND_API_KEY is not set, so sign-up codes could not be delivered.")
        if settings.razorpay_is_test_key:
            if getattr(settings, "ALLOW_TEST_RAZORPAY", False):
                warnings.append(
                    "ALLOW_TEST_RAZORPAY is true in production — Razorpay is running in TEST "
                    "mode (rzp_test_). Switch to live keys before accepting real customer payments."
                )
            else:
                problems.append(
                    "RAZORPAY_KEY_ID is a test key (rzp_test_). Real recharges would never "
                    "reach the account. Use the live key (or set ALLOW_TEST_RAZORPAY=true for UAT)."
                )
        if settings.razorpay_configured and not settings.razorpay_webhook_configured:
            warnings.append(
                "RAZORPAY_WEBHOOK_SECRET is not set — webhooks will be rejected, so a "
                "recharge whose browser callback is lost (common on UPI) never credits."
            )

        if settings.is_production:
            if not settings.bunny_stream_configured:
                warnings.append(
                    "BUNNY_STREAM_LIBRARY_ID / BUNNY_STREAM_TOKEN_KEY not set — signed course video embeds are disabled."
                )
            if not settings.sentry_configured:
                warnings.append("SENTRY_DSN is not set — error tracking is inactive.")
            if not settings.loki_configured:
                warnings.append("GRAFANA_LOKI_* is not set — logs will not reach Grafana Cloud.")

    if not settings.resend_configured:
        warnings.append("RESEND_¯¸API_KEY is not set — emails will not be delivered.")
    if not settings.cloudinary_configured:
        warnings.append("Cloudinary is not configured — uploads will fail.")
    if not settings.firebase_configured:
        warnings.append(
            "Firebase is not configured — registration is refused while FIREBASE_REQUIRED is true."
        )

    for warning in warnings:
        logger.warning(warning)

    if problems:
        for problem in problems:
            logger.error("CONFIG: {}", problem)
        raise RuntimeError(
            f"Refusing to start: {len(problems)} bad configuration value(s). "
            "See the CONFIG errors above."
        )


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    init_sentry()
    logger.info("Starting {} ({})", settings.APP_NAME, settings.APP_ENV)
    _check_config()

    await connect_to_mongo()
    init_firebase()
    configure_cloudinary()

    # Face rules seeded before the bands were measured gave most people the
    # same reading; untouched rows move to the measured ones, once.
    try:
        from app.services.face_reading import upgrade_rules

        await upgrade_rules()
    except Exception as e:
        logger.warning("Face rule upgrade skipped: {}", e)

    # Pre-warm MediaPipe Face Landmarker & 70K offline global geocoder index in background
    try:
        import asyncio

        from app.services.astrology.geocoder import ensure_gazetteer_loaded
        from app.services.face_cv.detector import get_landmarker
        asyncio.get_running_loop().run_in_executor(None, get_landmarker)
        asyncio.get_running_loop().run_in_executor(None, ensure_gazetteer_loaded)
    except Exception as e:
        logger.debug("Startup warm-up deferred: {}", e)

    # Background loops and PDF-job recovery. Only one server may run these when
    # two backends share a database (e.g. Render and AWS during the move).
    reminder_task: asyncio.Task | None = None
    cloudinary_cleaner_task: asyncio.Task | None = None
    inventory_cleaner_task: asyncio.Task | None = None
    purohit_worker_task: asyncio.Task | None = None
    report_store_task: asyncio.Task | None = None
    live_usage_task: asyncio.Task | None = None
    push_task: asyncio.Task | None = None

    # Report Store: tell it as soon as a report PDF finishes, wherever it ran.
    try:
        from app.services import kundli_pdf_jobs
        from app.services.report_store import orders as report_orders

        kundli_pdf_jobs.register_finish_hook(
            kundli_pdf_jobs.REPORT_KIND, report_orders.on_job_finished
        )
    except Exception as e:
        logger.warning("Could not register the Report Store hook: {}", e)

    if settings.RUN_BACKGROUND_JOBS:
        # Start 5-minute automated appointment reminder worker
        try:
            from app.services.reminders import appointment_reminder_worker_loop
            reminder_task = asyncio.create_task(appointment_reminder_worker_loop())
        except Exception as e:
            logger.warning("Could not start appointment reminder worker: {}", e)

        # Start 24-hour automated Cloudinary orphan image garbage collection worker
        try:
            from app.services.shop_cloudinary_cleaner import periodic_cloudinary_orphan_cleaner_loop
            cloudinary_cleaner_task = asyncio.create_task(periodic_cloudinary_orphan_cleaner_loop())
        except Exception as e:
            logger.warning("Could not start Cloudinary orphan cleaner worker: {}", e)

        # Start 5-minute automated shop inventory TTL & abandoned checkout stock reversion worker
        try:
            from app.services.shop_inventory_worker import periodic_shop_inventory_cleanup_loop
            inventory_cleaner_task = asyncio.create_task(periodic_shop_inventory_cleanup_loop())
        except Exception as e:
            logger.warning("Could not start Shop inventory TTL cleaner worker: {}", e)

        # Start 30-second live Purohit presence & timed puja expiry worker
        try:
            from app.services.purohit_service import live_puja_worker_loop
            purohit_worker_task = asyncio.create_task(live_puja_worker_loop())
        except Exception as e:
            logger.warning("Could not start live Purohit worker: {}", e)

        # Report Store: default products (inactive until priced) and the order sweep
        try:
            from app.services.report_store import catalog as report_catalog
            from app.services.report_store import orders as report_orders

            # The sweep moves paid orders along, so it starts even if seeding fails.
            report_store_task = asyncio.create_task(report_orders.sweeper_loop())
            try:
                await report_catalog.ensure_default_products()
            except Exception as e:
                logger.error("Could not add the default Report Store products: {}", e)
        except Exception as e:
            logger.warning("Could not start the Report Store sweep: {}", e)

        # Keep each hour's highest number of live users, for the admin's graph
        try:
            from app.services.live_usage import sampler_loop

            live_usage_task = asyncio.create_task(sampler_loop())
        except Exception as e:
            logger.warning("Could not start the live user count: {}", e)

        # Daily horoscope, holy day and own-chart notifications on people's phones
        try:
            from app.services.push.schedule import scheduler_loop

            push_task = asyncio.create_task(scheduler_loop())
        except Exception as e:
            logger.warning("Could not start the phone notifications: {}", e)

        # Resume Kundli PDF jobs left queued or interrupted by a restart or deploy
        try:
            from app.services import kundli_pdf_jobs

            await kundli_pdf_jobs.recover()
        except Exception as e:
            logger.warning("Could not resume Kundli PDF jobs: {}", e)

        # Ensure bundled AI Knowledge Base upgrades are applied automatically on boot
        try:
            from app.services.ai.knowledge_service import seed_initial_knowledge_from_resources

            asyncio.create_task(seed_initial_knowledge_from_resources())
        except Exception as e:
            logger.warning("Could not schedule AI knowledge bundle check: {}", e)
    else:
        logger.info(
            "RUN_BACKGROUND_JOBS is off: reminder, cleanup, puja and PDF-recovery loops idle."
        )

    logger.success("{} is ready on port {}.", settings.APP_NAME, settings.PORT)
    yield

    logger.info("Shutting down...")
    try:
        from app.services import kundli_pdf_jobs

        await kundli_pdf_jobs.shutdown()
    except Exception as e:
        logger.warning("Could not hand back Kundli PDF jobs: {}", e)
    for bg_task in (
        reminder_task,
        cloudinary_cleaner_task,
        inventory_cleaner_task,
        purohit_worker_task,
        report_store_task,
        live_usage_task,
        push_task,
    ):
        if bg_task and not bg_task.done():
            bg_task.cancel()
            try:
                await bg_task
            except (asyncio.CancelledError, Exception):
                pass

    shutdown_telemetry()
    try:
        from app.services.astrology.geocoder import close_http_client

        await close_http_client()
    except Exception:
        pass
    await close_mongo_connection()


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.APP_NAME} API",
        description=DESCRIPTION,
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        swagger_ui_parameters={"persistAuthorization": True},
    )

    register_middleware(app)
    register_exception_handlers(app)
    init_telemetry(app)
    from app.api.v1.health import router as health_router
    from app.api.v1.mcp import well_known_router as mcp_well_known_router
    app.include_router(health_router, include_in_schema=False)
    app.include_router(mcp_well_known_router, include_in_schema=False)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    async def root() -> dict[str, str]:
        return {
            "name": f"{settings.APP_NAME} API",
            "version": "0.1.0",
            "environment": settings.APP_ENV,
            "docs": "/docs",
            "health": f"{settings.API_V1_PREFIX}/health",
        }

    @app.get("/sentry-debug", include_in_schema=False)
    async def trigger_sentry_error(trigger: bool = False) -> dict[str, str]:
        """Verify Sentry integration without crashing on automated requests."""
        if trigger and not settings.is_production:
            _ = 1 / 0
        return {"status": "ok", "message": "Sentry is active", "environment": settings.APP_ENV}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
