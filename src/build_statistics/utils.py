import math

from geopandas import GeoDataFrame

from build_statistics.models import Bounds


def get_2deg_cells(gdf: GeoDataFrame) -> list[Bounds]:
    """
    Extracts unique 2x2 degree cells from the geometric boundaries of a GeoDataFrame.

    :param gdf:
        A GeoDataFrame containing geometric data to be analyzed.
    :return:
        A list of tuples representing the unique 2x2 degree cells. Each tuple
        is structured as (min_lon, min_lat, max_lon, max_lat).
    """
    cells = set()

    for geom in gdf.geometry:
        if geom.is_empty:
            continue

        minx, miny, maxx, maxy = geom.bounds

        # Round bounding box to the nearest 2 degrees
        min_lon = round_down(minx, 2)
        max_lon = round_up(maxx, 2)
        min_lat = round_down(miny, 2)
        max_lat = round_up(maxy, 2)

        # Generate 2x2 degree cells within the bounds
        for lon in range(int(min_lon), int(max_lon), 2):
            for lat in range(int(min_lat), int(max_lat), 2):
                cell = (lon, lat, lon + 2, lat + 2)
                cells.add(cell)

    return list(cells)


def build_cells_from_bounds(bounds: Bounds, size: int = 2) -> list[Bounds]:
    cells = list()

    # Round bounding box to the nearest size degrees
    min_lon = round_down(bounds[0], size)
    max_lon = round_up(bounds[1], size)
    min_lat = round_down(bounds[2], size)
    max_lat = round_up(bounds[3], size)

    # Generate 2x2 degree cells within the bounds
    for lon in range(int(min_lon), int(max_lon), size):
        for lat in range(int(min_lat), int(max_lat), size):
            cell = (lon, lat, lon + size, lat + size)
            cells.append(cell)

    return cells


def round_down(val, base) -> float:
    """
    Rounds down a given value to the nearest multiple of a specified base.

    :param val:
        The value to be rounded down.
    :param base:
        The base to round down to.
    :return:
        The result of rounding down the value to the nearest multiple of
        the base.
    """

    return math.floor(val / base) * base


def round_up(val, base) -> float:
    """
    Rounds up a given value to the nearest multiple of a specified base.

    :param val:
        The value to be rounded down.
    :param base:
        The base to round down to.
    :return:
        The result of rounding down the value to the nearest multiple of
        the base.
    """

    return math.ceil(val / base) * base
