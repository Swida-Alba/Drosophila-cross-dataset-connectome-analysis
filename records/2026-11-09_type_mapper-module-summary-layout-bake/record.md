# Module summary layout bake  (2026-11-09)

**Request.** Use the node layout saved in `/Users/apple/Downloads/module-layout-3-bak.json` for `data/clock-paths-32types/module-summary/figures/allACh_all_modules_summary.html`.

**Done.** Replaced the page's `BAKED_LAYOUT` with the file's 43 positions (ids set-equal to the page's 43 nodes; positions-only, edge data/styles untouched). OUT::FB now sits in the right-hand output column. Verified by headless render.

**Source sha256** `fed02e828e727993c47a60c7d52eec6ad74aeceb086a6ba792b22d0ae8412a6b`. Note: the lane's `module-summary-layout-bak.json` still holds the previous arrangement, so a `206` re-run would revert to it; copy the source over that file to make the new arrangement reproducible.

**Provenance.** DROCAT `f5afdd4e01497fdf37721fd811ede4a8a48c7cf3`, dirty=False.
