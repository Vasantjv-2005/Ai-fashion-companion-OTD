import mongoose from "mongoose";

type GridFSBucketInstance = InstanceType<
    typeof mongoose.mongo.GridFSBucket
>;

let bucket: GridFSBucketInstance | null = null;

export function getGridFSBucket(): GridFSBucketInstance {
    if (bucket) {
        return bucket;
    }

    const database = mongoose.connection.db;

    if (!database) {
        throw new Error(
            "MongoDB must be connected before accessing image storage.",
        );
    }

    bucket = new mongoose.mongo.GridFSBucket(database, {
        bucketName: "wardrobeImages",
    });

    return bucket;
}