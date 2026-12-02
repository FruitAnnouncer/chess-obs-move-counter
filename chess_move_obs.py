import obspython as obs
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Lock, Thread
import re

VERSION = "1.0"
PORT = 8765
lock = Lock()
latest_move = None
source_name = ''
last_written = None
server = None
worker = None


class MoveHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        global latest_move
        if self.path != '/move':
            self.send_error(404)
            return
        if self.headers.get('X-Chess-OBS') != 'move-counter':
            self.send_error(403)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 1 <= length <= 12:
                raise ValueError()
            value = self.rfile.read(length).decode('ascii')
            if not re.fullmatch(r'0|[1-9][0-9]*', value):
                raise ValueError()
        except (ValueError, UnicodeError, OSError):
            self.send_error(400)
            return
        with lock:
            latest_move = value
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


class LocalServer(HTTPServer):
    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(1)
        return sock, addr


def refresh():
    global last_written
    with lock:
        value = latest_move
    if value is None or not source_name or last_written == (source_name, value):
        return
    source = obs.obs_get_source_by_name(source_name)
    if source is None:
        return
    settings = obs.obs_data_create()
    try:
        obs.obs_data_set_string(settings, 'text', value)
        obs.obs_source_update(source, settings)
        last_written = (source_name, value)
    finally:
        obs.obs_data_release(settings)
        obs.obs_source_release(source)


def script_description():
    return (
        'Chess.com OBS Move Counter v' + VERSION + '\n\n'
        'Displays the number of the last played move from the Chess.com '
        'analysis board in the selected OBS text source.\n\n'
        'Select a text source below and enable the companion Tampermonkey script. '
        'The browser reconnects automatically if OBS is restarted.\n\n'
        'Local connection: 127.0.0.1:' + str(PORT)
    )


def script_properties():
    props = obs.obs_properties_create()
    p = obs.obs_properties_add_list(props, 'source', 'Text source',
                                    obs.OBS_COMBO_TYPE_LIST, obs.OBS_COMBO_FORMAT_STRING)
    obs.obs_property_list_add_string(p, '(Select a text source)', '')
    sources = obs.obs_enum_sources()
    if sources is not None:
        try:
            for source in sources:
                source_id = obs.obs_source_get_id(source)
                if re.fullmatch(r'(text_gdiplus|text_ft2_source)(?:_v[0-9]+)?', source_id or ''):
                    name = obs.obs_source_get_name(source)
                    obs.obs_property_list_add_string(p, name, name)
        finally:
            obs.source_list_release(sources)
    return props


def script_update(settings):
    global source_name, last_written
    source_name = obs.obs_data_get_string(settings, 'source')
    last_written = None


def script_load(settings):
    global server, worker, latest_move, last_written
    latest_move = None
    last_written = None
    script_update(settings)
    try:
        server = LocalServer(('127.0.0.1', PORT), MoveHandler)
    except OSError as exc:
        obs.script_log(obs.LOG_ERROR, 'Chess OBS: Could not start local server: ' + str(exc))
        return
    worker = Thread(target=server.serve_forever, kwargs={'poll_interval': 0.1}, daemon=True)
    worker.start()
    obs.timer_add(refresh, 200)
    obs.script_log(obs.LOG_INFO, 'Chess OBS v' + VERSION + ': Local server listening on 127.0.0.1:' + str(PORT))


def script_unload():
    global server, worker
    obs.timer_remove(refresh)
    if server is not None:
        server.shutdown()
        server.server_close()
        server = None
    if worker is not None:
        worker.join(timeout=2)
        worker = None
