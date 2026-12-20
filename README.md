# NB Classic website

Static site for [NB Classic](https://nbclassic.hiimobapps.cn/), the retro film camera for iPhone: landing page, privacy policy and support, in the app's eleven languages (English at `/`, the others at `/zh/`, `/zh-hant/`, `/ja/`, `/ko/`, `/de/`, `/fr/`, `/es/`, `/it/`, `/pt-br/`, `/ru/`). Served by GitHub Pages from `main`; custom domain via `CNAME`.

The site is dressed like the camera: a brushed-chrome top plate as the header, black leatherette, film boxes drawn like the app's own box art, prints rendered by the app's film engine, a darkroom under safelight. Textures, colours and type (Futura) come from the app.

Everything the site says comes from the app repository, so the two cannot drift apart:

```sh
python3 tools/sync.py ../NBCameraClassic   # listing, film catalog, app translations, prints, textures, icon, screenshots
python3 tools/build.py                      # regenerate every page
python3 tools/og.py                         # social preview image (assets/og.jpg)
python3 tools/check_i18n.py                 # check the translations against en.json
```

- `tools/listing/` is the App Store listing as last synced; the landing page is laid out from its description. Change it in the app repository's `store-listing/`, not here.
- `tools/films.json` and `tools/app-strings/` come from the app's code and string catalog (film names, box art, packs, Classic Club features, and their translations).
- `tools/i18n/` holds the site-only copy: navigation, privacy policy, support. Edit these here.
- `tools/build.py` has the settings: `APP_STORE_URL`, and `UPDATED` for the privacy policy date.

No analytics, cookies or third-party requests. Translations other than English and Simplified Chinese were machine-translated and have not been reviewed by native speakers.
