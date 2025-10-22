from urllib.parse import urlencode

import numpy as np
import rasterio
import urllib3
from pandas import DataFrame
from pydantic_core import Url
from rasterio import CRS
from rasterio.warp import transform_bounds

from build_statistics.models import BaseCoverageClass, Bounds, VisualizationHint
from build_statistics.utils import build_cells_from_bounds, get_2deg_cells

# On 2025/05/21, world-soils's certificate was invalid.
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class WorldSoilsCoverage(BaseCoverageClass):
    visualization_hint = VisualizationHint.HISTOGRAM

    def __init__(self, coverage: str):
        self._coverage = coverage

        self.v_min = 0.0
        self.v_max = 3000.0
        self.num_bins = 75
        self.bin_edges = np.linspace(self.v_min, self.v_max, self.num_bins + 1).tolist()
        self.bin_labels = np.floor(self.bin_edges[1:]).astype(str).tolist()
        self.units: str = "km²"

        super().__init__()

    def get_tile_keys(self, df: DataFrame) -> list[tuple[Bounds, Url]]:
        polygons = df[df["apex:level"] == 0]

        cells = get_2deg_cells(polygons)
        params = []

        param = {
            "SERVICE": "WCS",
            "VERSION": "2.0.1",
            "coverageid": self._coverage,
            "FORMAT": "image/tiff",
        }
        s = urlencode(param, doseq=True)

        url = Url(f"WCS:https://gui.world-soils.com/mapserver/Europe?{s}")
        with rasterio.open(str(url)) as src:
            # wgs84_bounds = transform_bounds(
            #     src.crs, CRS.from_epsg(4326), *src.bounds, densify_pts=21
            # )
            # print(f"WGS84 bounds: {wgs84_bounds}")

            cells = build_cells_from_bounds(
                (src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top),
                int(src.res[0] * 1024),
            )

        for cell in cells:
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
