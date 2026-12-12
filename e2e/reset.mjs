// Remove the end-to-end database so every run starts from the seed data.
import { rm } from "node:fs/promises";

const database = new URL("undercover.db", import.meta.url);

for (const suffix of ["", "-wal", "-shm"]) {
  await rm(`${database.pathname}${suffix}`, { force: true });
}
