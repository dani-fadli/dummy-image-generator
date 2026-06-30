from .gradient import GradientRenderer
from .blobs import BlobsRenderer
from .lowpoly import LowPolyRenderer
from .waves import WavesRenderer
from .glass import GlassRenderer
from .focal import FocalRenderer

RENDERERS = {
    r.name: r
    for r in (
        GradientRenderer(),
        BlobsRenderer(),
        LowPolyRenderer(),
        WavesRenderer(),
        GlassRenderer(),
        FocalRenderer(),
    )
}
STYLES = list(RENDERERS.keys())
