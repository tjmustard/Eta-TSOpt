# Transition1x: licence evidence (release-0.5.0, slice 05, F20)

Eta-TSOpt mines **statistics and provenance only** from Transition1x (median, IQR, rule bounds,
a Theil-Sen slope, one `mined` record per key). No coordinate, energy list or per-reaction value
is written to the shipped table (F12). The data file is kept outside the repository.

Each quotation below is read from a capture in `~/.hacf/ts-hacf/sources/v0.5.0/` (outside the
repository). The sha256 is the one in that folder's `CAPTURE.md`, and was re-hashed on 2026-12-07.
All three were retrieved on 2026-12-06.

## 1. The data: MIT (DataCite)

- **Record:** DOI `10.6084/m9.figshare.19614657.v4`, "Transition1x", creator Schreiner, Mathias.
- **URL:** <https://api.datacite.org/dois/10.6084/m9.figshare.19614657.v4>
- **Capture:** `datacite_t1x_v4.json`, sha256
  `b6c6cd790133a0e2e028a3a48a96a5a49de89b3b6c738e36fb3b7cc06c81c313`.
- **The `rightsList`:**

  ```json
  [{"rights": "MIT License", "rightsUri": "https://opensource.org/licenses/MIT",
    "schemeUri": "https://spdx.org/licenses/", "rightsIdentifier": "mit",
    "rightsIdentifierScheme": "SPDX"}]
  ```

## 2. Figshare's own licence field is empty

- **URL:** <https://api.figshare.com/v2/articles/19614657/versions/4>
- **Capture:** `figshare_t1x_v4.json`, sha256
  `dcae04f0505c7a4440ea6725c1fa36cad844248fdc9558d9a75397491587250d`.
- **The field:** `"license": {"value": null, "name": null, "url": null}`. The file is
  `Transition1x.h5`, 6623929000 bytes, `computed_md5` `faab0413cf6b042b6d50e6272dea9a8c`.
- **Reading:** Figshare states no licence of its own; the MIT statement is DataCite's.

## 3. The paper: CC BY 4.0

- **Paper:** Schreiner, M., et al., *Scientific Data* (2022), DOI `10.1038/s41597-022-01870-w`.
- **URL:** <https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9789978/fullTextXML>
- **Capture:** `schreiner2022_PMC9789978.xml`, sha256
  `61e47f77f8ab0dc27d5653ababc1e3a17f00b0cbb66af42db006f0434fd63b51`.
- **The licence sentence** (the article's `license` block): "This article is licensed under a
  Creative Commons Attribution 4.0 International License, which permits use, sharing, adaptation,
  distribution and reproduction in any medium or format, as long as you give appropriate credit to
  the original author(s) and the source, provide a link to the Creative Commons license, and
  indicate if changes were made."
- **What follows:** the shipped table credits Schreiner et al. (TJ's Q1-A) with the paper and
  dataset DOIs, in every `mined` record and on the verdict page.

## 4. The loader repository: no licence

- **Where the paper points:** <https://gitlab.com/matschreiner/Transition1x> ("download scripts and
  data loaders", Data Records and Usage Notes of the paper above).
- **URL:** <https://gitlab.com/api/v4/projects/matschreiner%2FTransition1x?license=true>,
  retrieved 2026-12-07.
- **Capture:** `t1x_loader_project_api.json`, sha256
  `cfd09efc6da1b3feee36f79f5fbbb210830efe16f822482c65b9223e55503a9a`.
- **The finding:** the project record carries `"license_url": null` and `"license": null`, so
  GitLab detects no licence for the repository.
- **What matters here:** the loader code is **not used and not copied**, and it was not fetched
  or read. The data file came from the Figshare download URL
  (`https://ndownloader.figshare.com/files/36035789`) and is read with `h5py` by
  `eta_tsopt.library.miner`, which is written from the paper's published layout. Only the
  repository's README text was captured (for the energy unit, see the run record), never its code.
