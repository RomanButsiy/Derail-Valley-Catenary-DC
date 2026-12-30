# External scenery

Catenary DC 0.3.3 includes all 57 layouts in the core bundle, including CW–OWC and IMW–FF. Leave this directory free of JSON files for the release network. Back up older `scenery_*.json` files outside the installed mod. This includes files from previous reviews and station tests.

## Side conductor rails

Use Ctrl+F10 → Derail Valley Catenary DC to change the 1,100 V rails. The station switches also apply to overrides named `scenery_SM.json`, `scenery_IME.json`, `scenery_MF-Industrial.json` and `scenery_GF.json`. Matching ignores case. Only the master switch affects rails in files with other names. Reload the world after changing settings.

## For scenery authors

A `scenery_*.json` file with a matching basename replaces the bundled layout. Matching ignores case. A new basename adds a layout if the profile permits it. Avoid duplicate names that differ only in case. The core rejects unknown JSON `$type` classes and undefined or duplicate substations.

Before reusing local edits, check their base revision and power assignments against the current network. FF1500 was retired in 0.3.2. The former FF district now uses GF1500. The former J section uses HB1500.
