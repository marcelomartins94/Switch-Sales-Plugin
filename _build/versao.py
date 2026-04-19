# coding: utf-8
from datetime import date
try:
    from ..__buildnumber__ import Build, Develop
except (ImportError, ValueError) as e:
    Build = 0
    Develop = True
from ..__version__ import MajorVersion, MinorVersion, Release

VERSION = (MajorVersion, MinorVersion, Release, Build)


def version_info():
    return dict(
        fileversion='.'.join(str(x) for x in VERSION),
        version='.'.join(str(x) for x in VERSION[:3]),
        build_number=Build,
        year=date.today().year,
        develop=Develop
    )
