# Facts — every number on screen or in the VO, with its source

## From the challenge brief (challenge description/AI 4 Good Hackathon 27.-28.06.2026_MfM.pdf, Menschen für Menschen)
- Ethiopia "used to have 40% forest coverage (now below 20%)"
- Ethiopia = "Water-tower of Africa", clean water supply to "some 250mio+ people"
- Ethiopia = biodiversity hotspot, loss of key species
- "Natural restoration activities are under way, but resources scarce and need to be targeted"
- Challenge: prioritise areas by biodiversity, carbon storage and (human) livelihood; carbon = "most common currency"; also water holding (soil)

## External, sourced (shown with source on screen) — VERIFIED 2026-12-06 against primary text
- 15M ha: WRI, "Ethiopia Commits to Restore One-Sixth of its Land" (2014): "setting a target to restore 15 million hectares of degraded and deforested land into productivity by 2025" (wri.org/insights/ethiopia-commits-restore-one-sixth-its-land)
- $4.3B/yr, >85% degraded, $1→$4.4: abstract of Gebreselassie, Kirui & Mirzabaev (2016), Economics of Land Degradation and Improvement in Ethiopia, Springer, doi 10.1007/978-3-319-19168-3_14 (via Semantic Scholar API): "The annual cost of land degradation associated with land use and cover change in Ethiopia is estimated to be about $4.3 billion." / "more than 85 % of the land degraded to various degrees" / "a dollar spent to rehabilitate degraded lands returns about 4.4 dollars in Ethiopia"
- Up to $30: FAO newsroom (June 2021) "every 1 USD invested in restoration creates up to USD 30 in economic benefits"; UN News 2021/06/1093272
(older notes below)
- Ethiopia committed to restore 15 million ha of degraded land (AFR100 / Bonn) — World Bank feature 2016; Norway gov. 2023 ("as much as 15 million hectares … by 2030"). (WRI also cites 22M; we use the 15M figure, conservative.)
- Land degradation (land use/cover change) costs Ethiopia ≈ US$4.3 billion per year — Gebreselassie, Kirui & Mirzabaev 2016, "Economics of Land Degradation and Improvement", Springer (ELD), ch.14
- Same study: every $1 spent rehabilitating degraded land returns ≈ $4.4 in Ethiopia
- UNEP/FAO 2021 (#GenerationRestoration): every $1 invested in restoration creates up to $30 in economic benefits

## From the repo
- 15 registered geospatial/public datasets — data/catalog/source_registry.json (Sentinel-2, Landsat, Sentinel-1, ESA WorldCover, GFW/UMD, CHIRPS, SRTM, SoilGrids, WDPA, WorldPop, GHSL, OSM, HDX/OCHA boundaries, Restoration Atlas, CIFOR-ICRAF species atlas)
- 32 candidate screening cells, ~2,500 ha each, 6 regions (SET 8, SWE 8, TIG 4, AMH 4, ORO 4, GAM 4) — models/artifacts/site_predictions.json, docs/mvp_methodology.md
- Dashboard shows 11 admin areas, top score 64 (Anfilo, Kelem Wellega, ORO-003) — live app screenshot
- #2 Gimbo, Kefa (SWE-007) score 62, risk medium, data quality 100, area 2,489 ha — detail page
- Weights: carbon 42.5%, biodiversity 22.5%, water & soil 15%, livelihood 15%, feasibility 5% (+ feasibility gate) — docs/formula.md, slider defaults 43/23/15/15/5
- Moving livelihood to 100 and carbon to 0 re-ranks: Shay Bench (SWE-005) becomes #1 at 83 — captured live
- 42 local research sources, 266 page-cited evidence cards — data/local_knowledge/sources.json, evidence_cards.json
- Evidence card example: "Alemayehu Haile.pdf, page 32", confidence high — SWE-007 detail page
- UI languages: English, Amharic, Afaan Oromoo, Somali, Tigrinya, Sidaamu Afoo — lib/i18n/locales.ts
- Score is deterministic from source layers; the LLM explains and drafts, never changes the score — docs/demo_notes.md, docs/local_knowledge_demo_script.md
- Chat "Chaka assistant — Grounded in the selected area" — dashboard-copy.ts
- Screening only: "Confirm land use, tenure, implementation constraints, and local priorities before committing funding." — detail page

## Labels required
- Investment monitoring tab (data/admin/investments.json) is MOCK → "Example data" if shown
- Basemap: Carto tiles now return "API key required"; blanked at capture (polygons are real)
- Upload page is a local-only mock → not shown as a live feature
