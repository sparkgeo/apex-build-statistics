import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from geopandas import GeoDataFrame
from osgeo import ogr
from pydantic_core import Url
from pyproj import Geod
from rasterio import DatasetReader, windows
from rasterio.features import geometry_window, rasterize
from rich.console import Console
from rich.progress import MofNCompleteColumn, Progress, TimeElapsedColumn
from shapely import box

from build_statistics.models import BaseCoverageClass, Bounds, MetadataOut
from build_statistics.spinner import background_spinner

console = Console(stderr=True)


def process(coverage_key: str, boundary_file: Path, output_path: Path) -> Path:
    coverage: BaseCoverageClass = BaseCoverageClass.REGISTRY[coverage_key]()

    with background_spinner(text="Reading boundary dataset"):
        boundary_df = gpd.read_file(boundary_file)

    for name in coverage.bin_labels:
        boundary_df[name] = 0.0

    boundary_df["Unknown"] = boundary_df["apex:total_area"]
    boundary_df["touched"] = False

    with background_spinner(text="Generating tiles"):
        tiles = coverage.get_tile_keys(boundary_df)

    # Assume all source tiles are in the same CRS and transform the polygons to that.
    with background_spinner(text="Reprojecting boundary dataset"):
        with rasterio.open(str(tiles[0][1])) as raster_tile:
            boundary_df = boundary_df.to_crs(raster_tile.crs)

    # An attempt to remove polygons from the boundary dataset that are not
    # intersected by the tile. This will affect the total area column though,
    # and I think it should be left to the front end to deal with.
    # parts = boundary_df[["geometry"]].explode(index_parts=True)
    # p = box(*coverage.bounds)
    # keep_idx = parts.sindex.query(p, predicate="intersects")
    # parts = parts.iloc[keep_idx]
    # glued = parts.dissolve(level=0, sort=False)[["geometry"]]
    # out = boundary_df.drop(columns="geometry").join(glued, how="inner")
    # boundary_df = gpd.GeoDataFrame(out.sort_index(), geometry="geometry", crs=boundary_df.crs)

    with Progress(
        *Progress.get_default_columns(),
        TimeElapsedColumn(),
        MofNCompleteColumn(),
        console=console,
    ) as progress:
        tile_task = progress.add_task("Processing tiles", total=len(tiles))

        for cell, url in tiles:
            _process_tile(cell, url, boundary_df, coverage)
            progress.update(tile_task, advance=1)

    with background_spinner(text="Cleaning up"):
        boundary_df = boundary_df[boundary_df["touched"]]
        boundary_df["Unknown"] = boundary_df["Unknown"].clip(lower=0.0)
        boundary_df.drop(columns=["touched"], axis=1, inplace=True)

    file_name = output_path / Path(
        ".".join(["stats", coverage_key, boundary_file.stem])
    )

    with background_spinner(text="Writing dataset"):
        _output(boundary_df, coverage, file_name)

    return file_name


def _process_tile(
    cell: Bounds, url: Url, boundary_df: GeoDataFrame, coverage: BaseCoverageClass
):
    with rasterio.open(str(url)) as raster_tile:
        ds_bbox = box(*cell)

        intersections = boundary_df[
            (boundary_df.geometry.intersects(ds_bbox))
            & (boundary_df["apex:children"] == "")
        ]

        if len(intersections) == 0:
            return

        geom_window = geometry_window(
            raster_tile, intersections.geometry, pad_x=1, pad_y=1
        )

        with Progress(
            *Progress.get_default_columns(),
            MofNCompleteColumn(),
            console=console,
            transient=True,
        ) as sub_progress:
            # Rasterio treats WCS-based sources as one big image, so we need to filter the blocks
            # against the geometry.
            blocks = [
                block_window[1]
                for block_window in raster_tile.block_windows(1)
                if windows.intersect([block_window[1], geom_window])
            ]
            sub_task = sub_progress.add_task("Processing subtile", total=len(blocks))

            for block in blocks:
                sub_progress.update(sub_task, advance=1)

                window = block.intersection(geom_window)
                _accumulate(
                    boundary_df,
                    intersections,
                    raster_tile,
                    window,
                    coverage,
                )


