import { findWardrobeImageForOwner } from "../../integrations/storage/gridfs.service";

export function getWardrobeImageForUser(
    storageKey: string,
    userId: string,
) {
    return findWardrobeImageForOwner(storageKey, userId);
}