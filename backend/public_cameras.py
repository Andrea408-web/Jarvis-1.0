"""Curated public operator pages, not an unsecured camera discovery service.

Presence in the catalogue verifies provenance only. Availability, embedding and
whether the operator currently supplies live video must never be inferred from it.
"""
from copy import deepcopy
from urllib.parse import urlsplit
from .cameras import CAMERAS

_PROVIDER_NAMES = {
    'www.earthcam.com': 'EarthCam',
    'www.abbeyroad.com': 'Abbey Road Studios',
    'www.livefromiceland.is': 'Live from Iceland',
    'www.skylinewebcams.com': 'SkylineWebcams',
    'zugspitze.panomax.com': 'Zugspitze · Panomax',
    'www.muenchen.de': 'Stadt München',
    'www.berlin.de': 'Land Berlin',
}
_COUNTRIES = {
    'new-york': ('US', 'USA'), 'london': ('GB', 'Großbritannien'),
    'reykjavik': ('IS', 'Island'), 'venice': ('IT', 'Italien'),
    'zugspitze': ('DE', 'Deutschland'), 'muenchen': ('DE', 'Deutschland'),
    'berlin': ('DE', 'Deutschland'),
}
_DIRECTORY_IDS = {'muenchen', 'berlin'}


def catalogue():
    """Return bounded, credential-free sources whose origins match our CSP.

    No remote request, cookies, private address, camera credentials or fake
    availability result is included. The UI loads an operator only on selection.
    """
    items = []
    for original in CAMERAS:
        parsed = urlsplit(original['url'])
        if (parsed.scheme != 'https' or parsed.hostname not in _PROVIDER_NAMES
                or parsed.username or parsed.password or parsed.port not in {None, 443}):
            continue
        country_id, country = _COUNTRIES[original['id']]
        items.append({
            **deepcopy(original), 'country_id': country_id, 'country': country,
            'provider': _PROVIDER_NAMES[parsed.hostname],
            'embed_url': original['url'],
            'kind': 'operator_directory' if original['id'] in _DIRECTORY_IDS else 'operator_camera_page',
            'availability': 'not_checked', 'verified_at': None,
            'notice': 'Öffentliche Betreiberseite. Livebild und Einbettung sind nicht bestätigt.',
        })
    return {
        'items': items, 'count': len(items), 'network_required': True,
        'notice': 'Kuratierte öffentliche Standorte. Keine Suche nach privaten oder ungesicherten Kameras. Einträge sind kein Nachweis eines laufenden Livebilds.',
    }
