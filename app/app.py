import os
import secrets
from flask import Flask, request, render_template_string, abort
import redis

app = Flask(__name__, static_folder="static")

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
DEFAULT_TTL_SECONDS = int(os.getenv("DEFAULT_TTL_SECONDS", "86400"))
BASE_URL = os.getenv("BASE_URL", "https://tu-dominio").rstrip("/")

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

# =========================
# Utilidades
# =========================

def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0, private"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def render_nc(template, status=200, **context):
    response = app.make_response(render_template_string(template, **context))
    response.status_code = status
    return add_no_cache_headers(response)


def is_probably_bot(user_agent: str) -> bool:
    """
    Detección básica de agentes automáticos comunes.
    No bloquea todo, pero ayuda a identificar previews y escaneos.
    """
    if not user_agent:
        return False

    ua = user_agent.lower()

    bot_signatures = [
        "bot",
        "crawler",
        "spider",
        "preview",
        "facebookexternalhit",
        "slackbot",
        "discordbot",
        "telegrambot",
        "twitterbot",
        "linkedinbot",
        "skypeuripreview",
        "whatsapp",
        "curl",
        "wget",
        "python-requests",
        "httpclient",
        "scanner",
        "check",
        "headless",
    ]

    return any(sig in ua for sig in bot_signatures)


# =========================
# HTML Base
# =========================

BASE_HEAD = """
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" type="image/png" href="/static/favicon.png">
<link rel="shortcut icon" href="/static/favicon.ico">
<meta name="robots" content="noindex,nofollow,noarchive,nosnippet,noimageindex">
<style>
  :root {
    --md-blue: #04478F;
    --md-blue-dark: #033565;
    --md-gold: #FBD504;
    --panel: #ffffff;
    --text: #0f172a;
    --muted: #5b6b80;
    --primary: #1d66d6;
    --primary-hover: #1655b4;
    --success-bg: #eefaf2;
    --success-border: #bde5c8;
    --success-text: #1f6b39;
    --warn-bg: #fff5f5;
    --warn-border: #fecaca;
    --warn-text: #b42318;
    --line: #d7dee8;
    --shadow: 0 22px 50px rgba(0,0,0,0.18);
    --radius-xl: 22px;
    --radius-lg: 16px;
    --radius-md: 12px;
    --maxw: 640px;
  }

  * { box-sizing: border-box; }

  html, body {
    margin: 0;
    padding: 0;
    font-family: Arial, sans-serif;
    color: var(--text);
    background: radial-gradient(circle at top, #12305d 0%, #0c1d39 45%, #08162d 100%);
    min-height: 100vh;
  }

  .page {
    max-width: var(--maxw);
    margin: 0 auto;
    padding: 28px 18px 36px;
  }

  .card-wrapper {
    background: var(--panel);
    border-radius: var(--radius-xl);
    overflow: hidden;
    box-shadow: var(--shadow);
  }

  .card-header {
    background: var(--md-blue);
    padding: 26px 32px 22px;
    text-align: center;
    border-bottom: 4px solid var(--md-gold);
  }

  .card-header img {
    max-width: 200px;
    width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
  }

  .card {
    padding: 26px;
  }

  .brand-kicker {
    display: inline-block;
    font-size: 0.8rem;
    font-weight: bold;
    letter-spacing: 0.3px;
    padding: 5px 12px;
    border-radius: 999px;
    background: #eef3fb;
    color: var(--md-blue);
    margin-bottom: 10px;
  }

  .brand-title {
    margin: 0 0 4px;
    font-size: 1.5rem;
    line-height: 1.2;
    font-weight: 700;
    color: var(--text);
  }

  .brand-sub {
    margin: 8px 0 20px;
    color: var(--muted);
    line-height: 1.45;
    font-size: 0.95rem;
  }

  label {
    display: block;
    font-weight: bold;
    margin: 16px 0 8px;
  }

  textarea, select, input[type="text"] {
    width: 100%;
    border: 1px solid #bcc8d8;
    border-radius: 14px;
    padding: 14px 15px;
    font-size: 1rem;
    outline: none;
    background: #fff;
  }

  textarea {
    min-height: 235px;
    resize: vertical;
    line-height: 1.5;
  }

  .hint {
    margin-top: 7px;
    font-size: 0.92rem;
    color: var(--muted);
  }

  .actions {
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
    margin-top: 22px;
  }

  .btn, button.btn {
    appearance: none;
    border: none;
    background: var(--md-blue);
    color: #fff;
    border-radius: 14px;
    padding: 13px 20px;
    font-size: 1rem;
    font-weight: bold;
    cursor: pointer;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .btn:hover, button.btn:hover {
    background: var(--md-blue-dark);
  }

  .btn-secondary {
    background: #e8edf4;
    color: #17304f;
  }

  .btn-secondary:hover {
    background: #dce5ef;
  }

  .status-box {
    border-radius: 16px;
    padding: 14px 16px;
    font-weight: bold;
    margin-bottom: 18px;
  }

  .status-success {
    background: var(--success-bg);
    border: 1px solid var(--success-border);
    color: var(--success-text);
  }

  .status-warn {
    background: var(--warn-bg);
    border: 1px solid var(--warn-border);
    color: var(--warn-text);
  }

  .note-view {
    white-space: pre-wrap;
    word-break: break-word;
    background: #f7f9fc;
    border: 1px solid #dde5ee;
    border-radius: 16px;
    padding: 18px;
    line-height: 1.55;
    font-size: 1rem;
    margin-top: 8px;
  }

  .footer {
    text-align: center;
    color: #d8e3f1;
    font-size: 0.85rem;
    margin-top: 20px;
    line-height: 1.6;
  }

  .small-center { text-align: center; }

  .ua-box {
    margin-top: 12px;
    padding: 10px 12px;
    border-radius: 12px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    color: #475569;
    font-size: 0.9rem;
  }

  @media (max-width: 760px) {
    .card-header { padding: 22px 24px 18px; }
    .card-header img { max-width: 160px; }
    .brand-title { font-size: 1.3rem; }
    .card { padding: 20px; }

    textarea {
      min-height: 210px;
    }

    .actions {
      flex-direction: column;
    }

    .btn, button.btn {
      width: 100%;
    }
  }
</style>
"""

