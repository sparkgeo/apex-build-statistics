from pathlib import Path

import geopandas as gpd
from rich.console import Console

from build_statistics.models import BaseCoverageClass

console = Console(stderr=True)


def process(coverage_key: str, boundary_file: Path, output_path: Path) -> Path:
    boundary: BaseCoverageClass = BaseCoverageClass.REGISTRY[coverage_key]()

    gdf = gpd.read_file(boundary_file)
    console.print(boundary.get_tile_keys(gdf)[0])

    return Path(".")
