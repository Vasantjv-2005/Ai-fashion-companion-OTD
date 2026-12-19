# Manogna roadmap status

Status reviewed: 13 December 2026. This records code and evidence available on the Manogna branch. A roadmap week is not marked complete solely because code exists.

## Week-by-week status

| Week | Intended result | Status and evidence | Remaining evidence or dependency |
| --- | --- | --- | --- |
| 1 | Agree a structured clothing item representation with the backend owner. | Types, model fields, validation, and AI-to-wardrobe mapping are implemented. See `src/models/WardrobeItem.ts`, `src/modules/wardrobe/wardrobe.types.ts`, and `src/modules/wardrobe-intelligence/`. | Written backend-owner approval of the field contract is not recorded here. |
| 2 | Convert recognition output into a valid Digital Closet item without losing useful fields. | Recognition mapping, review-only result, user confirmation, GridFS image storage/retrieval, and wardrobe persistence are implemented. Previously reported local checks demonstrated recognition HTTP 200, item creation HTTP 201, image upload and retrieval HTTP 200. | Repeat against a stable AI endpoint and shared integration environment before release. Quick Tunnel URLs are temporary. |
| 3 | Provide predictable wardrobe and context inputs for outfit recommendations. | Outfit request validation and recommendation services are present and mounted at `/api/outfits`; outfit context tests passed. | Confirm the accepted request/response contract with the product/recommendation owner. |
| 4 | Validate data consistency through the end-to-end MVP and recommendation assembly. | Type check passed; 57 selected unit tests passed across 7 files, including outfit controller/context/recommendations, mapping, validators, confirmation, and wardrobe service. Category mapping tests cover every supported FashionCLIP category and reject unsupported labels. Controller tests cover missing authentication context, invalid context rejection before generation, and passing validated context/user ID to a mocked generation service. A live unauthenticated request to the protected generation route was also smoke-checked. | A local authenticated request using the test user returned HTTP 200 and success=true, but yielded 0 recommendations. A read-only closet summary returned one item, category outerwear, which is not enough to form a complete outfit. This does not prove generation works for a representative closet. The generator records each attempt in OutfitGeneration, so the smoke test also wrote a local test generation record. |
| 5 | Audit internal-alpha data quality and trace upload through recommendation. | Unit coverage checks mapping and persistence rules. | Requires representative internal-alpha records and a trace showing upload → recognition → closet → recommendation; no alpha dataset or audit report was available during this review. |
| 6 | Validate real-user closed-beta data quality and recommendation inputs. | No beta data validation evidence is available. | Requires closed-beta access, consented sample records, and beta test window. |
| 7 | Lock production schema/version and migration plan. | Current Mongoose wardrobe and outfit schemas are implemented in code. | Production schema/version approval, existing-data compatibility review, and an approved migration/rollback plan are not evidenced. |
| 8 | Verify production integrity and core flows after deployment. | Not yet verifiable before production deployment. | Requires deployment access and post-deploy checks against production or the release environment. |

## Current branch evidence

- Manogna branch commit `1c51847` (`Add validated outfit generation flow`) was pushed to `origin/Manogna`; local branch was confirmed equal to its upstream at review time.
- Earlier Manogna commit `9107fb6` contains the recognition and wardrobe API alignment work.
- Latest type check: `node ./node_modules/typescript/bin/tsc --noEmit` completed without errors.
- Selected tests: 36 passed across outfit context/recommendations, clothing mapping, recognition validation/confirmation, and wardrobe service.
- A prior full unit run reported an empty `tests/unit/auth.service.test.ts` suite. This is unrelated to the selected checks and should be fixed or excluded from the full-suite gate.
- Local-only `.env`, `jacket.jpg`, generated `node_modules` files, and the older handover ZIP were not committed.

## Release gates to close

1. Get backend/product-owner sign-off on the item and recommendation API contracts.
2. Run authenticated recommendation generation and inspect saved output using a controlled test account with owned wardrobe items.
3. Obtain internal-alpha and closed-beta datasets/access; run the end-to-end data-quality audit and document edge cases.
4. Obtain production schema/version approval and write a migration plus rollback plan before release.
5. After deployment, run and record production health, recognition, confirmation, image retrieval, and recommendation checks.

## Latest verification (13 Dec 2026)

- TypeScript check: `node ./node_modules/typescript/bin/tsc --noEmit` passed with no output.
- Focused unit tests: 59 tests passed across 8 files, including a new database-free outfit-generation service test. It verifies a compatible dress-and-shoes closet produces a recommendation and an empty closet is rejected without recording a generation.
- The live Codespace account still has only one outerwear item. The authenticated recommendation endpoint returned HTTP 200 but zero recommendations; a live recommendation using owned compatible items remains unverified. The controlled service test covers that path without modifying the database.
- The prior authenticated smoke checks confirmed wardrobe item creation (201), image upload (200), item image metadata update (200), and image retrieval (200, JPEG).
- No production deployment, internal-alpha dataset, or closed-beta dataset is available in this branch environment. Production schema/version and migration approval remain team decisions.

## Current recognition-to-closet contract

Verified against the Manogna routes and controllers:

1. `POST /api/wardrobe/recognize` accepts the authenticated multipart image field `image` and returns a mapped recognition result for user review. Recognition itself does not create a closet record.
2. After the user edits/confirms the item, the client creates it through the authenticated `POST /api/wardrobe` wardrobe endpoint.
3. The client can attach the image to that saved item through `POST /api/wardrobe/:id/image`; image retrieval is owner-authenticated through `GET /api/wardrobe/images/:fileId`.
4. Recognition returns confidence and raw AI response for review. The current saved wardrobe schema does not define confidence, raw prediction, model version, or request ID fields. Keep these as review-response metadata unless the product/schema owner approves persistent provenance fields and a migration.

This documents the current two-step save/image flow; a live test using compatible owned items and a product decision on persistent AI provenance are still outstanding.
## Latest Progress

### Weeks 1–4
- Wardrobe recognition and confirmed saving passed locally.
- Saved clothing attributes were retrieved successfully.
- 47 wardrobe tests and 12 outfit tests passed.
- Live outfit generation returned one recommendation.
- Team approval is pending.

### Weeks 5–8
- Week 5: Waiting for internal alpha data.
- Week 6: [Beta validation plan](../wardrobe-beta-validation-plan.md) prepared.
- Week 7: [Schema release plan](../wardrobe-schema-release-plan.md) prepared.
- Week 8: [Production verification plan](../wardrobe-production-verification-plan.md) prepared.

Production verification and approval remain pending.