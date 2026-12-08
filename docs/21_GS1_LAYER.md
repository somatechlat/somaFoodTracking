# GS1 Layer — Identifiers, EPCIS 2.0 Export, Digital Link (REQ-6/7/8)

**Scope.** The `apps.gs1` Django app: GS1 identification keys (GTIN / GLN / SSCC), an
EPCIS 2.0 + CBV 2.0 JSON-LD export of SFT traceability events, and a GS1 Digital Link
URI resolver pointing consumers at the TrustQR journey.

**Standards used (verified against the ratified documents, not memory).** Every GS1
construct below was checked against the official texts, which were downloaded and
searched during development:

| Standard | Version used | What was taken from it |
|---|---|---|
| GS1 General Specifications | current (check-digit algorithm) | mod-10 check digit, AI 01/00/414 forms |
| EPCIS Standard 2.0 | Ratified, Jun 2022 (`https://ref.gs1.org/standards/epcis/2.0.0`) | event model, JSON/JSON-LD binding, normative JSON Schema |
| Core Business Vocabulary (CBV) 2.0 | Ratified, Jun 2022 (`https://ref.gs1.org/standards/cbv/2.0.0`) | businessStep/disposition vocabularies (§7.1.3/§7.2.3), user-vocabulary identifiers (§8) |
| EPC Tag Data Standard (TDS) 2.3 | (`https://ref.gs1.org/standards/epc/tds`) | LGTIN/SGLN/PGLN URI grammars (§6.3, §6.4.1, §7.18), escaping (Table A-1) |
| GS1 Digital Link URI Syntax | r i1-2-1, 2022-02-08 (`https://ref.gs1.org/standards/digital-link/uri-syntax`) | key-value pair syntax, qualifier ordering |

---

## 1. Identification keys (REQ-6 — `apps.gs1.models`)

All keys are validated with the real GS1 mod-10 check digit (weights 3/1 from the
rightmost data digit; EPC TDS §7.18 restates the General Specifications formula).
A wrong check digit is rejected at the model layer and never stored.

| Model | Key | Form | Validation | SFT links (all nullable) |
|---|---|---|---|---|
| `Gtin` | AI 01 | 14-digit (GTIN-8/12/13/14 accepted, zero-filled to 14) | length + check digit; `company_prefix` (6–12 digits) must be the leading digits of the item reference | `catalog.ProductProfile`, plus `count_ai37` (AI (37) count) and `measure_uom` (UN/ECE Rec 20 code) for count-or-measure quantification |
| `Gln` | AI 414 | 13 digits + extension (AI 254, default `0`) | length + check digit; company prefix checked | `directory.Facility`, `directory.Organization` |
| `Sscc` | AI 00 | 18 digits | length + check digit | M2M `traceability.Lot`; `status` ∈ open / closed / consolidated |

* Uniqueness: `(tenant, gtin)`, `(tenant, gln, extension)`, `(tenant, sscc)`.
* Display/API: Django admin registrations and `GET /api/v1/gs1/identifiers` (Bearer).
* Check-digit vectors in the tests are GS1-published examples (GTIN-13
  `4006381333931`, GTIN-8 `12345670`, GTIN-12 `036000291452`, GTIN-14
  `79521141123453` — the EPC TDS §7.18 worked example, GLN `4012345000009`,
  GLN `9521141123454` — the TDS §6.3.4 example location).

### Modeling notes (honest deviations from a literal reading of the brief)

1. **`catalog.Product` does not exist** in this codebase; the catalog model is
   `catalog.ProductProfile`. The `Gtin.product` FK points there.
2. **AI (37) "count or measure"** is modeled as `count_ai37` (the count of trade
   items) **or** `measure_uom` (a UN/ECE Rec 20 code for the measure), matching AI
   (37)'s real semantics (a count that qualifies an accompanying measure). Either
   may be empty.
3. **GLN/Organization & GLN/Facility** use the real directory models
   (`directory.Facility`, `directory.Organization`).

---

## 2. EPC identifier construction (used by REQ-7)

