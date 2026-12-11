import { cpSync, mkdirSync } from "node:fs";

mkdirSync("public/fixtures", { recursive: true });
cpSync("../contract/fixtures", "public/fixtures", { recursive: true });
