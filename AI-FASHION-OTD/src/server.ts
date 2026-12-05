import mongoose from "mongoose";
import { app } from "./app";
import { env } from "./config/env";

async function startServer(): Promise<void> {
  await mongoose.connect(env.MONGODB_URI);

  const server = app.listen(env.PORT, () => {
    console.log(`Backend listening on port ${env.PORT}`);
  });

  const shutdown = (): void => {
    server.close(() => {
      void mongoose.disconnect().finally(() => process.exit(0));
    });
  };

  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}

void startServer().catch((error: unknown) => {
  console.error("Backend failed to start:", error);
  process.exit(1);
});