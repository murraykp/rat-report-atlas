"""Public municipal API readers. Uses curl's system TLS trust and stdlib JSON."""
import json
import subprocess
from urllib.parse import urlencode


def get_json(url, params=None, *, post=False):
    encoded = urlencode(params) if params else ''
    target = url + ('?' + encoded if encoded and not post else '')
    body = ['--data', encoded] if post else []
    result = subprocess.run(
        ['curl', '--fail', '--silent', '--show-error', '--location',
         '--compressed', '--max-time', '150', '--retry', '3', *body, target],
        check=True, capture_output=True,
    )
    data = json.loads(result.stdout)
    if isinstance(data, dict) and data.get('error'):
        raise ValueError(f'{url}: {data["error"]}')
    return data


def socrata(url, *, select, where, order, page_size=20000):
    """Select only required fields, with a deterministic order for paging."""
    offset = 0
    while True:
        rows = get_json(url, {'$select': select, '$where': where, '$order': order,
                              '$limit': page_size, '$offset': offset})
        if not isinstance(rows, list):
            raise ValueError(f'Unexpected response from {url}')
        yield from rows
        if len(rows) < page_size:
            break
        offset += len(rows)
