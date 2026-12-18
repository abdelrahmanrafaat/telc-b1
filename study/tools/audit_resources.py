#!/usr/bin/env python3
"""List runtime media and retained build inputs; never delete based on this audit."""
import json
from pathlib import Path

from build_phone_site import data_script, referenced_assets

STUDY = Path(__file__).resolve().parents[1]


def audit():
    references = set()
    for name in ('data/typed_papers.js', 'data/card_text.js', 'data/listening.js'):
        _, payload = data_script(name)
        references.update(referenced_assets(payload))
    missing = sorted(name for name in references if not (STUDY / name).is_file())
    groups = {'runtime': [], 'rendered_pages_for_build': [], 'caption_sources': [],
              'reference_pdf': [], 'review_before_removing': []}
    for path in sorted((STUDY / 'resources').rglob('*')):
        if not path.is_file():
            continue
        name = path.relative_to(STUDY).as_posix()
        if name in references:
            kind = 'runtime'
        elif path.parent.name == 'pages' and not path.name.startswith('practice-'):
            kind = 'rendered_pages_for_build'
        elif path.suffix == '.vtt':
            kind = 'caption_sources'
        elif path.name == 'telc_deutsch_b1_zd_uebungstest_1.pdf':
            kind = 'reference_pdf'
        else:
            kind = 'review_before_removing'
        groups[kind].append({'path': name, 'bytes': path.stat().st_size})
    return {'missing_runtime_assets': missing,
            'summary': {key: {'files': len(items), 'bytes': sum(x['bytes'] for x in items)}
                        for key, items in groups.items()},
            'files': groups}


if __name__ == '__main__':
    result = audit()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(bool(result['missing_runtime_assets']))
