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
python3 study/tools/build_phone_site.py
python3 study/tools/check_phone_site.py
```

The build validates the content, minifies HTML/CSS/JavaScript, optimizes images, and includes referenced media. Output goes to `telc-b1-upload/`. Generated hosting files and ZIPs are not committed.

## Deployment

GitHub Actions builds and checks every pull request. Pull requests from branches in this repository also receive a Netlify preview. Fork pull requests run without deployment credentials; a maintainer can create a preview from a reviewed branch in this repository.

Merges into `main` deploy to the existing Netlify site. In **Actions → Build and deploy → Run workflow**, leave **production** unchecked for a preview, or select `main` and check it for a production release.

Deployment requires the repository Actions secret `NETLIFY_AUTH_TOKEN`. The site ID is in the workflow. Netlify's Git-based automatic builds are not required and should stay disabled to avoid duplicate deployments.

Each deployment verifies the uploaded files against the build, including media hashes. Production also checks the public HTML, JavaScript, and CSS. Deployment URLs appear in the Actions run summary. Previews may require Netlify sign-in according to the site's visitor settings.

Production deployments consume Netlify credits. Preview uploads do not, but preview requests and bandwidth do. Roll back using the published deploy history in Netlify.

## Contributing

See [the contribution guide](.github/CONTRIBUTING.md). Original research PDFs and local archives are not required to build the app and are not in this repository. Their source references remain in the content metadata.
