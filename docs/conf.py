"""Sphinx configuration for streamPAMI."""

import ast
from pathlib import Path

project = "streamPAMI"
author = "Rage Uday Kiran"
copyright = "2026, Rage Uday Kiran"

package_init = Path(__file__).resolve().parents[1] / "streamPAMI" / "__init__.py"
tree = ast.parse(package_init.read_text(encoding="utf-8"))
release = next(
    ast.literal_eval(node.value)
    for node in tree.body
    if isinstance(node, ast.Assign)
    for target in node.targets
    if isinstance(target, ast.Name) and target.id == "__version__"
)

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.viewcode",
    "sphinx.ext.napoleon",
    "sphinx.ext.duration",
]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
root_doc = "index"
exclude_patterns = ["_build", "README.md", "Thumbs.db", ".DS_Store"]
html_theme = "sphinx_rtd_theme"
html_title = f"{project} {release}"
html_theme_options = {"navigation_depth": 3}
myst_heading_anchors = 3
autodoc_member_order = "bysource"
# Include public method signatures even when the method has no docstring.
autodoc_default_options = {"undoc-members": True}
