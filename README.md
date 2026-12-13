# jeromethelia.com

Static portfolio site. Content lives in `content/`; `build.py` turns it into the site in `_site/`.
Every push to `main` rebuilds and publishes via GitHub Pages (see `.github/workflows/deploy.yml`).

## Add a project

1. Put the stills in `content/images/<slug>/` (any size; they're resized at build).
2. Create `content/projects/<slug>.md`:

   ```markdown
   ---
   title: "CUT YOUR TEETH"
   media:
     - cut-your-teeth-01.jpg
     - cut-your-teeth-02.jpg
     - video: https://vimeo.com/123456789
       poster: cut-your-teeth-03.jpg
   ---
   narrative feature (2027)
   DP: Name
   Dir: Sam Goodwin
   [More info](https://example.com)
   ```

   Each line of the text becomes its own line on the page. Vimeo and YouTube links both work.
   Optional: `rows: [1, 2, 3]` in the front matter lays the images out in full-width rows
   (1 on the first line, 2 on the next...) instead of four across. See `broken-spectre.md`.
3. Add `<slug>` to the right section in `content/sections.yml` (top of the list = top of the page).

The project gets its own page at `/<slug>/` and appears on its section page.

## Other content

- `content/home.yml` — homepage slideshow: stills (in `content/images/home/`) grouped by project; groups play in random order each visit
- `content/pages/about.md`, `content/pages/contact.md`
- `content/redirects.yml` — old URLs that should forward to new ones
- `site.yml` — site title, description, domain
- Look and feel: `static/css/site.css`, `templates/`

## Preview locally

```
pip install -r requirements.txt
python build.py --serve     # http://localhost:8000
```