LOGO_HEADER = """
<div class="card-header">
  <img src="/static/logo.png" alt="Ministerio de Defensa Nacional">
</div>
"""

BRAND_HEADER = """
<div class="brand-kicker">Servicio interno</div>
<h1 class="brand-title">Notas autodestructivas</h1>
"""

FOOTER_BLOCK = """
<div class="footer">
  Sistema de intercambio seguro de información.<br>
  Ministerio de Defensa Nacional<br>
  Av. 8 de Octubre 2628 (esquina Presidente Berro), Montevideo<br>
  Mesa de Ayuda · Tel. 2487 2828 int. 178
</div>
"""

HTML_INDEX = f"""
<!doctype html>
<html lang="es">
<head>
  <title>Notas seguras</title>
  {BASE_HEAD}
</head>
<body>
  <div class="page">
    <div class="card-wrapper">
      {LOGO_HEADER}
      <div class="card">
        {BRAND_HEADER}
        <p class="brand-sub">Crea una nota privada y compártela mediante un enlace temporal.</p>

        <form method="post" action="/create">
          <label for="secret">Contenido de la nota</label>
          <textarea id="secret" name="secret" required placeholder="Escribe aquí la información..."></textarea>
          <div class="hint">La nota no se destruye al abrir el enlace. Se destruye al confirmar la apertura.</div>

          <label for="ttl">Tiempo de expiración</label>
          <select id="ttl" name="ttl">
            <option value="600">10 minutos</option>
            <option value="1800">30 minutos</option>
            <option value="3600">1 hora</option>
            <option value="21600">6 horas</option>
            <option value="43200">12 horas</option>
            <option value="86400" selected>24 horas</option>
            <option value="172800">2 días</option>
            <option value="259200">3 días</option>
            <option value="604800">7 días</option>
            <option value="1209600">14 días</option>
            <option value="2592000">30 días</option>
          </select>

          <div class="actions">
            <button type="submit" class="btn">Crear nota segura</button>
          </div>
        </form>
      </div>
    </div>

    {FOOTER_BLOCK}
  </div>
</body>
</html>
"""

HTML_CREATED = f"""
<!doctype html>
<html lang="es">
<head>
  <title>Nota creada</title>
  {BASE_HEAD}
  <script>
    function copiarEnlace() {{
      const input = document.getElementById("secure-link");
      input.select();
      input.setSelectionRange(0, 99999);
      document.execCommand("copy");
      alert("Enlace copiado al portapapeles");
    }}
  </script>
</head>
<body>
  <div class="page">
    <div class="card-wrapper">
      {LOGO_HEADER}
      <div class="card">
        {BRAND_HEADER}
        <div class="status-box status-success">La nota fue creada correctamente.</div>

        <label for="secure-link">Enlace seguro</label>
        <input id="secure-link" type="text" value="{{{{ link }}}}" readonly onclick="this.select();">
        <div class="hint">El enlace muestra una pantalla de confirmación antes de abrir la nota. Eso ayuda a tolerar previews y escaneos automáticos.</div>

        <div class="actions">
          <button type="button" class="btn" onclick="copiarEnlace()">Copiar enlace</button>
          <a href="/" class="btn btn-secondary">Crear otra nota</a>
        </div>
      </div>
    </div>

    {FOOTER_BLOCK}
  </div>
</body>
</html>
"""

