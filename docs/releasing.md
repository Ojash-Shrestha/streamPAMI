# Releasing streamPAMI

## 1. Register the trusted publishers

Sign in with your PyPI account and add a pending publisher. [PyPI publishing settings](https://pypi.org/manage/account/publishing/)

| Field | Value |
|---|---|
| PyPI project name | `streamPAMI` |
| GitHub owner | `UdayLab` |
| Repository name | `streamPAMI` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

Sign in to TestPyPI and register a pending publisher with the same values and
the environment name `testpypi`. [TestPyPI publishing settings](https://test.pypi.org/manage/account/publishing/)

## 2. Set up GitHub environments

In `UdayLab/streamPAMI`, open **Settings → Environments** and create `pypi` and
`testpypi`. For `pypi`, enable **Required reviewers** and select your own GitHub
account as the sole reviewer. Leave **Prevent self-review** off so you can
approve a release you created. Turn off **Allow administrators to bypass
configured protection rules** and save the settings. [GitHub environment settings guide](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)

## 3. Run a TestPyPI dry run

Once the workflow is on `main`, go to **Actions → Release → Run workflow** and
select `main`. When the run succeeds, create and activate a fresh virtual
environment. Install the dry run build from TestPyPI, using PyPI for dependencies.

```shell
pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ streamPAMI
```

Check that `pip show streamPAMI` lists the version you built. Open Python in the
same environment and run a small DSTree query.

```python
from streamPAMI.frequentPattern.basic.DSTree import DSTree

miner = DSTree(None, minSup=0.5, windowSize=1, batchSize=2)
miner.processBatch([["a", "b"], ["a"]])
assert miner.queryPatterns() == {("a",): 2, ("b",): 1, ("a", "b"): 1}
```

## 4. Publish to PyPI

Update `__version__` in [streamPAMI/__init__.py](https://github.com/UdayLab/streamPAMI/blob/main/streamPAMI/__init__.py) and
the release entry in [CHANGELOG.md](https://github.com/UdayLab/streamPAMI/blob/main/CHANGELOG.md), then merge the changes to
`main`. Create and publish a GitHub release targeting that commit. Its tag must
match `__version__` exactly, for example `2026.11.11.1`.

Open the **Release** workflow run after the build passes. Select **Review
deployments**, choose `pypi` and click **Approve and deploy**. [GitHub deployment review guide](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments)

## 5. Correct a published release

PyPI rejects re-uploads of a published distribution, even after deletion. To
fix a release, increment the final number in `YYYY.M.D.N`, for example from
`2026.11.11.1` to `2026.11.11.2`, and repeat the release steps with the new version.
