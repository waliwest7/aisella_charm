# Deploying the Aisella Charm catalog API — for free

This is a small Flask app + one SQLite file. No paid database, no paid
hosting required. Two good free options below — pick one.

## Option A: Render.com (recommended — easiest, includes a free persistent disk)

1. Push this `aisella-backend` folder to a GitHub repo (can be a new,
   private repo just for this).
2. Go to https://render.com → New → Web Service → connect that repo.
3. Settings:
   - Runtime: Python 3
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
   - Instance type: Free
4. Add a free persistent disk so `catalog.db` survives restarts/redeploys:
   - Render dashboard → your service → "Disks" → Add Disk
   - Mount path: `/opt/render/project/src` (or wherever the repo is checked
     out — Render shows the exact path)
   - Size: 1 GB is free and far more than this needs
5. Add environment variables:
   - `ADMIN_PASSWORD` = whatever password you want for the admin panel
   - `STOREFRONT_URL` = the URL where your storefront HTML page ends up
     living (e.g. a GitHub Pages or Netlify URL). Anyone who visits the
     API's root URL directly gets redirected there instead of seeing
     Flask's default "Not Found" page.
6. Deploy. Render gives you a URL like `https://aisella-api.onrender.com`.
7. Put that URL into `API_BASE` in both `admin.html` and the storefront
   HTML (see below).

Free-tier note: Render's free web services sleep after 15 minutes of no
traffic and take ~30-50 seconds to wake on the next request. Fine for a
small shop; if that delay ever becomes annoying, Render's cheapest paid
tier removes it.

## Option B: PythonAnywhere (no sleep, also free)

1. Create a free account at https://www.pythonanywhere.com
2. Upload `app.py` and `requirements.txt` (Files tab, or use their
   in-browser bash console with git clone).
3. Open a Bash console there and run: `pip install --user -r requirements.txt`
4. Web tab → Add a new web app → Flask → point it at `app.py`.
5. Web tab → Environment variables → add `ADMIN_PASSWORD`.
6. Reload the web app. You'll get a URL like
   `https://yourusername.pythonanywhere.com`.

PythonAnywhere's free tier doesn't sleep, but outbound internet access
from free accounts is restricted to a small allowlist — that's irrelevant
here since this app doesn't call out to anything.

## After deploying: point the frontend at it

In both `admin.html` and the storefront HTML file, find this line near
the top of the `<script>` block:

```js
const API_BASE = "http://localhost:5000";
```

Change it to your deployed URL, e.g.:

```js
const API_BASE = "https://aisella-api.onrender.com";
```

## Deploying the storefront (the actual website) on Netlify

This is the page customers visit — separate from the API above.

**Option A — drag and drop (fastest)**

1. Rename `aisella-charm-landing-page.html` to `index.html` on your
   computer (Netlify serves `index.html` as the homepage automatically).
2. Go to https://app.netlify.com → sign up/log in (free).
3. From the dashboard, drag that `index.html` file onto the drop zone
   that says "Drag and drop your site folder here."
4. Netlify deploys instantly and gives you a URL like
   `https://random-name-123.netlify.app`.
5. Optional: Site settings → Change site name → pick something like
   `aisella-charm.netlify.app`.

**Option B — connect a GitHub repo (better if you'll keep editing it)**

1. Push your site files to a GitHub repo.
2. Netlify → Add new site → Import an existing project → connect
   GitHub → pick the repo.
3. Leave build settings blank (no build step needed for a static HTML
   file) and deploy.
4. Every push to GitHub auto-redeploys.

**Give customers the Netlify URL — that's the site.** The API URL
(Render/PythonAnywhere) is never shown to customers; the storefront page
just calls it quietly in the background to load products.

## Putting it all together — the full order

1. Deploy the API (Option A or B above) → note its URL.
2. Set `API_BASE` in both `index.html` (storefront) and `admin.html` to
   that API URL.
3. Deploy `index.html` to Netlify → note its URL.
4. Go back to the API host's environment variables and set
   `STOREFRONT_URL` to the Netlify URL, so anyone who visits the API's
   root URL directly gets redirected to the real site instead of a
   "Not Found" page.
5. From then on, edits made in `admin.html` show up live for every
   visitor to the Netlify site — no need to redeploy anything for a
   catalog change, only if you edit the HTML/design itself.

## Running it locally first (optional, to try before deploying)

```bash
cd aisella-backend
pip install -r requirements.txt
python app.py
```

This starts the API at `http://localhost:5000`. Open `admin.html` and
the storefront page in a browser on the same machine and they'll talk to
it directly — good for testing changes before you deploy.
# aisella_charm
