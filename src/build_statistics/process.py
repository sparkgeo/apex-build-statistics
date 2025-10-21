from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from pyproj import Geod
from rasterio.features import geometry_window, rasterize
from rich.console import Console
from shapely import box

from build_statistics.models import BaseCoverageClass

console = Console(stderr=True)


def process(coverage_key: str, boundary_file: Path, output_path: Path) -> Path:
    coverage: BaseCoverageClass = BaseCoverageClass.REGISTRY[coverage_key]()
    # If bins are uniform, do cheap arithmetic; else use searchsorted.
    uniform = np.allclose(np.diff(coverage.bin_edges), np.diff(coverage.bin_edges)[0])

    gdf = gpd.read_file(boundary_file)

    for name in coverage.bin_labels:
        gdf[name] = 0.0

    gdf["Unknown"] = 0.0
    gdf["total"] = 0.0
    gdf["touched"] = False

    tiles = coverage.get_tile_keys(gdf)
    geod = Geod(ellps="WGS84")

    # Assume all source tiles are in the same CRS and transform the polygons to that.
    with rasterio.open(str(tiles[0][1])) as ds:
        gdf = gdf.to_crs(ds.crs)

    for cell, url in tiles:
        with rasterio.open(str(url)) as ds:
            ds_bbox = box(*ds.bounds)

            intersections = gdf[
                (gdf.geometry.intersects(ds_bbox)) & (gdf["apex:children"] == "")
            ]

            if len(intersections) == 0:
                continue

            clipped_geoms = intersections.geometry.intersection(ds_bbox)
            sub_area_km2 = np.array(
                [
                    0.0 if g.is_empty else abs(geod.geometry_area_perimeter(g)[0]) / 1e6
                    for g in clipped_geoms
                ],
                dtype="float64",
            )

            window = geometry_window(
                ds, clipped_geoms, pad_x=1, pad_y=1, boundless=True
            )
            arr = ds.read(1, window=window, masked=True)
            no_data = coverage.no_data

            if no_data is None and ds.nodata is not None:
                no_data = ds.nodata

            if no_data is not None:
                arr.mask |= arr.data == no_data

            shapes = ((g, i + 1) for i, g in enumerate(clipped_geoms) if not g.is_empty)
            labels = rasterize(
                shapes=shapes,
                out_shape=arr.shape,
                transform=ds.window_transform(window),
                fill=0,
                all_touched=True,
                dtype="int32",
            )

            m = arr.mask | (labels == 0)
            vals = arr.data[~m]

            if len(vals) == 0:
                continue

            lbls = labels[~m]
            # Compute bin index for each pixel
            if uniform:
                width = coverage.bin_edges[1] - coverage.bin_edges[0]
                bins_idx = np.floor(
                    (
                        np.clip(vals, coverage.v_min, coverage.v_max - 1e-12)
                        - coverage.v_min
                    )
                    / width
                ).astype(np.int32)
                bins_idx = np.clip(bins_idx, 0, coverage.num_bins - 1)
            else:
                # Right-closed convention to mirror np.histogram default
                bins_idx = (
                    np.searchsorted(
                        coverage.bin_edges,
                        np.clip(vals, coverage.v_min, coverage.v_max),
                        side="right",
                    )
                    - 1
                )
                bins_idx = np.clip(bins_idx, 0, coverage.num_bins - 1).astype(np.int32)

            # Accumulate counts for every (label, bin) in one pass
            counts = np.zeros(
                (intersections.shape[0] + 1, coverage.num_bins), dtype=np.int64
            )  # +1 for background row 0
            np.add.at(counts, (lbls, bins_idx), 1)
            counts = counts[1:, :]  # drop background row
            pix_counts = counts.sum(axis=1)

            # Area per pixel (km^2) for each polygon within this tile
            with np.errstate(divide="ignore", invalid="ignore"):
                area_per_pix = np.divide(
                    sub_area_km2,
                    pix_counts,
                    out=np.zeros_like(sub_area_km2),
                    where=pix_counts > 0,
                )

            # Scale counts to area-weighted values, then add to DataFrame columns
            scaled = counts * area_per_pix[:, None]

            out = gdf[coverage.bin_labels].to_numpy(dtype="float64", copy=True)
            out[intersections.index, :] += scaled
            gdf[coverage.bin_labels] = out
            gdf.loc[intersections.index, "touched"] = True

    return Path(".")
