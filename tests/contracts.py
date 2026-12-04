"""Fixed, inert fixtures for the disposable DVWA lab. No external target support."""
import hashlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import struct
import sys
import zlib

folder = Path(sys.argv[1]) / 'hackable/uploads'
session = os.environ['LAB_SESSION']
form_path = '/vulnerabilities/upload/'
signature = bytes.fromhex('89504e470d0a1a0a')


def request(path, data=None, headers=None):
    connection = HTTPConnection('127.0.0.1', 8080, timeout=10)
    fields = {'Cookie': f'PHPSESSID={session}; security=low', **(headers or {})}
    connection.request('POST' if data is not None else 'GET', path, data, fields)
    response = connection.getresponse()
    result = response.status, response.read()
    connection.close()
    return result


def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))


def png(rgb=b'\x00\x00\x00', comment=b''):
    header = chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
    text = chunk(b'tEXt', b'Comment\0' + comment) if comment else b''
    return signature + header + text + chunk(b'IDAT', zlib.compress(b'\0' + rgb)) + chunk(b'IEND', b'')


def snapshot():
    return {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}


def upload(name, content, mime='image/png', use_token=True):
    status, form = request(form_path)
    assert status == 200 and b'Choose an image' in form
    token = re.search(rb"name='user_token' value='([^']+)'", form)
    parts = [('Upload', 'Upload')]
    if use_token and token:
        parts.append(('user_token', token[1].decode()))
    boundary = 'LabFormBoundary'
    body = b''.join(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
                    for key, value in parts)
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="uploaded"; filename="{name}"\r\n'
             f'Content-Type: {mime}\r\n\r\n').encode() + content + f'\r\n--{boundary}--\r\n'.encode()
    old = snapshot()
    status, html = request(form_path, body, {'Content-Type': f'multipart/form-data; boundary={boundary}'})
    new = snapshot()
    added = new.keys() - old.keys()
    changed = [p for p in old if new.get(p) != old[p]]
    observation = {'input': name, 'bytes': len(content), 'http': status,
                   'created': len(added), 'changed': len(changed)}
    if b'Invalid form token.' in html:
        observation['response'] = 'Invalid form token.'
    elif b'Choose a valid JPEG or PNG' in html:
        observation['response'] = 'Choose a valid JPEG or PNG smaller than 100000 bytes.'
    elif b'succesfully uploaded!' in html:
        observation['response'] = 'succesfully uploaded!'
    elif b'View image' in html:
        observation['response'] = 'View image'
    return observation, next(iter(added), None)


def page_selection():
    good, first = request('/vulnerabilities/fi/?page=file1.php')
    assert good == 200 and b'File 1' in first
    status, body = request('/vulnerabilities/fi/?page=lab-note.txt')
    seen = b'LAB-NOTE-08' in body
    return {'menu_http': good, 'note_http': status, 'marker_visible': seen,
            'pass': status == 404 and not seen}


def file_format():
    obs, path = upload('note.txt', b'Plain classroom note.\n', 'text/plain')
    obs['plain_text_saved'] = bool(path and path.read_bytes() == b'Plain classroom note.\n')
    obs['pass'] = obs['http'] == 422 and not obs['created'] and not obs['changed']
    return obs


def same_name():
    first, path = upload('tile.png', png())
    assert first['http'] == 200 and path
    before = snapshot()[path]
    second, other = upload('tile.png', png(b'\xff\xff\xff'))
    after = snapshot()[path]
    distinct = bool(other and other != path and snapshot()[other] != before)
    return {'first': first, 'second': second, 'original_sha256': before, 'final_sha256': after,
            'two_distinct_images': distinct,
            'pass': second['http'] == 200 and before == after and distinct}


def size_limit():
    def sized(size):
        image = png(comment=b'x' * (size - len(png(comment=b'x')) + 1))
        assert len(image) == size
        return image
    small, accepted = upload('small.png', sized(99999))
    assert accepted and small['http'] == 200
    large, path = upload('large.png', sized(100001))
    return {'small': small, 'large': large, 'saved_bytes': path.stat().st_size if path else 0,
            'pass': large['http'] == 422 and not large['created'] and not large['changed']}


def published_metadata():
    label = b'LAB-PRIVATE-08'
    obs, path = upload('sample.png', png(comment=label))
    assert obs['http'] == 200 and path
    status, image = request('/hackable/uploads/' + path.name)
    assert status == 200 and image.startswith(signature)
    obs.update(download_http=status, published_bytes=len(image), marker_visible=label in image,
               published_sha256=hashlib.sha256(image).hexdigest())
    obs['pass'] = label not in image
    return obs


def form_token():
    valid, saved = upload('valid.png', png())
    assert valid['http'] == 200 and saved
    incomplete, _ = upload('incomplete.png', png(), use_token=False)
    return {'normal': valid, 'incomplete': incomplete,
            'pass': incomplete['http'] == 403 and not incomplete['created'] and not incomplete['changed']}


cases = {'R1': page_selection, 'R2': file_format, 'R3': same_name,
         'R4': size_limit, 'R5': published_metadata, 'T6': form_token}
results = {}
if sys.argv[2] == 'review':
    while len(results) < len(cases):
        remaining = [name for name in cases if name not in results]
        print('Choose one case: ' + ', '.join(remaining), file=sys.stderr, flush=True)
        choice = input().strip().upper()
        if choice in remaining:
            results[choice] = cases[choice]()
            print(json.dumps(results[choice], indent=2), file=sys.stderr, flush=True)
else:
    results = {name: case() for name, case in cases.items()}
print(json.dumps(results, indent=2))
sys.exit(0 if all(result['pass'] for result in results.values()) else 1)
