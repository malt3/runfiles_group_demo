"use strict";

console.log("JavaScript");
require("node:child_process").execFileSync("mixed/deep/rust", { stdio: "inherit" });
