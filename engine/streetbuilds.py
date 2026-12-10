"""Twenty curated builds through the existing portable vehicle format.
Read-only catalogue; placement still uses vehicleshare and garage.apply's checks.
"""
from copy import deepcopy
from functools import lru_cache
from streetbuilddata import BUILDS
import vehicleshare

@lru_cache(maxsize=1)
def _catalogue():
    builds = []
    for spec in BUILDS:
        car, = vehicleshare.read({'code':spec['code']})
        vehicleshare.catalogue_check(car)
        builds.append(dict(spec, car=dict(car, label=spec['title'], note=spec['description'])))
    return {'builds':builds, 'experimental':True, 'tested':False,
            'note':'Maximum catalogue upgrade stages where known. Top speed and permanent invincibility are not verified save options. Native tyres and sizing are retained.',
            'previewNote':'Geometry study: selected aero and rims. Livery and finish textures are unavailable; factory paint is approximate.',
            'source':{'repository':'DurtyFree/gta-vi-data-dumps', 'commit':'d8c6bc8dfaa7c1456336f5fdaf74aca85a457e13', 'file':'vehicles.json'}}

def catalogue():
    return deepcopy(_catalogue())
