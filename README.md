# APEX Build Statistics

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-active-success)

Generate **area-weighted statistics from raster coverages for APEX boundary datasets** for use in the **APEX Geospatial Explorer**

`apex-build-statistics` intersects polygon boundaries with raster datasets (such as land cover or soil products) and computes aggregated statistics for each region. Results are exported as **FlatGeobuf (FGB)** datasets with metadata for efficient downstream analysis and visualisation.

---

## Overview

The **APEX Geospatial Explorer** includes functionality to display dataset statistics based on polygon areas, some of which represent hierarchical administrative areas.  This tool prepares statistics files (such as the area of each land-cover class or soil property range per region) by analysing **raster datasets** with vector boundaries prepared using the **APEX-convert-boundaries** scripts.

---
## APEX Geospatial Processing Pipeline

The APEX workflow consists of two complementary repositories:

1. **apex-convert-boundaries**  
   Prepares hierarchical boundary datasets.

2. **apex-build-statistics** (this repo)  
   Generates raster coverage statistics using those prepared boundaries.

Together they form the complete geospatial processing pipeline.

```mermaid
flowchart LR

A[Source Boundary Datasets<br>GAUL / NUTS / Natura2000] 
--> B[apex-convert-boundaries<br>Standardise and enrich boundaries]

B --> C[APEX Boundary Dataset<br>FlatGeobuf + hierarchical metadata]

C --> D[apex-build-statistics<br>Raster summarisation engine]

E[Raster Coverage Datasets<br>WorldCover / WorldSoils / others]
--> D

D --> F[Coverage Statistics Outputs<br>Area-weighted summaries<br>per region and coverage]
```

### Step 1 — Boundary Preparation

`apex-convert-boundaries` converts raw boundary datasets into a standardised format required by the APEX processing pipeline.

Key tasks include:

- geometry cleaning
- CRS standardisation
- hierarchy generation
- attribute normalisation
- area calculation

Outputs include:

- **FlatGeobuf boundary datasets**
- hierarchical metadata fields
- region identifiers required by downstream tools

---

### Step 2 — Raster Coverage Statistics (this repo)

`apex-build-statistics` consumes the prepared boundary datasets and intersects them with raster coverage datasets.

Examples of supported coverages:

- ESA **WorldCover**
- Global **Soil property datasets**
- other environmental raster layers

The tool:

1. identifies raster tiles intersecting each region
2. processes raster blocks efficiently
3. classifies pixel values into bins
4. computes **area-weighted statistics**

---

### Final Outputs

The final products are **FlatGeobuf datasets containing raster statistics per region**, suitable for:

- dashboards
- spatial analysis
- data publication
- API delivery

Example outputs:

```
stats.worldcover.boundaries.epsg4326.level00.fgb
stats.worldcover.boundaries.epsg4326.level01.fgb
stats.worldcover.boundaries.epsg4326.level02.fgb
```

---

### Repository Roles

| Repository | Role |
|---|---|
| **apex-convert-boundaries** | Prepares hierarchical boundary datasets |
| **apex-build-statistics** | Generates raster statistics from coverage datasets |

---

## Features of apex-build-statistics

- Raster–vector intersection using **Rasterio**, **GeoPandas**, and **Shapely**
- Area-weighted raster statistics per polygon
- Support for multiple raster coverages
- Efficient **block-based raster processing**
- Automatic tiling of large raster datasets
- CLI interface with progress reporting
- Hierarchical outputs by **APEX level**
- **FlatGeobuf outputs** optimised for large datasets

---

## Installation

### Requirements

- Python **3.10+**
- GDAL / OGR
- Rasterio
- GeoPandas
- NumPy

### Install from Source

```bash
git clone https://github.com/sparkgeo/apex-build-statistics.git
cd apex-build-statistics
pip install -e .
```

For development dependencies:

```bash
pip install -e ".[dev]"
```

---

## Quick Start

### List Available Raster Coverages

```bash
build-statistics coverages
```

### Process a Boundary Dataset

```bash
build-statistics process boundaries.fgb worldcover
```

Specify an output directory:

```bash
build-statistics process boundaries.fgb worldcover -o output/
```

---

## Input Data

Boundary datasets must contain APEX attributes used by the processing pipeline.  These can be prepared using the scripts in the **APEX-convert-boundaries** repository.  The structure of these datasets comprises:

| Field | Description |
|------|-------------|
| `apex:id` | Unique region identifier |
| `apex:name` | Region name |
| `apex:level` | Hierarchy level |
| `apex:children` | Child region references |
| `apex:total_area` | Polygon area |

Supported formats include any GDAL-compatible vector format:

- FlatGeobuf
- GeoPackage
- Shapefile
- GeoJSON

---

## Output

Results are written as **FlatGeobuf datasets** grouped by hierarchy level.

Example outputs:

```
stats.worldcover.boundaries.epsg4326.level00.fgb
stats.worldcover.boundaries.epsg4326.level01.fgb
stats.worldcover.boundaries.epsg4326.level02.fgb
```

Each output dataset contains:

- Input geometry
- Original APEX attributes
- Statistic columns for each raster bin
- Metadata describing the coverage

These outputs are optimised for downstream visualisation tools and large dataset handling.

---

## Supported Coverages

Current implementations include:

| Coverage | Description |
|--------|-------------|
| `worldcover` | ESA WorldCover land cover dataset |
| `worldsoils` | Global soil property datasets |

Additional coverages can be added easily.

---

## Processing Pipeline

High-level workflow:

```
Boundary polygons
        │
        ▼
Identify intersecting raster tiles
        │
        ▼
Reproject polygons to raster CRS
        │
        ▼
Process raster blocks intersecting polygons
        │
        ▼
Classify pixel values into bins
        │
        ▼
Aggregate statistics by polygon
        │
        ▼
Export results to FlatGeobuf
```

This block-based approach allows efficient processing of very large raster datasets.

---

## Adding a New Coverage

To add a new raster dataset, create a coverage class in:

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

New coverages are automatically registered and available through the CLI.

---

## Repository Structure

```
src/build_statistics/
│
├── cli.py             # CLI entrypoint
├── process.py         # Core processing pipeline
├── models.py          # Coverage definitions and metadata
├── utils.py           # Helper utilities
├── spinner.py         # CLI progress indicators
├── exceptions.py      # Custom error types
└── coverages/
    ├── worldcover.py
    └── worldsoils.py
```

---

## Development

Run formatting and linting:

```bash
pre-commit run --all-files
```

Install development dependencies:

```bash
pip install -e ".[dev]"
```

---

## Contributing

Contributions are welcome.

Typical workflow:

1. Fork the repository
2. Create a feature branch
3. Add tests or documentation
4. Submit a pull request

---

## License

This project is licensed under the terms of the license included in the repository.

---

## Acknowledgements

- APEX geospatial boundary datasets
- ESA WorldCover
- Open-source geospatial Python ecosystem (Rasterio, GeoPandas, GDAL)
