# telc B1 study app

`study/` contains the readable local source. `telc-b1-upload/` is the generated hosting folder, with file hashes recorded in `telc-b1-upload.build.json`.

## Build for hosting

Run from the project root:

```sh
npm ci --prefix study/tools
python3 study/tools/build_phone_site.py
python3 study/tools/check_phone_site.py
```

The build requires Node.js, Python 3 and `cwebp`. It validates the app, includes referenced media only, optimizes images, and minifies HTML, CSS and JavaScript, including inline scripts. Audio is copied without re-encoding. Preparation and practice use separate JavaScript bundles; practice loads on demand.

GitHub Actions passes the checked folder directly to the deployment job. Do not edit generated files. Rebuild after source or content changes.

`telc-b1-upload.build.json` records source and output hashes, deployed asset names and minification sizes. The checker rejects stale builds, missing or changed files and missing minification savings.

## Check local content and resources

```sh
python3 study/tools/check_study.py
python3 study/tools/audit_resources.py
```

The resource audit is read-only. Rendered pages and supplied caption files are retained build inputs even when the browser does not request them. Cleanup archives are in `archive/`; original test PDFs remain in their source folders.

In a GitHub checkout without the original PDF archive, use `python3 study/tools/check_study.py --runtime-only`. The hosting build uses this mode. See the root README for automatic deployment and contribution instructions.