| Object | EPC URI used | Authority | When |
|---|---|---|---|
| Lot with a registered GTIN | `urn:epc:class:lgtin:{cp}.{itemRefAndInd}.{lot}` | EPC TDS 2.3 §6.4.1 / §7.18 | `Gtin` registered for the lot's product |
| Lot without a GTIN | `https://somafoodtracking.somatech.dev/lots/{lot_ref}` | CBV 2.0 §8.1.4 (HTTP/HTTPS URL form) | fallback |
| Facility (readPoint / bizLocation) | `urn:epc:id:sgln:{cp}.{locRef}.{ext\|0}` | EPC TDS §6.3.4 | `Gln` registered for the facility |
| Organization (bizLocation / source) | `urn:epc:id:pgln:{cp}.{partyRef}` | EPC TDS §6.3.15 | `Gln` registered for the organization |
| Event IDs, transformationID | `https://somafoodtracking.somatech.dev/events/{id}` | CBV §8.8/§8.9 (HTTPS URL form) | always |

**Deliberate deviations from the brief's illustrative URNs (standards-correct):**

* **GTIN + lot is an LGTIN, not a SGTIN.** `urn:epc:id:sgtin:` identifies one
  *serialised* instance (GTIN + serial, TDS §6.3.1). SFT lots carry batch/lot
  numbers and no serials; TDS §7.18 is literally titled "GTIN + batch/lot (LGTIN)".
  SGTINs are therefore **never fabricated** from lot numbers.
* **`urn:epcglobal:userwt:...` does not exist** in EPCIS 2.0, CBV 2.0 or TDS 2.3
  (searched in all three ratified texts). CBV §8.1.3/§8.1.4 define the allowed
  fallbacks; the HTTPS URL form of §8.1.4 is used instead.
* Lot identifiers inside LGTINs are percent-escaped per **EPC TDS Table A-1**
  (e.g. `/` → `%2F`), the table's canonical example.
* Never invented: free-text GTIN strings (e.g. `ProductProfile.gtin`) or `gtin`
  KDEs are **not** turned into EPCs — only validated, check-digit-correct
  `Gtin` rows are.

---

## 3. CTE → CBV 2.0 mapping table (REQ-7, all 20 CTE types)

Every value below is a member of the CBV 2.0 vocabularies as enumerated by the
**normative EPCIS 2.0 JSON Schema** (`bizStep`: 40 values, CBV §7.1.3;
`disposition`: CBV §7.2.3). The JSON binding uses the CBV bare words (e.g.
`"commissioning"`); the JSON-LD context maps them to
`https://ref.gs1.org/cbv/BizStep-*` / `https://ref.gs1.org/cbv/Disp-*`
(owl:sameAs the `urn:epcglobal:cbv:*` forms). Note that **CBV 2.0 contains no
`harvesting` and no `processing` business step** — the brief's illustrative names
do not exist in the vocabulary; the documented choices below are the real ones.

