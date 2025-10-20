import geopandas as gpd
from pandas import DataFrame
from pydantic_core import Url

from build_statistics.models import BaseCoverageClass, VisualizationHint, bounds


class WorldCoverCoverage(BaseCoverageClass):
    visualization_hint = VisualizationHint.CATEGORISED

    def __init__(self, coverage: str, prefix: str):
        super().__init__()
        self._coverage = coverage
        self._prefix = prefix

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
