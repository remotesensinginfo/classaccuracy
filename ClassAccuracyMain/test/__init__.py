# Import qgis libs when available so the correct API version is configured
try:
    import qgis  # pylint: disable=unused-import  # NOQA
except ImportError:
    qgis = None