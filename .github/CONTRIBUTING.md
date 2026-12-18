# Contributing

Fork the repository, create a branch, and open a pull request against `main`.

## Check a change

Follow the setup in the root README, then run:

```sh
python3 study/tools/check_study.py --runtime-only
python3 -m unittest discover --start-directory study/tools --pattern 'test_*.py' --verbose
python3 study/tools/build_phone_site.py
python3 study/tools/check_phone_site.py
```

Use the local app to exercise the part you changed. For layout changes, check both desktop and mobile widths.

Edit readable source in `study/`, not generated hosting output. Include the updated lockfile when changing npm dependencies. Never commit authentication tokens, private keys, browser data, or local progress.

For an answer-key correction, identify the test, section, question, expected answer, and evidence. If adding media or learning material, include its source and permission to redistribute it.

## Pull requests

Describe what changed and how you checked it. Keep each pull request focused on one change.

The independent **Tests** and **Build** jobs run in parallel. Both are required to merge into `main`. Deployment waits for both and uses the checked build artifact.

Actions checks and builds fork pull requests without access to Netlify credentials. Automatic previews are limited to branches in the main repository. A maintainer can review a fork's changes, bring them into a branch, and run a preview. Do not use `pull_request_target` to run contributor code with deployment secrets.

## Source audits

`check_study.py --runtime-only` checks the app and content included in GitHub. `check_study.py` additionally audits the original PDFs, which are kept locally outside this repository. Publishing uses the runtime check.
