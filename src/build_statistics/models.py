from enum import Enum

import numpy as np
from pandas import DataFrame
from pydantic import BaseModel, Field, field_serializer
from pydantic_core import Url

type Bounds = tuple[float, float, float, float]


class VisualizationHint(str, Enum):
    UNKNOWN = "unknown"
    CATEGORISED = "categorised"
    CONTINUOUS = "continuous"
    HISTOGRAM = "histogram"


class MetadataOut(BaseModel):
    identifierKey: str
    nameKey: str
    levelKey: str
    childrenKey: str
    attributeKeys: list[int]
    units: str
    visualizationHint: str

    # FGB metadata fields can only be strings.
    @field_serializer("attributeKeys")
    def serialize_attribute_keys(self, keys, _):
        return ",".join([str(v) for v in keys])


class CoverageRegistryBase(type):
    REGISTRY = {}

    def __new__(cls, name, bases, attrs):
        # instantiate a new type corresponding to the type of class being defined
        # this is currently RegisterBase but in child classes will be the child class
        new_cls = type.__new__(cls, name, bases, attrs)

        # Ignore the Boundary base class.
        if (
            hasattr(new_cls, "registry_key")
            and getattr(new_cls, "registry_key") is not None
        ):
            key = getattr(new_cls, "registry_key")
            cls.REGISTRY[key] = new_cls

        return new_cls

    @classmethod
    def get_registry(cls):
        return dict(cls.REGISTRY)


class BaseCoverageClass(metaclass=CoverageRegistryBase):
    urls: list[Url]
    registry_key: str = None
    visualization_hint: VisualizationHint = VisualizationHint.UNKNOWN
    no_data: float = None
    units: str = None
    bin_edges: list[float] = None
    bin_labels: list[str] = None
    num_bins: int = None
    v_min: float = None
    v_max: float = None
    is_uniform: bool = False
    bounds: Bounds = None

    def __init__(self):
        # Are our bins uniform in width? If so it makes calculations quicker.
        self.is_uniform = np.allclose(
            np.diff(self.bin_edges), np.diff(self.bin_edges)[0]
        )

    def get_tile_keys(self, df: DataFrame) -> list:
        raise NotImplementedError


from .coverages import *  # noqa