| # | CTE type | EPCIS event | action | bizStep | disposition | EPC rule (quantityList / input+output) | Why (CBV 2.0 semantics) |
|---|---|---|---|---|---|---|---|
| 1 | `planting` | ObjectEvent | ADD | `commissioning` | `active` | output lots (LGTIN or HTTPS URI) | `commissioning` = first use of a class-level identifier; ADD = class quantity created (EPCIS §7.4.2) |
| 2 | `irrigation` | ObjectEvent | OBSERVE | `other` | *(omitted)* | lots of the event (outputs, else inputs) | no agronomy step exists in CBV; `other` is defined as "a business step not identified by any of the values listed in the CBV" |
| 3 | `input_application` | ObjectEvent | OBSERVE | `other` | *(omitted)* | crop lots (the applied input is a KDE, not an EPC object) | as above — honestly `other` |
| 4 | `harvest` | ObjectEvent | ADD | `commissioning` | `active` | output lots | `commissioning` explicitly covers harvesting/picking; ADD = harvested batch created |
| 5 | `product_receiving` | ObjectEvent | OBSERVE | `receiving` | `in_progress` | received lots (outputs preferred) | `receiving` = object being received at a location, counted against the order |
| 6 | `quality_inspection` | ObjectEvent | OBSERVE | `inspecting` | from `quality_status` KDE: `conformant` / `non_conformant`, else omitted | inspected lots | `inspecting` = reviewing objects for physical/documentation defects |
| 7 | `processing` | **TransformationEvent** | *(no action field)* | `creating_class_instance` | `active` | inputQuantityList = input lots, outputQuantityList = output lots | `creating_class_instance` = an increased quantity of a class-level identifier is produced (CBV's own example: a batch produced on a line); EPCIS 2.0 TransformationEvent has **no** `action` (§7.4.5) |
| 8 | `packaging` | ObjectEvent | ADD | `packing` | `active` | output lot | `packing` = putting objects into a larger container |
| 9 | `repack` | **TransformationEvent** | *(none)* | `repackaging` | `active` | inputs → outputs (quantity-conserving) | `repackaging` = packaging configuration changed |
| 10 | `shipment_dispatch` | ObjectEvent | OBSERVE | `shipping` | `in_transit` | dispatched lots + `sourceList` (owning/possessing party of the dispatching org) | `shipping` = overall process of staging_outbound, loading, departing |
| 11 | `transportation` | ObjectEvent | OBSERVE | `transporting` | `in_transit` | lots in transit | `transporting` = moving an object using a vehicle |
| 12 | `transfer_of_custody` | ObjectEvent | OBSERVE | `accepting` | `in_transit` | lots + `sourceList` (`possessing_party`) | `accepting` = "an object changes possession and/or ownership" |
| 13 | `warehouse_receiving` | ObjectEvent | OBSERVE | `receiving` | `in_progress` | received lots | `receiving` = inbound at a warehouse |
| 14 | `delivery_confirmation` | ObjectEvent | OBSERVE | `accepting` | `in_progress` | delivered lots + `sourceList` | `accepting`'s worked example is verifying quantity and acknowledging receipt |
| 15 | `export_prep` | ObjectEvent | OBSERVE | `staging_outbound` | `in_progress` | consignment lots (LGTIN only for registered GTINs) | `staging_outbound` = object awaits pickup/export |
| 16 | `customs_clearance` | ObjectEvent | OBSERVE | `holding` | `in_progress` | consignment lots | `holding` = segregated for further review; CBV's example is literally a container held until Customs clears it |
| 17 | `import_receiving` | ObjectEvent | OBSERVE | `receiving` | `in_progress` | received lots | `receiving` = inbound at import |
| 18 | `reconciliation` | ObjectEvent | OBSERVE | `cycle_counting` | *(omitted)* | counted lots | `cycle_counting` = counting objects to obtain accurate inventory; condition unchanged |
| 19 | `lot_creation` | ObjectEvent | ADD | `creating_class_instance` | `active` | created lot | a new class-level instance/quantity is produced |
| 20 | `retail_sale` | ObjectEvent | OBSERVE | `retail_selling` | `retail_sold` | sold lots | `retail_selling` = point-of-sale transfer of ownership; `retail_sold` = purchased by a customer |
| 21 | `cooling` | ObjectEvent | OBSERVE | `storing` | *(omitted)* | cooled lots (outputs preferred) | no cooling step exists in CBV; `storing` = controlled holding at a location (cold-chain hold, REQ-13); condition unchanged |
| 22 | `agronomic_activity` | ObjectEvent | OBSERVE | `other` | *(omitted)* | lots of the event (outputs, else inputs) | no agronomy step exists in CBV; farm practice records (GLOBALG.A.P./GACP) honestly map to `other` |

Additional rules:

* **Dispositions omitted** when the business condition is unchanged (EPCIS
  §7.3.6.2) — never guessed.
* **`ilmd` is not exported.** EPCIS 2.0 allows `ilmd` on an ObjectEvent only with
  action `ADD` (§7.4.2); a uniform capture of quality/origin KDEs would be
  schema-illegal on the OBSERVE events, so it is left out entirely (documented
  gap, §6 below) rather than half-done.
* **Quantities** come from the `EventLot` link (per-event quantity), falling back
  to the `Lot` row. `uom` uses UN/ECE Rec 20 codes (`KGM`, `GRM`, `TNE`, `LTR`,
  `MLT`, `LBR`, `DOZ`, `C62` for count — `^[A-Z0-9]{2,3}$` per the schema). A unit
  without a certain Rec 20 code is exported **without** `uom` and reported under
  the document's warnings key — never guessed.
* **Unmapped CTE types** (none of the 20 today; reachable if the catalog grows)
  are **skipped and reported** in the document under
  `https://somafoodtracking.somatech.dev/epcis/skippedEvents`, never given an
  invented bizStep. Degradations (unknown UoM, event without lots, transformation
  without sides) are reported under `.../epcis/warnings`. Both keys are full-URI
  keys, which the schema's `propertyNames` admits (`vocab-uri`).

## 4. Document shape (verified against the normative schema)

```json
{
  "@context": ["https://ref.gs1.org/standards/epcis/2.0.0/epcis-context.jsonld"],
  "type": "EPCISDocument",
  "schemaVersion": "2.0.0",
  "creationDate": "2026-12-05T14:00:00+00:00",
  "epcisBody": { "eventList": [ /* events */ ] }
}
```

Events carry `eventTime`, `eventTimeZoneOffset`, `recordTime`, `eventID`
(HTTPS URL), `bizStep`, optional `disposition`, `readPoint`/`bizLocation`,
`sourceList`/`destinationList` where a custody transfer occurs. ObjectEvents add
`action` ∈ {`OBSERVE`, `ADD`, `DELETE`} (no `CREATE` exists) and a `quantityList`
(or `epcList`); TransformationEvents add `transformationID` and
input/output quantity lists and **no** `action` field.

**Verification:** a document containing **all 20 mapped CTE types** (and a second
one carrying skipped-event + warning keys) was validated with `jsonschema`
against the official normative schema
`https://ref.gs1.org/standards/epcis/2.0.0/epcis-json-schema.json` — both PASS.

### API (REQ-7)

```
GET /api/v1/gs1/epcis/<lot_ref>          # Bearer auth (IsAuthenticated)
GET /api/v1/gs1/identifiers              # Bearer auth; GTIN/GLN/SSCC of the tenant
```

```bash
curl -H "Authorization: Bearer soma_<prefix>.<secret>" \
     -H "X-Tenant: soma-farms" \
     https://<host>/api/v1/gs1/epcis/LOT-2026-0001
# -> 200 application/ld+json   (EPCISDocument)
# -> 404 application/problem+json (unknown lot) — RFC 9457, apps/core/api pattern
```

## 5. GS1 Digital Link resolver (REQ-8)

`GET /id/<digital-link>` implements the **key-value pair syntax** of the GS1 Digital
Link URI standard:

* `/id/01/{gtin}` — primary key AI 01, must be the full **14-digit GTIN** with a
  valid check digit (validated, not just matched).
* Key qualifiers in the **mandatory order**: `22` (CPV) → `10` (batch/lot) →
  `21` (serial). Out-of-order, repeated or unknown qualifiers are rejected.
* Values use the GS1 XCHAR character set; reserved characters are
  percent-encoded (`/` in a lot → `%2F`).
* Query-string data attributes (`?3103=...`) are parsed and ignored.
* Batch-level resolution: SFT resolves on **AI 10 = `Lot.lot_ref`**. Serial (21)
  is accepted but does not change resolution.

Examples:

```
/id/01/79521141123453/10/LOT-2026-0001              -> 302 /t/LOT-2026-0001
/id/01/79521141123453/10/LOT-2026-0001/21/SN-42     -> 302 /t/LOT-2026-0001
/id/01/79521141123453/10/32a%2Fb                    -> 302 /t/32a/b   (TDS Table A-1 example lot)
/id/01/79521141123453/21/SN/10/LOT-1                -> 400 problem+json  (qualifiers out of order)
/id/01/79521141123453/10/NOPE                       -> 404 problem+json  (unknown lot)
/id/01/79521141123454/10/LOT-1                      -> 400 problem+json  (bad GTIN check digit)
```

* **302** to the consumer journey `reverse("portal-journey", args=[lot_ref])`
  (fallback `/t/<lot_ref>`), consistent with the existing TrustQR behaviour.
* **404** problem+json when the lot is unknown, the link carries no AI 10, or the
  link's GTIN is registered to a **different product** than the lot (the link
  contradicts the traceability data). An **unregistered** GTIN resolves fine — it
  cannot contradict anything.
