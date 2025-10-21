from urllib.parse import urlencode

import numpy as np
import urllib3
from pandas import DataFrame
from pydantic_core import Url

from build_statistics.models import BaseCoverageClass, VisualizationHint, bounds
from build_statistics.utils import get_2deg_cells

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

    def get_tile_keys(self, df: DataFrame) -> list[tuple[bounds, Url]]:
        polygons = df[df["apex:level"] == 0]

        cells = get_2deg_cells(polygons)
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
            s = urlencode(param, doseq=True)
            url = Url(f"https://gui.world-soils.com/mapserver/Europe?{s}")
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
