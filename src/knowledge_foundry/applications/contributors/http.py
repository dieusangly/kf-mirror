"""Serve either of the local contributor apps."""

import argparse
from getpass import getpass
from http.cookies import CookieError, SimpleCookie
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import quote, unquote, urlsplit

from knowledge_foundry.shared.paths import REPOSITORY_ROOT as ROOT
from knowledge_foundry.storage.accounts import Accounts, LoginLimited, SESSION_SECONDS, connect, manageable
from knowledge_foundry.storage.contributions import Contributions
from .catalog import CATEGORIES, FAMILIES, load_catalog
from .submissions import (FILE_SUFFIXES, MAX_FILE_BYTES, choice, source_fields, text_field,
                          MAX_LOGIN_REQUEST_BYTES, MAX_REQUEST_BYTES, REVIEW_OUTCOMES,
                          REVIEW_SECTIONS, record_contribution)

APP_DIR = ROOT / 'apps/contributors'
FOUNDRY_DIR = ROOT / 'apps/reasoning_foundry'
SHARED_ASSETS = {
    '/styles.css': (APP_DIR / 'styles.css', 'text/css; charset=utf-8'),
    '/common.js': (APP_DIR / 'common.js', 'text/javascript; charset=utf-8'),
}
ASSETS = {
    'corpus': SHARED_ASSETS | {
        '/': (APP_DIR / 'index.html', 'text/html; charset=utf-8'),
        '/app.js': (APP_DIR / 'app.js', 'text/javascript; charset=utf-8'),
    },
    'foundry': SHARED_ASSETS | {
        '/': (FOUNDRY_DIR / 'index.html', 'text/html; charset=utf-8'),
        '/foundry.js': (FOUNDRY_DIR / 'foundry.js', 'text/javascript; charset=utf-8'),
    },
}


def public_origin(value):
    try:
        parts = urlsplit(value)
        if (parts.scheme == 'https' and parts.hostname and parts.username is None
                and parts.path in ('', '/') and not parts.query and not parts.fragment
                and not any(char.isspace() or char == '\\' for char in value)
                and (parts.port is None or 0 < parts.port <= 65535)):
            return 'https://' + parts.netloc.lower().removesuffix(':443')
    except ValueError:
        pass
    raise argparse.ArgumentTypeError('Indiquez une origine HTTPS sans chemin, par exemple https://corpus.example.org.')