def _accumulate(
    boundary_df: GeoDataFrame,
    intersections_df: GeoDataFrame,
    raster_tile: DatasetReader,
    tile_window: windows.Window,
    coverage: BaseCoverageClass,
):
    geod = Geod(raster_tile.crs.to_proj4())

    bounds = windows.bounds(tile_window, raster_tile.transform)
    ds_bbox = box(*bounds)  # noqa - The signature of windows.bounds is incorrect in v1.4.3
    clipped_geoms = intersections_df.geometry.intersection(ds_bbox)

    if raster_tile.crs.is_geographic:
        sub_area_km2 = np.array(
            [
                0.0 if g.is_empty else abs(geod.geometry_area_perimeter(g)[0]) / 1e6
                for g in clipped_geoms
            ],
            dtype="float64",
        )
    else:
        try:
            to_m = raster_tile.crs.axis_info[0].unit_conversion_factor or 1.0
        except AttributeError:
            to_m = 1.0

        sub_area_km2 = np.array(
            [
                0.0 if g.is_empty else abs(g.area) * (to_m**2) / 1e6
                for g in clipped_geoms
            ],
            dtype="float64",
        )

    arr = raster_tile.read(1, window=tile_window, masked=True)

    if raster_tile.nodata is None and coverage.no_data is not None:
        arr.mask |= arr.data == coverage.no_data

    shapes = ((g, i + 1) for i, g in enumerate(clipped_geoms) if not g.is_empty)
    labels = rasterize(
        shapes=shapes,
        out_shape=arr.shape,
        transform=raster_tile.window_transform(tile_window),
        fill=0,
        all_touched=True,
        dtype="uint16",
    )

    m = arr.mask | (labels == 0)
    vals = arr.data[~m]

    if len(vals) == 0:
        return

    lbls = labels[~m]
    # Compute bin index for each pixel
    if coverage.is_uniform:
        width = coverage.bin_edges[1] - coverage.bin_edges[0]
        bins_idx = np.floor(
            (np.clip(vals, coverage.v_min, coverage.v_max - 1e-12) - coverage.v_min)
            / width
        ).astype(np.uint16)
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
        bins_idx = np.clip(bins_idx, 0, coverage.num_bins - 1).astype(np.uint16)

    # Accumulate counts for every (label, bin) in one pass
    counts = np.zeros(
        (intersections_df.shape[0] + 1, coverage.num_bins), dtype=np.int64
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

    out = boundary_df[coverage.bin_labels].to_numpy(dtype="float64", copy=True)
    out[intersections_df.index, :] += scaled
    boundary_df[coverage.bin_labels] = out
    boundary_df.loc[intersections_df.index, "touched"] = True
    boundary_df.loc[intersections_df.index, "Unknown"] -= sub_area_km2


def _output(
    df: GeoDataFrame, coverage: BaseCoverageClass, file_name: Path
) -> list[Path]:
    output_file_names = []

    max_level = int(df["apex:level"].max() + 1)

    for i in range(max_level):
        level = df[df["apex:level"] == i]

        # Generate spatial index.
        if not level.has_sindex:
            _ = level.sindex

        level_file_name = file_name.with_suffix(
            f".{''.join(df.crs.to_authority()).lower()}.level{i:02}.fgb"
        )
        level.to_file(level_file_name)
        _write_metadata(df, coverage, level_file_name)

        output_file_names.append(level_file_name)

    return output_file_names


def _write_metadata(df: GeoDataFrame, coverage: BaseCoverageClass, file_path: Path):
    attribute_column_indices = []

    src_ds = ogr.Open(file_path)
    src_layer = src_ds.GetLayer()
    defn = src_layer.GetLayerDefn()

    for column in coverage.bin_labels:
        column_index = defn.GetFieldIndex(column)
        attribute_column_indices.append(column_index)

    metadata_out = MetadataOut(
        identifierKey="apex:id",
        nameKey="apex:name",
        levelKey="apex:level",
        attributeKeys=attribute_column_indices,
        childrenKey="apex:children",
        units=coverage.units,
        visualizationHint=coverage.visualization_hint,
    )

    # Overwrite the input file.
    driver = ogr.GetDriverByName("FlatGeobuf")
    dst_ds = driver.CreateDataSource(file_path)
    dst_ds.CopyLayer(src_layer, src_layer.GetName())

    # We serialize the metadata to a string to take advantage of Pydantic's field serializer,
    # then load it back up as a regular Python object so OGR can set the metadata.
    dst_ds.SetMetadata(json.loads(metadata_out.model_dump_json()))

    dst_ds = None
    src_ds = None
