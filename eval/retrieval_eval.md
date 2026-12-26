# Retrieval Evaluation Report

## Summary Totals (`k = 4`, `chunk_size = 600`, `chunk_overlap = 100`)
- **Questions evaluated:** 10
- **Hits (`>= 1` expected source in top 4):** **10 / 10** (target: `>= 8 / 10`)
- **Mean recall across expected sources:** **0.950**
- **Indexed chunks:** 99

## Parameter Experiment: Chunk Size & Overlap Comparison (`k = 4`)

| Configuration | Total Chunks | Hits (/10) | Mean Recall |
|---|---:|---:|---:|
| Baseline (`chunk_size=300`, `overlap=40`) | 99 | 10 | 0.900 |
| Tuned (`chunk_size=600`, `overlap=100`) | 99 | 10 | 0.950 |

Small `300`-character chunks fractured short markdown tables and separated supplier pricing/spec rows from their governing headings. Raising `chunk_size` to `600` with `100`-character overlap keeps full table blocks intact inside single chunks and boosts retrieval accuracy.

## Weakest / Explained Question
- **Question `Q04`:** Does Kheir Agro Trading run its own flour mill?
- **Expected sources:** `kheir-agro_audit-note_2026-08.md;kheir-agro_profile_2026-02.md`
- **Tuned top-4 retrieved:** `kheir-agro_profile_2026-02.md;kheir-agro_price-list_2026-10.md;kheir-agro_price-list_2026-10.md;kheir-agro_profile_2026-02.md` (recall = `0.5`)
- **Baseline top-4 retrieved:** `kheir-agro_profile_2026-02.md;kheir-agro_price-list_2026-10.md` (recall = `0.5`)
- **Explanation:** Multi-source conflict questions (`expected_sources` containing 2 files from different dates/categories) share top-4 slots with high-similarity chunks from neighboring supplier docs (especially when multiple price lists or profiles appear for the same supplier), so finding both expected files within `k = 4` is harder than hitting at least one authoritative file.

## Per-Question Results (Tuned Configuration)

| ID | Material | Hit | Recall | Expected | Top-4 Retrieved |
|---|---|---:|---:|---|---|
| Q01 | wheat_flour | 1 | 1.00 | `golden-spike_audit-note_2026-09.md` | `golden-spike_audit-note_2026-09.md;golden-spike_profile_2024-05.md;golden-spike_audit-note_2026-09.md;golden-spike_audit-note_2026-09.md` |
| Q02 | wheat_flour | 1 | 1.00 | `nour-el-sabah_certificates_2023-04.md;nour-el-sabah_audit-note_2026-11.md` | `nour-el-sabah_audit-note_2026-11.md;nour-el-sabah_profile_2026-01.md;nour-el-sabah_certificates_2023-04.md;nour-el-sabah_audit-note_2026-11.md` |
| Q03 | wheat_flour | 1 | 1.00 | `rahma_price-list_2026-10.md` | `rahma_price-list_2026-10.md;rahma_price-list_2025-01.md;rahma_profile_2025-11.md;rahma_profile_2025-11.md` |
| Q04 | wheat_flour | 1 | 0.50 | `kheir-agro_audit-note_2026-08.md;kheir-agro_profile_2026-02.md` | `kheir-agro_profile_2026-02.md;kheir-agro_price-list_2026-10.md;kheir-agro_price-list_2026-10.md;kheir-agro_profile_2026-02.md` |
| Q05 | wheat_flour | 1 | 1.00 | `sinai-crest_audit-note_2026-10.md` | `sinai-crest_audit-note_2026-10.md;sinai-crest_profile_2026-03.md;sinai-crest_audit-note_2026-10.md;rahma_profile_2025-11.md` |
| Q06 | wheat_flour | 1 | 1.00 | `rahma_price-list_2026-10.md;rahma_profile_2025-11.md` | `rahma_profile_2025-11.md;rahma_price-list_2026-10.md;rahma_price-list_2026-10.md;rahma_price-list_2025-01.md` |
| Q07 | wheat_flour | 1 | 1.00 | `badr-stone_price-list_2026-09.md` | `badr-stone_price-list_2026-09.md;badr-stone_profile_2026-06.md;badr-stone_price-list_2026-09.md;badr-stone_profile_2026-06.md` |
| Q08 | wheat_flour | 1 | 1.00 | `badr-stone_profile_2026-06.md` | `badr-stone_profile_2026-06.md;badr-stone_price-list_2026-09.md;badr-stone_profile_2026-06.md;badr-stone_price-list_2026-09.md` |
| Q09 | wheat_flour | 1 | 1.00 | `golden-spike_certificates_2026-07.md` | `golden-spike_certificates_2026-07.md;nour-el-sabah_audit-note_2026-11.md;golden-spike_certificates_2026-07.md;golden-spike_audit-note_2026-09.md` |
| Q10 | bopp_film | 1 | 1.00 | `sadat-flex_compliance_2023-06.md` | `sadat-flex_profile_2025-08.md;sadat-flex_compliance_2023-06.md;sadat-flex_compliance_2023-06.md;sadat-flex_profile_2025-08.md` |
