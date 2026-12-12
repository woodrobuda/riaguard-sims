# Copyright 2026 Roy Woods

# Third-party material

## Charts in the HTML explorer

The explorer does not use a third-party JavaScript chart library. Zoom, pan, hover, and the factor lines are first-party script in `src/riaguard_sims/explorer.js`, written into the one HTML file. The page does not request a script, a font, an image, or a stylesheet from the network.

## PNG and SVG files

The static chart files are drawn with Matplotlib, which is installed with riaguard.

- Project: Matplotlib
- License: Matplotlib license, a BSD-style license (https://matplotlib.org/stable/users/project/license.html)
- Use here: `src/riaguard_sims/charts.py` writes PNG and SVG files. Those files are embedded in the repository as images. The HTML explorer does not load Matplotlib.

## Compression

The HTML file embeds its data as gzip, which the browser's built-in `DecompressionStream` reads. That API is part of the browser. It is not a downloaded library.

## riaguard

The analysis engine is riaguard, pinned in `src/riaguard_sims/pin.py`. This repository does not vendor riaguard's source. Its license is Apache-2.0 and lives in that project, not here. This repository has no license file of its own.
