# telc B1 practice desk

Practice German vocabulary, reading, language elements, listening, writing, and speaking.

Live app: https://cool-yeot-cac844.netlify.app/

## Local development

Requires Node.js 24, Python 3.12, and `cwebp`. On macOS, install WebP with `brew install webp`; on Ubuntu, use `sudo apt-get install webp`.

```sh
npm ci --prefix study/tools
python3 study/tools/serve.py
```

Open http://localhost:8766/. Edit the files in `study/`.

## Build and check

```sh
python3 study/tools/check_study.py --runtime-only
python3 -m unittest discover --start-directory study/tools --pattern 'test_*.py' --verbose
python3 study/tools/build_phone_site.py
python3 study/tools/check_phone_site.py
```

The build validates the content, minifies HTML/CSS/JavaScript, optimizes images, and includes referenced media. Output goes to `telc-b1-upload/`, with file hashes in `telc-b1-upload.build.json`. Generated hosting files and the build report are not committed.

## Deployment

GitHub Actions runs **Tests** and **Build** as independent, parallel jobs on every pull request. The Tests job checks exercise data, transcripts, source links, deployment verification, and JavaScript syntax. Build creates and checks the minified hosting output. Both checks must pass before a pull request can merge into `main`.

Deploy waits for both jobs and receives the checked build folder and its hash report through GitHub artifacts. It verifies every file before publishing. Pull requests from branches in this repository receive a Netlify preview. Fork pull requests run without deployment credentials or upload artifacts; a maintainer can create a preview from a reviewed branch in this repository. Temporary build artifacts are deleted after the deployment job finishes or is skipped, with a one-day retention limit as a fallback.

Merges into `main` deploy to the existing Netlify site. In **Actions → Build and deploy → Run workflow**, leave **production** unchecked for a preview, or select `main` and check it for a production release.

Deployment requires the repository Actions secret `NETLIFY_AUTH_TOKEN`. The site ID is in the workflow. Netlify's Git-based automatic builds are not required and should stay disabled to avoid duplicate deployments.

Each deployment verifies the uploaded files against the build, including media hashes. Production also checks the public HTML, JavaScript, and CSS. Deployment URLs appear in the Actions run summary. Previews may require Netlify sign-in according to the site's visitor settings.

Production deployments consume Netlify credits. Preview uploads do not, but preview requests and bandwidth do. Roll back using the published deploy history in Netlify.

## Contributing

See [the contribution guide](.github/CONTRIBUTING.md). Original research PDFs and local archives are not required to build the app and are not in this repository. Their source references remain in the content metadata.
