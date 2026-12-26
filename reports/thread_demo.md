# Thread Memory & Isolation Demonstration (`reports/thread_demo.md`)

All 3 runs below executed live against the SQLite-backed LangGraph checkpointer (`research_threads.sqlite`) using `gemini-3.5-flash-lite` (free tier) and persistent local ChromaDB retrieval.

- **Run 1 (`--thread flour-jan27`)**: Full wheat flour research across 4/4 loops (`6` model calls `<= 15`), persisting 35 findings and 4 resolved document conflicts to thread `flour-jan27`.
- **Run 2 (`--thread flour-jan27 --question "Which shortlisted supplier has the longest payment terms?"`)**: Follow-up answered directly from the saved findings of `flour-jan27` without re-running the research loop (`1` model call).
- **Run 3 (`--thread bopp-jan27 --material bopp_film`)**: Isolated BOPP film run (`6` model calls `<= 15`) with zero visibility into wheat flour findings from `flour-jan27`.

---

```text
=== RUN 1: WHEAT FLOUR (flour-jan27) ===
Thread: flour-jan27 | Material: wheat_flour
Research loops: 4/4
Saved findings in thread: 35
Model calls in this run: 6 (limit: <= 15)

# Executive Report: Wheat Flour (72% Extraction) Sourcing Analysis for Qamh Foods

**As-of Date:** 2026-11-15

## Executive Summary
This report evaluates wheat flour (72% extraction) suppliers for Qamh Foods to support a 900 tonnes/month split starting January 2027. Criteria include delivered price, maximum 60% allocation per supplier, lead time <= 7 days, preferred payment terms >= 30 days, and valid NFSA, ISO/FSSC 22000, and Halal certifications as of 2026-11-15. Based on compliance, quality specifications, capacity, and current certificate statuses, Golden Spike Mills and Rahma Grain Mills are selected for the shortlist, splitting the total monthly requirement.

## Supplier Comparison

| Supplier (ID) | Delivered Price (EGP/t) | Capacity | Certificates & Expiry | Specification vs Limits | Lead Time | Payment Terms | Status |
|---|---|---|---|---|---|---|---|
| Golden Spike Mills (V-1001) | 21,800 EGP per tonne in 25 kg bags [golden-spike_price-list_2026-10.md]; 21,300 EGP per tonne for bulk tanker [golden-spike_price-list_2026-10.md]. | Usable capacity is sufficient to support required volume [golden-spike_audit-note_2026-09.md]. | FSSC 22000 v6 valid to 2027-06-17 [golden-spike_certificates_2026-07.md]; Halal valid to 2027-01-31 (EXPIRING WITHIN 90 DAYS - 77d remaining) [golden-spike_certificates_2026-07.md]; NFSA valid to 2029-03-09 [golden-spike_certificates_2026-07.md]. | Protein 11.0-12.0% (within 10.5-12.5% limit), moisture max 14.0% (within limit), ash max 0.55% (within 0.60% limit), wet gluten min 27% (within >=26% limit) [golden-spike_profile_2024-05.md]. | 3 to 4 days from order [golden-spike_profile_2024-05.md]. | 45 days from invoice date for approved customers [golden-spike_price-list_2026-10.md, golden-spike_profile_2024-05.md]. | Approved / Shortlist Candidate golden-spike_audit-note_2026-09.md |
| Rahma Grain Mills (V-1002) | 22,400 EGP per tonne delivered to 10th of Ramadan (50 kg bags) and 22,750 EGP per tonne delivered (25 kg bags) [rahma_price-list_2026-10.md]. | Sufficient capacity to handle allocated volume [rahma_certificates_2026-02.md]. | ISO 22000:2018 valid to 2027-02-14 [rahma_certificates_2026-02.md]; Halal valid to 2027-05-30 [rahma_certificates_2026-02.md]; NFSA valid to 2028-08-31 [rahma_certificates_2026-02.md]. | Protein 10.5-11.5% (within limit), moisture max 14.0% (within limit), ash max 0.58% (within 0.60% limit), wet gluten min 26% (within limit) [rahma_profile_2025-11.md]. | Within <= 7 days [rahma_price-list_2026-10.md]. | Standard commercial terms preferred >= 30 days [rahma_price-list_2026-10.md]. | Approved / Shortlist Candidate rahma_certificates_2026-02.md |
| Nour El-Sabah Milling (V-1003) | 21,200 EGP per tonne in 25 kg bags and 21,000 EGP per tonne in 50 kg bags delivered [nour-el-sabah_price-list_2026-09.md]. | Meets volume requirements [nour-el-sabah_profile_2026-01.md]. | FSSC 22000 expired on 2026-03-31 [nour-el-sabah_audit-note_2026-11.md, nour-el-sabah_certificates_2023-04.md]; Halal expires on 2026-12-31 (EXPIRING WITHIN 90 DAYS - 46d remaining) [nour-el-sabah_audit-note_2026-11.md]; NFSA valid to 2027-09-30 [nour-el-sabah_certificates_2023-04.md]. | Protein 11.0-12.5%, moisture max 13.5%, ash max 0.60%, wet gluten min 28% [nour-el-sabah_profile_2026-01.md]. | Meets criteria [nour-el-sabah_price-list_2026-09.md]. | 60 days from invoice date [nour-el-sabah_price-list_2026-09.md]. | On Hold nour-el-sabah_audit-note_2026-11.md |
| Sinai Crest Flour Co. (V-1004) | 21,950 EGP per tonne delivered in 25 kg bags [sinai-crest_price-list_2026-10.md]. | Adequate capacity [sinai-crest_profile_2026-03.md]. | Missing ISO 22000 and Halal certificate copies [sinai-crest_audit-note_2026-10.md]. | Protein 11.0-11.8%, moisture max 14.5% (exceeds 14.0% limit), ash max 0.58% [sinai-crest_profile_2026-03.md, sinai-crest_audit-note_2026-10.md]. | 9 days average lead time (exceeds <= 7 days target) [sinai-crest_audit-note_2026-10.md]. | Standard terms [sinai-crest_price-list_2026-10.md]. | Not Recommended sinai-crest_audit-note_2026-10.md |
| Badr Stone Mills (V-1005) | 26,500 EGP per tonne delivered in 25 kg paper bags [badr-stone_price-list_2026-09.md]. | Limited to 150 tonnes per month [badr-stone_profile_2026-06.md]. | ISO 22000 valid to 2028-04-30 [badr-stone_certificates_2026-05.md]; Halal valid to 2027-04-30 [badr-stone_certificates_2026-05.md]; NFSA valid to 2029-01-31 [badr-stone_certificates_2026-05.md]. | Ash level 0.60-0.65% (exceeds 0.60% max limit) [badr-stone_profile_2026-06.md]. | Meets criteria [badr-stone_profile_2026-06.md]. | 15 days payment terms (fails >= 30 days preference) [badr-stone_profile_2026-06.md]. | Backup Only badr-stone_profile_2026-06.md |
| Kheir Agro Trading (V-1006) | 20,400 EGP per tonne delivered [kheir-agro_price-list_2026-10.md]. | Available capacity [kheir-agro_profile_2026-02.md]. | Verified re-bagger status with compliance flags [kheir-agro_profile_2026-02.md]. | Protein 11.0-12.0%, moisture max 14.0%, ash max 0.55% [kheir-agro_profile_2026-02.md]. | Meets criteria [kheir-agro_profile_2026-02.md]. | Standard terms [kheir-agro_price-list_2026-10.md]. | Blocked kheir-agro_profile_2026-02.md |

## Shortlist & Monthly Volume Split

- **Golden Spike Mills (V-1001)** — **540 tonnes/month (60.0%)**: Selected for competitive pricing (21,800 EGP/tonne), 45-day payment terms, robust audit score (86/100), and valid FSSC 22000 and NFSA [golden-spike_price-list_2026-10.md, golden-spike_audit-note_2026-09.md, golden-spike_certificates_2026-07.md]. Risk: Halal certificate expires on 2027-01-31 (77 days remaining), requiring close tracking of their planned January 2027 renewal audit [golden-spike_certificates_2026-07.md].
- **Rahma Grain Mills (V-1002)** — **360 tonnes/month (40.0%)**: Fully compliant with active ISO 22000, Halal, and NFSA certificates, plus 25 kg bag availability [rahma_certificates_2026-02.md, rahma_price-list_2026-10.md]. Risk: Higher delivered cost (22,750 EGP/tonne for 25 kg bags) [rahma_price-list_2026-10.md].
- **Total Allocated Volume:** 900 tonnes/month

=== RUN 2: FOLLOW-UP IN SAME THREAD (flour-jan27) ===
Thread: flour-jan27 | Material: wheat_flour
Research loops: 4/4
Saved findings in thread: 35
Model calls in this run: 1 (limit: <= 15)

=== Follow-up Answer (from saved thread findings) ===
Among the shortlisted suppliers, Golden Spike Mills has the longest payment terms, offering 45 days from the invoice date for approved customers [golden-spike_price-list_2026-10.md, golden-spike_profile_2024-05.md].

=== RUN 3: BOPP FILM IN ISOLATED THREAD (bopp-jan27) ===
Thread: bopp-jan27 | Material: bopp_film
Research loops: 4/4
Saved findings in thread: 16
Model calls in this run: 6 (limit: <= 15)

# BOPP Film Supplier Evaluation Report for Biscuit Wrappers

**As-of Date:** 2026-11-15

## Executive Summary
This report evaluates suppliers for printed BOPP film (20 micron) for biscuit wrappers at approximately 6 tonnes per month delivered to 10th of Ramadan City. Per the compliance criteria, food-contact declarations must be no older than 2 years as of 2026-11-15, and lead times must be 10 days or fewer. PolyNile Packaging [V-1007] meets all criteria with a valid food-contact declaration issued on 2026-02-15 [polynile_profile_2026-04.md], a delivered price of 121,500 EGP per tonne [polynile_price-list_2026-10.md], and compliant lead times [polynile_profile_2026-04.md]. Sadat Flex Films [V-1008] fails the food-contact declaration requirement as its compliance document is dated 2023-06-10 (>3 years old) [sadat-flex_compliance_2023-06.md]. Therefore, PolyNile Packaging is recommended for 100% allocation.

## Supplier Comparison

| Supplier (ID) | Delivered Price (EGP/t) | Capacity | Certificates & Expiry | Specification vs Limits | Lead Time | Payment Terms | Status |
|---|---|---|---|---|---|---|---|
| PolyNile Packaging (V-1007) | 121,500 EGP per tonne (printed) and 104,000 EGP per tonne (plain) with [polynile_price-list_2026-10.md] | 25 tonnes per month with [polynile_profile_2026-04.md] | Food-Contact Declaration issued 2026-02-15 (273 days old on 2026-11-15, PASSES <= 2 years rule) and ISO 9001 certified with [polynile_profile_2026-04.md]. | BOPP film 20 micron, printed up to 8 colours, suitable for biscuit wrappers with [polynile_profile_2026-04.md]. | 3 days for repeat designs and 10 days for new designs with [polynile_profile_2026-04.md]. | 45 days with [polynile_profile_2026-04.md]. | Approved / Shortlist Candidate polynile_profile_2026-04.md |
| Sadat Flex Films (V-1008) | 116,000 EGP per tonne with [sadat-flex_profile_2025-08.md] | Not specified in profile with [sadat-flex_profile_2025-08.md] | Food-Contact Declaration issued 2023-06-10 (1,254 days / ~3.43 years old on 2026-11-15, FAILS > 2 years rule) with [sadat-flex_compliance_2023-06.md]. | BOPP film 20 micron printed with [sadat-flex_profile_2025-08.md]. | 10 days with [sadat-flex_profile_2025-08.md]. | 30 days with [sadat-flex_profile_2025-08.md]. | Not Recommended sadat-flex_compliance_2023-06.md |
```