* **400** problem+json for syntax violations (order, charset, check digit, form).
* The parser handles both server behaviours around `%2F`: raw paths kept encoded
  (`RAW_URI`/`REQUEST_URI`, e.g. Apache `AllowEncodedSlashes`, gunicorn) and
  paths decoded before routing (Django `PATH_INFO`, test client) — the decoded
  case is re-joined deterministically so `10/32a/b` parses as lot `32a/b`.

## 6. NOT implemented (explicit, honest list)

1. **No compressed Digital Link syntax** (the base-64ish compressed alphabet of the
   standard's appendix). Compressed URIs are rejected with a syntax error rather
   than half-decoded.
2. **No `.well-known` GS1 Digital Link capabilities/conformance endpoint** — faking
   it would advertise link types we do not serve.
3. **No EPCIS 2.0 capture interface (import).** The export is one-directional.
4. **No CBV master data (EPCISMasterData / vocabulary events).** GLN→facility
   relationships live in SFT, not in CBV `vocabularyType` documents.
5. **No `ilmd` capture** (see §3 — schema-legal only on ObjectEvent `ADD`).
6. **No SSCC export** in EPCIS: `Sscc` rows exist and are displayed/API-served,
   but logistics-unit events (aggregation, `packing` with `childEPCs`) are not
   modeled in SFT's CTE catalog, so none are fabricated.
7. **No SGTIN serial-level identity** (no serials exist in SFT — §2).
8. **No GS1 conformance testing against the official GDSN/EPICS test suites** —
   validation is against the normative JSON Schema and check-digit vectors only.
9. **AI (22)/(21) data attributes and query-string attributes are parsed but not
   used for resolution** (batch-level only).
10. **No GS1 Digital Link `303`/content-negotiation resolver variants** — a plain
    302 to the journey is the whole behaviour.

## 7. Verification evidence (test names)

Run: `uv run pytest -q tests/test_gs1_identifiers.py tests/test_gs1_epcis.py tests/test_gs1_digital_link.py` — **83 passed**.

* `tests/test_gs1_identifiers.py` — `TestCheckDigit.test_valid_gtins_accepted`,
  `test_wrong_check_digit_rejected` (all four GTIN lengths),
  `test_gln_wrong_check_digit_rejected`, `test_sscc_wrong_check_digit_rejected`,
  `TestEpcUriConstruction.test_lgtin_matches_tds_worked_example` (asserts the
  exact TDS §7.18 URI `urn:epc:class:lgtin:9521141.712345.32a%2Fb`),
  `test_sgln_default_extension_is_zero`, `test_pgln`,
  `TestGtinModel.test_wrong_check_digit_rejected_by_model`,
  `TestGlnModel`/`TestSsccModel` equivalents, `test_unique_per_tenant`,
  `test_links_to_catalog_product`.
* `tests/test_gs1_epcis.py` — `TestCteToCbvMapping.test_mapping_covers_every_cte_type`,
  `test_biz_steps_are_real_cbv2_vocabulary`, `test_dispositions_are_real_cbv2_vocabulary`,
  `test_actions_follow_epcis2_action_enum`,
  `test_cbv2_has_no_harvesting_or_processing_bizstep`,
  `TestEpcisDocument.test_processing_is_transformation_without_action`,
  `test_lgtin_used_when_gtin_registered`, `test_user_vocabulary_uri_without_gtin`,
  `test_readpoint_sgln_when_gln_registered`,
  `test_quality_inspection_disposition_from_kde`,
  `test_unmapped_cte_is_skipped_and_reported`,
  `test_every_exported_vocabulary_value_is_official`,
  `test_unknown_uom_is_omitted_with_warning`, `test_event_without_lots_warns`,
  `TestEpcisApi.test_export_returns_jsonld`, `test_unknown_lot_is_problem_json`,
  `test_requires_authentication`.
* `tests/test_gs1_digital_link.py` — `TestParseDigitalLink.test_qualifier_order_is_enforced`,
  `test_percent_encoded_lot_with_slash`, `test_decoded_lot_with_slash_rejoined_deterministically`,
  `test_wrong_gtin_check_digit_rejected`, `test_gtin_must_be_14_digits`,
  `test_repeat_qualifier_rejected`, `test_compressed_syntax_rejected_honestly`,
  `TestDigitalLinkResolver.test_valid_link_redirects_to_journey`,
  `test_gtin_of_other_product_is_problem_json_404`,
  `test_unregistered_gtin_still_resolves_by_lot`,
  `test_malformed_link_is_problem_json_400`, `test_order_violation_is_problem_json_400`.

Schema conformance evidence: JSON-Schema validation of a 20-event export document
(and of a document with skip/warning keys) against the official
`epcis-json-schema.json` — PASS (see §4).