class ContributorHandler(BaseHTTPRequestHandler):
    @property
    def surface(self):
        # Older documentary replay tools mount a Foundry directly on this handler.
        return getattr(self.server, 'surface', 'foundry' if getattr(self.server, 'foundry', None) else 'corpus')

    def send_bytes(self, data, mime, status=HTTPStatus.OK, headers=()):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy',
                         "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, data, status=HTTPStatus.OK, headers=()):
        encoded = json.dumps(data, ensure_ascii=False).encode()
        self.send_bytes(encoded, 'application/json; charset=utf-8', status, headers)

    def allowed_request(self):
        port = self.server.server_port
        host = self.headers.get('Host', '').lower()
        origin = self.headers.get('Origin')
        public = self.server.public_origin
        if public:
            allowed = host == urlsplit(public).netloc and origin in (None, public)
        else:
            allowed = host in {f'127.0.0.1:{port}', f'localhost:{port}'} and origin in (None, f'http://{host}')
        if not allowed:
            self.send_json({'error': 'Adresse de connexion non autorisée.'}, HTTPStatus.FORBIDDEN)
        return allowed

    def session_cookie(self, token, age):
        name = self.server.session_cookie_name
        secure = '; Secure' if self.server.public_origin else ''
        return ('Set-Cookie', f'{name}={token}; Path=/; Max-Age={age}; HttpOnly; SameSite=Strict{secure}')

    def session_token(self):
        try:
            cookies = SimpleCookie(self.headers.get('Cookie', ''))
            cookie = cookies.get(self.server.session_cookie_name)
            if cookie and re.fullmatch(r'[A-Za-z0-9_-]{43}', cookie.value):
                return cookie.value
        except CookieError:
            pass
        return None

    def require_login(self):
        self.send_json({'error': 'Connectez-vous pour accéder à cet espace.'}, HTTPStatus.UNAUTHORIZED)

    def do_GET(self):
        if not self.allowed_request():
            return
        route = urlsplit(self.path).path
        if asset := ASSETS[self.surface].get(route):
            filename, mime = asset
            self.send_bytes(filename.read_bytes(), mime)
            return
        if route == '/favicon.ico':
            self.send_bytes(b'', 'image/x-icon', HTTPStatus.NO_CONTENT)
            return
        user = self.server.accounts.session_user(self.session_token())
        if route == '/api/session':
            self.send_json({'user': user})
        elif user is None:
            self.require_login()
        elif self.surface == 'foundry':
            foundry = getattr(self.server, 'foundry', None)
            if foundry is None:
                self.send_json({'error': 'Inventaire indisponible.'}, HTTPStatus.NOT_FOUND)
                return
            try:
                if route == '/api/foundry':
                    result = foundry.summary(user)
                    if getattr(self.server, 'demonstration', False):
                        result.update(demonstration_only=True, mode='demonstration', queue=[], events=[], releases=[])
                        result['receipts'] = [
                            row for row in result['receipts'] if row['metadata']['original_mode'] == 'demonstration'
                        ]
                elif re.fullmatch(r'/api/foundry/documents/[0-9]{1,18}', route):
                    name, content = foundry.document(user, int(route.split('/')[-1]))
                    self.send_bytes(content, 'application/octet-stream', headers=(
                        ('Content-Disposition', f"attachment; filename*=UTF-8''{quote(name, safe='')}"),
                    ))
                    return
                elif route.startswith('/api/foundry/records/'):
                    result = foundry.record(user, unquote(route.split('/')[-1]))
                else:
                    raise KeyError(route)
            except PermissionError as error:
                self.send_json({'error': str(error)}, HTTPStatus.FORBIDDEN)
            except KeyError:
                self.send_json({'error': 'Version introuvable.'}, HTTPStatus.NOT_FOUND)
            else:
                self.send_json(result)
        elif route == '/api/catalog':
            self.send_json(self.server.catalog)
        elif route == '/api/contributions':
            self.send_json(self.server.contributions.list(user))
        elif route == '/api/history':
            self.send_json(self.server.contributions.history(user))
        elif route.startswith('/api/cases/') and (case := self.server.cases.get(route.split('/')[-1])):
            self.send_json(case)
        elif re.fullmatch(r'/documents/[0-9]{1,18}', route) and (
            document := self.server.contributions.document(int(route.split('/')[-1]))
        ):
            name, content = document
            self.send_bytes(content, 'application/octet-stream', headers=(
                ('Content-Disposition', f"attachment; filename*=UTF-8''{quote(name, safe='')}"),
            ))
        else:
            self.send_json({'error': 'Page introuvable.'}, HTTPStatus.NOT_FOUND)

    def do_POST(self):
        if not self.allowed_request():
            return
        route = urlsplit(self.path).path
        kind = {'/api/login': 'login', '/api/logout': 'logout'}.get(route)
        if self.surface == 'corpus' and kind is None:
            kind = {'/api/sources': 'source', '/api/reviews': 'review', '/api/typologies': 'typology',
                    '/api/contributions/state': 'transition'}.get(route)
        if self.surface == 'foundry' and route.startswith('/api/foundry/') and getattr(self.server, 'foundry', None):
            kind = 'foundry'
        if kind is None:
            self.send_json({'error': 'Page introuvable.'}, HTTPStatus.NOT_FOUND)
            return
        if self.headers.get_content_type() != 'application/json':
            self.send_json({'error': 'Format de requête invalide.'}, HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
            return
        try:
            token = self.session_token()
            if kind not in ('login', 'logout'):
                user = self.server.accounts.session_user(token)
                if user is None:
                    self.require_login()
                    return
            size = int(self.headers.get('Content-Length', '0'))
            limit = MAX_LOGIN_REQUEST_BYTES if kind in ('login', 'logout') else MAX_REQUEST_BYTES
            if size > limit:
                self.send_json({'error': 'La requête dépasse la taille autorisée.'}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                return
            if size < 1:
                raise ValueError('La contribution est vide.')
            try:
                data = json.loads(self.rfile.read(size))
            except ValueError:
                raise ValueError('Le formulaire est illisible.') from None
            if not isinstance(data, dict):
                raise ValueError('Le formulaire est invalide.')
            if kind == 'login':
                self.login(data, token)
                return
            if kind == 'logout':
                self.server.accounts.logout(token)
                self.send_json({'user': None}, headers=(self.session_cookie('', 0),))
                return
            if kind == 'foundry':
                action = route.removeprefix('/api/foundry/')
                if getattr(self.server, 'demonstration', False):
                    record = self.server.foundry.change(user, action, data, demonstration=True)
                else:
                    record = self.server.foundry.change(user, action, data)
            else:
                record = self.record_contribution(user, kind, data)
        except LoginLimited as error:
            self.send_json({'error': 'Trop de tentatives de connexion. Réessayez plus tard.'},
                           HTTPStatus.TOO_MANY_REQUESTS, (('Retry-After', str(error.seconds)),))
        except PermissionError as error:
            self.send_json({'error': str(error)}, HTTPStatus.FORBIDDEN)
        except ValueError as error:
            self.send_json({'error': str(error)}, HTTPStatus.BAD_REQUEST)
        except LookupError as error:
            self.send_json({'error': str(error)}, HTTPStatus.NOT_FOUND)
        except sqlite3.IntegrityError:
            self.send_json({'error': 'Une proposition utilise déjà ce code. Retrouvez-la dans l’historique.'},
                           HTTPStatus.CONFLICT)
        except (sqlite3.Error, OSError):
            self.log_error('Contribution storage unavailable')
            self.send_json({'error': 'L’enregistrement est indisponible. Réessayez.'}, HTTPStatus.SERVICE_UNAVAILABLE)
        else:
            self.send_json(record, HTTPStatus.OK if kind == 'transition' else HTTPStatus.CREATED)

    def login(self, data, token):
        session = self.server.accounts.login(data.get('email'), data.get('password'), token)
        if session is None:
            self.send_json({'error': 'E-mail ou mot de passe incorrect.'}, HTTPStatus.UNAUTHORIZED)
            return
        user, new_token = session
        self.send_json({'user': user}, headers=(self.session_cookie(new_token, SESSION_SECONDS),))

    def record_contribution(self, user, kind, data):
        return record_contribution(self.server.contributions, self.server.cases, user, kind, data)


def default_store(artifacts, surface, requested=None):
    if surface == 'corpus':
        return requested or artifacts / 'db/corpus-lcb-ft.sqlite3'
    current = artifacts / 'db/foundry.sqlite3'
    locations = (current, artifacts / 'reasoning-foundry/tax-law-pilot-2/foundry.sqlite3',
                 artifacts / 'reasoning-foundry/tax-law/foundry.sqlite3')
    # A missing historical --store path must not silently create a second account store.
    if requested is not None and (requested.exists() or requested.resolve() not in locations):
        return requested
    existing = [path for path in locations if path.exists()]
    if not existing:
        return current
    if any(not existing[0].samefile(path) for path in existing[1:]):
        raise ValueError('Deux bases Foundry distinctes. Choisissez la base avec --store.')
    return existing[0]


def main(surface='corpus'):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    is_foundry = surface == 'foundry'
    parser.add_argument('--port', type=int, default=8505 if is_foundry else 8503)
    parser.add_argument('--store', type=Path)
    parser.add_argument('--public-origin', type=public_origin)
    parser.add_argument('--create-user', metavar='EMAIL')
    parser.add_argument('--name', help='Nom affiché dans l’historique pour le compte créé.')
    parser.add_argument('--admin', action='store_true', help='Créer un compte administrateur.')
    if is_foundry:
        parser.add_argument('--foundry-fixture', type=Path, metavar='REPLAY', help='Ouvrir le lot synthétique de replay.')
        parser.add_argument('--foundry-role', nargs=2, metavar=('EMAIL', 'ROLE'), help='Habiliter un compte de la copie locale.')
        parser.add_argument('--atelier', action='store_true', help='Ouvrir le circuit manuel sur une copie locale.')
    args = parser.parse_args()
    try:
        args.store = default_store(ROOT / 'artifacts', surface, args.store)
    except ValueError as error:
        parser.error(str(error))
    if is_foundry and args.atelier and args.public_origin:
        parser.error('L’atelier manuel utilise une copie locale.')
    if is_foundry and args.foundry_role:
        email, role = args.foundry_role
        from knowledge_foundry.storage.foundry import grant_role
        try:
            grant_role(args.store, email, role)
        except (ValueError, sqlite3.Error) as error:
            parser.error(str(error))
        return
    if args.create_user and not args.name:
        parser.error('--create-user requiert --name.')
    if not args.create_user and (args.name or args.admin):
        parser.error('--name et --admin s’utilisent avec --create-user.')
    if args.create_user:
        try:
            password = getpass('Mot de passe : ')
            if password != getpass('Confirmer le mot de passe : '):
                raise ValueError('Les mots de passe diffèrent.')
            Accounts(args.store).add(args.create_user, args.name, password, admin=args.admin)
        except sqlite3.IntegrityError:
            parser.exit(1, 'Un compte utilise déjà cette adresse e-mail.\n')
        except ValueError as error:
            parser.exit(1, f'{error}\n')
        print('Compte créé.')
        return
    with ThreadingHTTPServer(('127.0.0.1', args.port), ContributorHandler) as server:
        server.surface = surface
        server.public_origin = args.public_origin
        cookie = surface + '_session'
        server.session_cookie_name = '__Host-' + cookie if args.public_origin else cookie
        server.accounts = Accounts(args.store)
        server.contributions = Contributions(args.store)
        server.foundry = None
        server.demonstration = is_foundry and not args.atelier
        if not is_foundry:
            try:
                server.cases, catalog = load_catalog()
            except (OSError, ValueError, KeyError) as error:
                parser.exit(1, f'Impossible de charger les jeux de données acceptés · {error}\n')
            server.catalog = catalog | {'review_sections': REVIEW_SECTIONS, 'review_outcomes': REVIEW_OUTCOMES}
        elif args.foundry_fixture:
            from .foundry import Foundry
            rows = json.loads((args.foundry_fixture / 'records.json').read_bytes())
            base = json.loads((args.foundry_fixture / 'base.json').read_bytes())
            server.foundry = Foundry(args.store, rows, base, ROOT / 'examples/reasoning-foundry', fixture=True)
        else:
            from .published_catalog import installed_foundry
            server.foundry = installed_foundry(ROOT, args.store, args.public_origin,
                                               account_access=server.demonstration)
        origin = args.public_origin or f'http://127.0.0.1:{server.server_port}'
        label = 'Reasoning Foundry' if is_foundry else 'Corpus LCB-FT'
        print(f'{label} · {origin}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if server.foundry:
                server.foundry.store.close()


if __name__ == '__main__':
    main()
