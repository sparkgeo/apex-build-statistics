from urllib.parse import urlencode, urlunparse

import numpy as np
import urllib3
from geopandas import GeoDataFrame
from pandas import DataFrame
from pydantic_core import Url
from shapely import Polygon, box

from build_statistics.models import BaseCoverageClass, VisualizationHint, bounds
from build_statistics.utils import round_down, round_up

# On 2025/05/21, world-soils's certificate was invalid.
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
units: str = "km²"
# visualization_hint = VisualizationHint.HISTOGRAM


def _get_2deg_cells(gdf: GeoDataFrame) -> list[bounds]:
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


class WorldSoilsCoverage(BaseCoverageClass):
    visualization_hint = VisualizationHint.HISTOGRAM

    def __init__(self, coverage: str):
        super().__init__()
        self._coverage = coverage

        vmin: float = 0.0
        vmax: float = 3000.0
        num_bins: int = 75
        bin_edges = np.linspace(vmin, vmax, num_bins + 1)
        right_labels = np.floor(bin_edges[1:]).astype(int)

        self.columns = [f"{int(b)}" for b in right_labels]

    def get_tile_keys(self, df: DataFrame) -> list[tuple[bounds, Url]]:
        polygons = df[df["apex:level"] == 0]

        cells = _get_2deg_cells(polygons)
        params = []

        for cell in cells:
            param = {
                "SERVICE": "WCS",
                "VERSION": "2.0.1",
                "REQUEST": "GetCoverage",
                "COVERAGEID": self._coverage,
                "FORMAT": "image/tiff",
                "LAYERS": self._coverage,
                "OUTPUTCRS": "http://www.opengis.net/def/crs/EPSG/0/4326",
                "SUBSETTINGCRS": "http://www.opengis.net/def/crs/EPSG/0/4326",
                "SUBSET": [f"long({cell[0]},{cell[2]})", f"lat({cell[1]},{cell[3]})"],
            }
            url = Url(
                urlunparse(
                    (
                        "https",
                        "gui.world-soils.com",
                        "/mapserver/Europe",
                        urlencode(param),
                    )
                )
            )
            params.append(url)

        return list(zip(cells, params))


class WorldSoils2018Coverage(WorldSoilsCoverage):
    registry_key = "world-soils-soc_0-5cm_mean_europe_2018-2020"

    def __init__(self):
        super().__init__("soc_0-5cm_mean_europe_2018-2020")


class WorldSoils2019Coverage(WorldSoilsCoverage):
    registry_key = "world-soils-soc_0-5cm_mean_europe_2019-2021"

    def __init__(self):
        super().__init__("soc_0-5cm_mean_europe_2019-2021")


class WorldSoils2020Coverage(WorldSoilsCoverage):
    registry_key = "world-soils-soc_0-5cm_mean_europe_2020-2022"

    def __init__(self):
        super().__init__("soc_0-5cm_mean_europe_2020-2022")
