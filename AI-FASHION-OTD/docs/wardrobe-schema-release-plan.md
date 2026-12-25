# Digital Closet Schema Release Plan

## 1. Current Schema

Required fields
- userId
- name
- category
- color
- style
- season

Optional fields
- secondaryColor
- fabric
- pattern
- occasion
- sleeveLength
- brand
- notes
- imageFileId

## 2. Proposed Schema Version

Proposed version: 2

The new optional clothing attributes support confirmed
FashionCLIP recognition results.

Existing wardrobe items can remain valid without
the new optional fields.

## 3. Migration Plan

1. Review the schema with the backend owner.
2. Back up the wardrobe collection.
3. Check existing records for invalid required fields.
4. Deploy code that accepts missing optional fields.
5. Verify new confirmed items save correctly.
6. Verify existing items remain readable.
7. Check outfit recommendation inputs.

No backfill is required for optional fields.

## 4. Rollback Plan

1. Restore the previous application version if needed.
2. Preserve existing wardrobe records.
3. Restore affected data from backup if a data migration
   was performed.
4. Verify wardrobe retrieval and outfit generation.

## 5. Verification Evidence

- TypeScript check passed.
- 47 wardrobe and recognition tests passed.
- 12 outfit generation tests passed.
- Recognition returned HTTP 200.
- Confirmed item creation returned HTTP 201.
- Saved item retrieval returned HTTP 200.
- Live outfit generation returned one recommendation.

## 6. Pending Approval

- Backend owner approval of schema fields.
- Production schema version approval.
- Production deployment verification.