HTML_CONFIRM = f"""
<!doctype html>
<html lang="es">
<head>
  <title>Confirmar apertura</title>
  {BASE_HEAD}
</head>
<body>
  <div class="page">
    <div class="card-wrapper">
      {LOGO_HEADER}
      <div class="card small-center">
        {BRAND_HEADER}
        <div class="status-box status-warn">Esta nota se destruirá únicamente cuando confirmes la apertura.</div>

        <p>El enlace fue recibido correctamente.</p>
        <p>Para evitar consumos automáticos por previews, bots o inspecciones de seguridad, el contenido no se muestra todavía.</p>

        {{{{ bot_warning | safe }}}}

        <div class="actions" style="justify-content:center;">
          <form method="post" action="/n/{{{{ token }}}}/open">
            <button type="submit" class="btn">Abrir nota ahora</button>
          </form>
          <a href="/" class="btn btn-secondary">Volver</a>
        </div>
      </div>
    </div>

    {FOOTER_BLOCK}
  </div>
</body>
</html>
"""

HTML_SHOW = f"""
<!doctype html>
<html lang="es">
<head>
  <title>Contenido de la nota</title>
  {BASE_HEAD}
</head>
<body>
  <div class="page">
    <div class="card-wrapper">
      {LOGO_HEADER}
      <div class="card">
        {BRAND_HEADER}
        <div class="status-box status-warn">La nota fue abierta y eliminada automáticamente.</div>

        <div class="note-view">{{{{ secret }}}}</div>

        <div class="actions">
          <a href="/" class="btn">Crear nueva nota</a>
        </div>
      </div>
    </div>

    {FOOTER_BLOCK}
  </div>
</body>
</html>
"""

HTML_GONE = f"""
<!doctype html>
<html lang="es">
<head>
  <title>Nota no disponible</title>
  {BASE_HEAD}
</head>
<body>
  <div class="page">
    <div class="card-wrapper">
      {LOGO_HEADER}
      <div class="card small-center">
        {BRAND_HEADER}
        <div class="status-box status-warn">La nota ya no está disponible.</div>
        <p>Puede haber sido abierta anteriormente o haber expirado por tiempo.</p>

        <div class="actions" style="justify-content:center;">
          <a href="/" class="btn">Crear nueva nota</a>
        </div>
      </div>
    </div>

    {FOOTER_BLOCK}
  </div>
</body>
</html>
"""


# =========================
# Rutas
# =========================

@app.route("/", methods=["GET"])
def index():
    return render_nc(HTML_INDEX)


@app.route("/create", methods=["POST"])
def create():
    secret = request.form.get("secret", "").strip()
    ttl = request.form.get("ttl", str(DEFAULT_TTL_SECONDS)).strip()

    if not secret:
        return render_nc("Nota vacía", status=400)

    try:
        ttl = int(ttl)
    except Exception:
        ttl = DEFAULT_TTL_SECONDS

    if ttl < 60:
        ttl = 60
    if ttl > 2592000:
        ttl = 2592000

    token = secrets.token_urlsafe(24)
    key = f"note:{token}"

    r.setex(key, ttl, secret)

    link = f"{BASE_URL}/n/{token}"

    return render_nc(HTML_CREATED, link=link)


@app.route("/n/<token>", methods=["GET"])
def note_landing(token):
    key = f"note:{token}"

    if not r.exists(key):
        return render_nc(HTML_GONE, status=410)

    ua = request.headers.get("User-Agent", "")
    bot_warning = ""

    if is_probably_bot(ua):
        bot_warning = """
        <div class="ua-box">
          Se detectó un acceso con características de vista previa o inspección automática.
          La nota no fue consumida. Solo se abrirá si se confirma manualmente con el botón.
        </div>
        """

    return render_nc(HTML_CONFIRM, token=token, bot_warning=bot_warning)


@app.route("/n/<token>/open", methods=["POST"])
def read_note(token):
    key = f"note:{token}"

    pipe = r.pipeline()
    pipe.get(key)
    pipe.delete(key)
    secret, _ = pipe.execute()

    if not secret:
        return render_nc(HTML_GONE, status=410)

    return render_nc(HTML_SHOW, secret=secret)


@app.route("/health", methods=["GET"])
def health():
    try:
        r.ping()
        return add_no_cache_headers(app.make_response(("OK", 200)))
    except Exception:
        return add_no_cache_headers(app.make_response(("REDIS ERROR", 500)))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
