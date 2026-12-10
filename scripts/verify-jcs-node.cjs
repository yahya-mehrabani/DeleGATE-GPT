#!/usr/bin/env node
"use strict";

const crypto = require("node:crypto");
const fs = require("node:fs");
const canonicalize = require("canonicalize");

const vectors = JSON.parse(fs.readFileSync(0, "utf8"));
const results = vectors.map((vector) => {
  const value = JSON.parse(vector.input);
  const canonical = canonicalize(value);
  if (typeof canonical !== "string") {
    throw new Error("canonicalize returned a non-string result");
  }
  const bytes = Buffer.from(canonical, "utf8");
  return {
    id: vector.id,
    canonical_utf8_base64: bytes.toString("base64"),
    canonical_utf8_hex: bytes.toString("hex"),
    sha256: crypto.createHash("sha256").update(bytes).digest("hex")
  };
});
process.stdout.write(JSON.stringify({
  implementation: "canonicalize",
  version: "2.1.0 (pinned in CI)",
  runtime: process.version,
  results
}) + "\n");
