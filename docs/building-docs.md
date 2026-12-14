# Building the documentation

Sphinx builds the streamPAMI site from the Markdown guides and reStructuredText
reference pages. MyST handles Markdown links and headings. The API reference
uses autodoc to import the installed miners and viewcode to link to their source.

## Build locally

Activate your virtual environment and run these commands from the repository root.

```shell
python -m pip install -r docs/requirements.txt
python -m pip install -e .
python -m sphinx -b html -W --keep-going docs docs/_build/html
```

Open `docs/_build/html/index.html` in a browser. The `-W` option makes warnings
fail the build. With `--keep-going`, Sphinx reports all warnings in one run.

When adding a guide, include it in a toctree in `docs/index.rst`. Use relative
`.md` links between guides and absolute GitHub URLs for files outside `docs/`.

## Read the Docs

The repository's `.readthedocs.yaml` selects Ubuntu 24.04 and Python 3.13.
Read the Docs installs the pinned documentation dependencies and streamPAMI,
then builds the site using `docs/conf.py`. The GitHub Actions `docs` job also
checks the build on pushes and pull requests.

Open **Builds** in the `streampami` Read the Docs project to review the log or
start a build of **latest**. With the repository webhook enabled, pushes
trigger builds automatically. For configuration options, see the
[Read the Docs v2 reference](https://docs.readthedocs.com/platform/stable/config-file/v2.html).
