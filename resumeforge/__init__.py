"""resumeforge — layout-safe text editing for designed .docx resumes.

The point of the package is that changing wording must never move the design:
every edit touches text nodes only, and every result is checked against the
template's measured geometry before it is called done.
"""

from .metrics import Measurer
from .package import Package
from .profile import build as build_profile
from .shapes import Shape, iter_shapes
from .textboxes import TextBox, find_textbox, iter_textboxes, sync_branches
from .verify import run_all as verify_all

__all__ = [
    "Measurer",
    "Package",
    "Shape",
    "TextBox",
    "build_profile",
    "find_textbox",
    "iter_shapes",
    "iter_textboxes",
    "sync_branches",
    "verify_all",
]

__version__ = "0.1.0"
