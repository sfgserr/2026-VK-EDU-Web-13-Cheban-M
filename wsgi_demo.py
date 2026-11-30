import json
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.util import FileWrapper


SAMPLE = Path(__file__).resolve().parent / 'core' / 'static' / 'sample.html'
TEMPLATE = SAMPLE.read_text(encoding='utf-8')
SAMPLE_TIME = '2000-01-01T00:00:00Z'
MAX_FORM_BYTES = 1024 * 1024


def response(start_response, status, content_type, body, extra_headers=()):
    headers = [('Content-Type', content_type), ('Content-Length', str(len(body)))]
    start_response(status, headers + list(extra_headers))
    return [body]


def form_parameters(environ):
    length = int(environ.get('CONTENT_LENGTH') or 0)
    if length < 0:
        raise ValueError
    if length > MAX_FORM_BYTES:
        raise OverflowError
    body = environ['wsgi.input'].read(length)
    content_type = environ.get('CONTENT_TYPE', '')
    if content_type.startswith('multipart/form-data'):
        header = f'Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n'.encode()
        message = BytesParser(policy=policy.default).parsebytes(header + body)
        if not message.is_multipart():
            raise ValueError
        result = {}
        for part in message.iter_parts():
            name = part.get_param('name', header='content-disposition')
            if name is not None and part.get_filename() is None and part.get_content_maintype() == 'text':
                charset = part.get_content_charset() or 'utf-8'
                value = part.get_payload(decode=True).decode(charset)
                result.setdefault(name, []).append(value)
        return result
    if body and content_type.split(';', 1)[0].strip().lower() != 'application/x-www-form-urlencoded':
        raise TypeError
    return parse_qs(body.decode('utf-8'), keep_blank_values=True, max_num_fields=1000)


def application(environ, start_response):
    path = environ.get('PATH_INFO', '/')
    method = environ.get('REQUEST_METHOD', 'GET')
    if path not in ('/', '/sample.html', '/benchmark/dynamic/'):
        return response(start_response, '404 Not Found', 'text/plain', b'Not found\n')
    allowed = ('GET', 'HEAD', 'POST') if path == '/' else ('GET', 'HEAD')
    if method not in allowed:
        return response(
            start_response, '405 Method Not Allowed', 'text/plain', b'Method not allowed\n',
            [('Allow', ', '.join(allowed))],
        )

    if path == '/sample.html':
        file = SAMPLE.open('rb')
        start_response('200 OK', [
            ('Content-Type', 'text/html; charset=utf-8'),
            ('Content-Length', str(SAMPLE.stat().st_size)),
        ])
        return environ.get('wsgi.file_wrapper', FileWrapper)(file)
    if path == '/benchmark/dynamic/':
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        body = TEMPLATE.replace(SAMPLE_TIME, timestamp, 1).encode()
        return response(start_response, '200 OK', 'text/html; charset=utf-8', body)

    try:
        query = parse_qs(environ.get('QUERY_STRING', ''), keep_blank_values=True, max_num_fields=1000)
        post = form_parameters(environ) if method == 'POST' else {}
    except (ValueError, LookupError):
        return response(start_response, '400 Bad Request', 'text/plain', b'Malformed form\n')
    except OverflowError:
        return response(start_response, '413 Payload Too Large', 'text/plain', b'Form is too large\n')
    except TypeError:
        return response(start_response, '415 Unsupported Media Type', 'text/plain', b'Expected form data\n')
    body = json.dumps({'GET': query, 'POST': post}, ensure_ascii=False, indent=2).encode()
    return response(start_response, '200 OK', 'application/json; charset=utf-8', body)
