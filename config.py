import os

# Defaults can be overridden via environment variables or the web form.
DEFAULT_HOST = os.environ.get("DNAC_HOST", "")
DEFAULT_USERNAME = os.environ.get("DNAC_USERNAME", "")
DEFAULT_PASSWORD = os.environ.get("DNAC_PASSWORD", "")
VERIFY_TLS = os.environ.get("DNAC_VERIFY_TLS", "false").lower() in ("1", "true", "yes")

# Floors in this list will use offline/mock data instead of a live Catalyst Center.
MOCK_HOSTS = {"mock", "localhost", "127.0.0.1", ""}

# Flask session signing secret. MUST be set to a long random value in production.
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-insecure-change-me")

# Optional app-level HTTP Basic auth (useful for internal deployments behind a
# reverse proxy). Leave unset to disable.
APP_BASIC_AUTH_USERNAME = os.environ.get("APP_BASIC_AUTH_USERNAME", "")
APP_BASIC_AUTH_PASSWORD = os.environ.get("APP_BASIC_AUTH_PASSWORD", "")

# Maximum accepted request body (bytes); keeps oversized JSON payloads out.
MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 1_000_000))

# PDF rendering backend:
#   "browser"   -> render the Angular print route in headless Chromium (Playwright)
#   "reportlab" -> legacy server-side ReportLab rendering
# Browser rendering automatically falls back to ReportLab when Chromium or
# Playwright is unavailable.
PDF_RENDER_MODE = os.environ.get("PDF_RENDER_MODE", "browser").strip().lower()

# Base URL of the built Angular app, used by the headless browser. When empty,
# it defaults to http://127.0.0.1:<PORT>/app/ (the Flask-served build).
# For `ng serve` development use http://127.0.0.1:4200/.
PDF_RENDER_BASE_URL = os.environ.get("PDF_RENDER_BASE_URL", "").strip()

# Optional path to a Chrome/Chromium binary. When empty Playwright's bundled
# Chromium is used.
PDF_CHROME_PATH = os.environ.get("PDF_CHROME_PATH", "").strip()

# Disable the Chromium sandbox. Only enable this when the sandbox cannot work
# (some hardened containers/services); the browser only loads the local app.
PDF_CHROME_NO_SANDBOX = os.environ.get(
    "PDF_CHROME_NO_SANDBOX", "false"
).lower() in ("1", "true", "yes")

# Timeout (ms) for loading and rendering the print page in the browser.
PDF_RENDER_TIMEOUT = int(os.environ.get("PDF_RENDER_TIMEOUT", 45_000))

# Lifetime (seconds) of the temporary report payload served to the print page.
PDF_REPORT_TTL = int(os.environ.get("PDF_REPORT_TTL", 300))
