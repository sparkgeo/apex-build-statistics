import geopandas as gpd
from pandas import DataFrame
from pydantic_core import Url

from build_statistics.models import BaseCoverageClass, VisualizationHint, bounds


class WorldCoverCoverage(BaseCoverageClass):
    visualization_hint = VisualizationHint.CATEGORISED
    LAND_COVER_CLASSES = {
        10: "Tree cover",
        20: "Shrubland",
        30: "Grassland",
        40: "Cropland",
        50: "Built-up",
        60: "Bare / sparse vegetation",
        70: "Snow and ice",
        80: "Permanent water bodies",
        90: "Herbaceous wetland",
        95: "Mangroves",
        100: "Moss and lichen",
    }

    def __init__(self, coverage: str, prefix: str):
        super().__init__()
        self._coverage = coverage
        self._prefix = prefix

        self.v_min = 10.0
        self.v_max = 101.0
        self.bin_edges = list(self.LAND_COVER_CLASSES.keys())
        self.bin_edges.append(101)
        self.bin_labels = list(self.LAND_COVER_CLASSES.values())
        self.units: str = "km²"
        self.num_bins = len(self.bin_labels)

    def get_tile_keys(self, df: DataFrame) -> list[tuple[bounds, Url]]:
        polygons = df[df["apex:level"] == 0]

        tile_index_df = gpd.read_file(
            "https://esa-worldcover.s3.eu-central-1.amazonaws.com/esa_worldcover_grid.fgb",
            engine="pyogrio",
        )
        intersected_tiles = gpd.sjoin(tile_index_df, polygons, how="inner")
        unique_tiles = intersected_tiles.drop_duplicates(subset="ll_tile").copy()

        tile_names = unique_tiles["ll_tile"].tolist()
        tile_urls = [
            Url(f"s3://esa-worldcover/{self._prefix}{tile_name.strip()}_Map.tif")
            for tile_name in tile_names
        ]

        cells = [tuple(row) for row in unique_tiles.bounds.to_numpy().tolist()]

        return list(zip(cells, tile_urls))  # noqa


class WorldCover2020Coverage(WorldCoverCoverage):
    registry_key = "esa_worldcover_2020"

    def __init__(self):
        super().__init__(
            "esa_worldcover_2020", "v100/2020/map/ESA_WorldCover_10m_2020_v100_"
        )


class WorldCover2021Coverage(WorldCoverCoverage):
    registry_key = "esa_worldcover_2021"

    def __init__(self):
        super().__init__(
            "esa_worldcover_2021", "v200/2021/map/ESA_WorldCover_10m_2021_v200_"
        )
