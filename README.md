# APEX Build Statistics

Generate **area-weighted statistics from raster coverages for APEX boundary datasets** for use in the **APEX Geospatial Explorer**

`apex-build-statistics` intersects polygon boundaries with raster datasets (e.g. land cover or soil datasets) and computes aggregated statistics for each region. Results are exported as **FlatGeobuf (FGB)** datasets with metadata suitable for downstream visualisation and analysis.

---

## Features

- Raster–vector intersection using **Rasterio**, **GeoPandas**, and **Shapely**
- Area-weighted raster statistics by polygon
- Support for multiple raster coverages
- Efficient block-based raster processing
- Command-line interface with progress output
- Hierarchical outputs by **APEX level**
- FlatGeobuf outputs optimised for large datasets

---

## Installation

### Requirements

- Python **3.10+**
- GDAL / OGR
- Rasterio
- GeoPandas

### Install from Source

```bash
git clone https://github.com/sparkgeo/apex-build-statistics.git
cd apex-build-statistics
pip install -e .
```

For development:

```bash
pip install -e ".[dev]"
```

---

## Quick Start

List available raster coverages:

```bash
build-statistics coverages
```

Process a boundary dataset:

```bash
build-statistics process boundaries.fgb worldcover
```

Specify an output directory:

```bash
build-statistics process boundaries.fgb worldcover -o output/
```

---

## Input Data

Input boundary datasets must contain APEX attributes:

| Field | Description |
|------|-------------|
| `apex:id` | Unique region identifier |
| `apex:name` | Region name |
| `apex:level` | Hierarchy level |
| `apex:children` | Child region references |
| `apex:total_area` | Polygon area |

Supported formats include any GDAL-supported vector format, for example:

- FlatGeobuf
- GeoPackage
- Shapefile
- GeoJSON

---

## Output

Results are written as **FlatGeobuf datasets**, grouped by hierarchy level.

Example outputs:

```
stats.worldcover.boundaries.epsg4326.level00.fgb
stats.worldcover.boundaries.epsg4326.level01.fgb
stats.worldcover.boundaries.epsg4326.level02.fgb
```

Each output dataset contains:

- input geometry
- original APEX attributes
- statistics columns for each raster bin
- coverage metadata

FGB files can then be configured as statistics layers in the Geospatial Explorer using the Configuration Builder tool.

---

## Supported Coverages

Current implementations include:

| Coverage | Description |
|--------|-------------|
| `worldcover` | ESA WorldCover land cover dataset |
| `worldsoils` | Global soil property datasets |

Additional coverages can be added easily.

---

## Adding a New Coverage

Create a new class in:

```
src/build_statistics/coverages/
```

Example:

```python
from build_statistics.models import BaseCoverageClass

class ExampleCoverage(BaseCoverageClass):
    registry_key = "example"

    urls = [...]
    units = "example_units"

    bin_edges = [0, 10, 20, 30]
    bin_labels = ["0-10", "10-20", "20-30"]

    bounds = (-180, -90, 180, 90)

    def get_tile_keys(self, df):
        ...
```

New coverages are automatically registered and available via the CLI.

---

## Processing Pipeline

High-level workflow:

1. Load boundary polygons
2. Identify intersecting raster tiles
3. Reproject polygons to raster CRS
4. Process raster blocks intersecting geometries
5. Classify pixel values into bins
6. Aggregate statistics by polygon
7. Export results to FlatGeobuf

---

## Development

Run formatting and checks:

```bash
pre-commit run --all-files
```

Install development dependencies:

```bash
pip install -e ".[dev]"
```

---

## License

This project is licensed under the terms of the license included in the repository.
