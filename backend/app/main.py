from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, settings
from app.database import Base, SessionLocal, engine
from app.routers import (
    ai_assistant,
    appointments,
    auth,
    billing,
    dashboard,
    documents,
    insurance,
    notifications,
    patients,
)
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Intelligent Healthcare Administrative Automation Agent API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(patients.router)
app.include_router(appointments.router)
app.include_router(billing.router)
app.include_router(insurance.router)
app.include_router(documents.router)
app.include_router(notifications.router)
app.include_router(ai_assistant.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "ai_mode": "live_gemini" if settings.GEMINI_API_KEY else "demo_mode",
    }


FRONTEND_DIR = PROJECT_ROOT / "frontend"
FRONTEND_DIST = FRONTEND_DIR / "dist"
FRONTEND_SRC = FRONTEND_DIR / "src"


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="#0284c7" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>'
    )
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/spa-sources")
def get_spa_sources():
    """Serve frontend/src modules for zero-build React rendering when Node/Vite dist is absent."""
    if not FRONTEND_SRC.exists():
        raise HTTPException(status_code=404, detail="Frontend source directory not found.")
    modules: dict[str, str] = {}
    for file_path in sorted(FRONTEND_SRC.rglob("*")):
        if file_path.is_file() and file_path.suffix in {".js", ".jsx"}:
            rel = "/" + file_path.relative_to(FRONTEND_SRC).as_posix()
            modules[rel] = file_path.read_text(encoding="utf-8")
    return JSONResponse(modules)


STANDALONE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>MediAdmin AI — Healthcare Administrative Automation</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {
      theme: {
        extend: {
          colors: {
            medical: {
              50: '#f0f9ff',
              100: '#e0f2fe',
              200: '#bae6fd',
              500: '#0ea5e9',
              600: '#0284c7',
              700: '#0369a1',
              800: '#075985',
            }
          }
        }
      }
    };
  </script>
  <script crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
  <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
  <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
</head>
<body class="bg-slate-50 text-slate-800 antialiased">
  <div id="root">
    <div class="min-h-screen flex items-center justify-center bg-sky-50">
      <div class="text-center">
        <div class="w-12 h-12 border-4 border-sky-500 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <p class="text-sky-800 font-semibold">Loading MediAdmin AI...</p>
      </div>
    </div>
  </div>
  <script>
    (async function bootstrapReactApp() {
      try {
        const res = await fetch('/spa-sources');
        if (!res.ok) throw new Error('Failed to fetch React modules');
        const sources = await res.json();
        const cache = {};

        function resolvePath(fromPath, rel) {
          if (rel === 'react') return '__react__';
          if (rel === 'react/jsx-runtime' || rel === 'react/jsx-dev-runtime') return '__react_jsx_runtime__';
          if (rel === 'react-dom/client') return '__react_dom_client__';
          if (rel.endsWith('.css')) return '__css__';
          const baseParts = fromPath.split('/').slice(0, -1).filter(Boolean);
          for (const part of rel.split('/')) {
            if (part === '.' || part === '') continue;
            if (part === '..') baseParts.pop();
            else baseParts.push(part);
          }
          const joined = '/' + baseParts.join('/');
          const candidates = [joined, joined + '.jsx', joined + '.js', joined + '/index.jsx', joined + '/index.js'];
          for (const c of candidates) {
            if (sources[c] !== undefined) return c;
          }
          throw new Error('Cannot resolve module ' + rel + ' from ' + fromPath);
        }

        function createJsxRuntime() {
          function jsx(type, props, key) {
            const p = props ? Object.assign({}, props) : {};
            if (key !== undefined) p.key = key;
            const children = p.children;
            delete p.children;
            if (Array.isArray(children)) {
              return window.React.createElement.apply(null, [type, p].concat(children));
            }
            if (children !== undefined) {
              return window.React.createElement(type, p, children);
            }
            return window.React.createElement(type, p);
          }
          return {
            Fragment: window.React.Fragment,
            jsx: jsx,
            jsxs: jsx,
            jsxDEV: jsx,
            __esModule: true,
          };
        }

        function loadModule(modPath) {
          if (modPath === '__react__') {
            return Object.assign({ default: window.React, __esModule: true }, window.React);
          }
          if (modPath === '__react_jsx_runtime__') {
            return createJsxRuntime();
          }
          if (modPath === '__react_dom_client__') {
            return { default: window.ReactDOM, createRoot: window.ReactDOM.createRoot, __esModule: true };
          }
          if (modPath === '__css__') {
            return {};
          }
          if (cache[modPath]) return cache[modPath].exports;
          const code = sources[modPath];
          const transformed = Babel.transform(code, {
            filename: modPath,
            presets: [['react', { runtime: 'classic' }], ['env', { modules: 'commonjs' }]],
          }).code;
          const mod = { exports: {} };
          cache[modPath] = mod;
          const localRequire = (req) => loadModule(resolvePath(modPath, req));
          const fn = new Function('require', 'module', 'exports', transformed);
          fn(localRequire, mod, mod.exports);
          return mod.exports;
        }

        loadModule('/main.jsx');
      } catch (err) {
        document.getElementById('root').innerHTML =
          '<div style="padding:2rem;font-family:sans-serif;color:#991b1b;">' +
          '<h2>MediAdmin AI failed to initialize UI</h2><pre>' + String(err) + '</pre></div>';
        console.error(err);
      }
    })();
  </script>
</body>
</html>"""


if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
else:
    @app.get("/", response_class=HTMLResponse)
    @app.get("/{full_path:path}", response_class=HTMLResponse)
    def serve_spa(full_path: str = ""):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found.")
        return HTMLResponse(content=STANDALONE_HTML)
