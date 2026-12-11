# zarondo.com

The Zarondo Games website, served by GitHub Pages at https://zarondo.com. GitHub Pages
builds it with Jekyll, so every page shares one header and footer.

- `_layouts/default.html` is the page shell; `_includes/` holds the header, the footer
  (with the social icons) and the Steam button.
- `index.html` is the home page, which is the Ebens Puffoonery page.
- `about.html`, `press.html`, `privacy.html`, `terms.html` and `data-deletion.html` are the
  other pages. The press kit is linked from the footer and the About page, not the main menu.
  The data deletion page is linked from the privacy page's "Deleting your information"
  section; it is the "User data deletion"
  instructions URL in the Meta app's settings, so keep it at `/data-deletion/`.
- `style.css` styles every page; `assets/site.js` is the movement, kept to a few things: the studio logo building
  itself as the game's splash does, the game logo's wobble under the mouse, the hero's loop and
  its pause button, and the clips' play bubbles.
- `assets/` holds the studio logo, icons, link preview picture and the two fonts: Quicksand
  for everything on the home page and every heading and button, and Source Sans 3 for the
  reading text of the press kit and the legal pages (each TTF is the master; the WOFF2 the
  pages load is cut from it with fontTools' `pyftsubset`, to the same letters);
  `assets/puffoonery/` holds the game's logo and key art.
- Every page has its own link preview, the picture and words shown when someone shares it:
  `image`, `image_alt` and `description` in the page's front matter. The pictures are
  1200×630. The home page's is `assets/puffoonery/link-preview.jpg`; the others are in
  `assets/link-previews/`, made by `tools/make_link_previews.py` (run it again when the
  photo, the art, the screenshots or a page's title changes). A page without its own uses
  `assets/link-preview.png`, the studio logo.
- `CNAME` tells GitHub Pages which domain to serve.

**Page day:** put the Steam store link in `steam_url` in `_config.yml`. Every "Coming soon
to Steam" turns into a Wishlist on Steam button.

**Analytics:** put the site's Umami Cloud ID in `umami_website_id` in `_config.yml`. Every
page then loads Umami's script (counting on zarondo.com only, so previews aren't counted), and
the privacy page describes it; while it's empty, neither happens. The Wishlist button and the
social icons are tagged with `data-umami-event`, so their clicks are counted as events.

**Previewing:** the `site` entry in `.claude/launch.json` runs GitHub Pages' version of Jekyll
in Docker at http://localhost:4000. The first time, install the gems into the Docker volume:

```
docker run --rm -v zarondo-jekyll-gems:/usr/local/bundle ruby:3.3-slim sh -c "apt-get update && apt-get install -y build-essential && gem install github-pages webrick --no-document"
```

The studio logo files are generated in the game repository, under
`docs/concept-art/brand/studio`. The game's logo and key art come from
`docs/concept-art/brand` there, resized to WebP. Copy new versions from there; do not edit
them here.

**The game's footage.** Everything on the site that shows the game is filmed from a built copy of
it, never the editor, by the game repository's clip recorder: run the build with
`-clip <scene>,<scene>` (scenes are in its `View/*Scenes.cs`) and it writes each shot's 4K frames to
`Logs/clips/<scene>/<n>-<shot>` beside the game. Film from a copy of the build in its own folder
(`C:\games\builds\zarondo-site-build`), so nothing the game's own sessions film is overwritten.
`tools/cut_footage.py` cuts them for the site:

- the hero's loops: `assets/puffoonery/hero-loop.mp4` and `-av1.mp4` (wide, for landscape
  screens) and `hero-loop-tall` (the middle 4:5, for phones held upright). It opens on the
  pump-up, then each arena's moment. Keep the wide loop under about 6 MB and the tall under 3 MB.
- the home page's clips (`assets/puffoonery/clips/`): pump-up, spring, roll, charge and goals,
  each H.264, AV1 and a poster. They play only while on screen.
- the stills: the arenas (`assets/puffoonery/arenas/`, 1280×720; the list, names and features are
  in `_data/arenas.yml`), `split-screen.webp` and `career.webp`.

The arenas were picked on 10 December 2026 from fresh captures of every map (the game's
`tools/map-scores`), as the six that both a Sonnet and a Codex critic ranked in their top seven.
Pick again when the maps change.

The press kit's downloads (`assets/press/`: screenshots, logos, key art, the photo and one
zip of the lot) are made by `tools/make_press_kit.py`, from the game repository, the site's own
screenshots in `C:\games\builds\zarondo-site-press` (1920×1080 JPGs cut from the same takes,
not the Steam screenshots, which the game's sessions make) and the full-size headshot (a copy
of the one in Drive, Marketing › Photos of Charlie). Run it again when any of them changes;
if the files change, update the list in `press.html` and the zip's size on its button.

The social icons are from Simple Icons (simpleicons.org), released under CC0.
Quicksand is under the SIL Open Font Licence; see `assets/quicksand-licence.txt`.
