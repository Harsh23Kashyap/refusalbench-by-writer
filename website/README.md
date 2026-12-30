# website

A static Vite site that shows the study: the four writers' versions of one item side by side, the generator contrast and the per-stratum results. Every number on the page comes from claims.json through build/project_data.py.

From this folder: `npm ci`, `npm run build` (writes dist/), `npm run check` (projection and claims check), `npm run preview` (binds 127.0.0.1). SITE_BASE sets the base path (default `/`); SITE_URL sets the canonical and share-card address (default the proposed https://refusalbench-by-writer.pages.dev/). The page is noindex.

public/kit/ holds verbatim tasteskill 2.5.1 files (MIT, listed in deployment/THIRD_PARTY_FILES.txt). Design records: UI-SPEC.md, TASTE_REVIEW.md, UNSLOP_REVIEW.md.

To build on another machine, set `REFUSALBENCH_DATASET` to the local copy of the pinned dataset for both commands:

```sh
REFUSALBENCH_DATASET=/absolute/path/refusalbench-nq.jsonl npm run build
REFUSALBENCH_DATASET=/absolute/path/refusalbench-nq.jsonl npm run check
```

The site builder still checks that file against the original validation hashes. This override only relocates the dataset for the website; the sealed research loader and scientific runners retain their original paths. The site emits no sitemap and remains noindex.

## Public viewer build

See [PUBLIC_BUILD.md](PUBLIC_BUILD.md) for the saved-viewer build and the separate research regeneration commands.
