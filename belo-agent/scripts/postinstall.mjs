#!/usr/bin/env node
// Belo Agent — postinstall check.
//
// This package never installs gentle-ai (we do not fork the binary). It only checks
// whether it is present and tells the user what they gain or lose.

import { execSync } from "node:child_process";

function hasGentleAi() {
	try {
		execSync("gentle-ai --version", { stdio: "ignore" });
		return true;
	} catch {
		return false;
	}
}

if (hasGentleAi()) {
	console.log("[belo-agent-pi] gentle-ai detected: ODD workflow, native review, and memory protocol available.");
} else {
	console.log("[belo-agent-pi] gentle-ai not found.");
	console.log("  Belo Agent skills, prompts, and the money guard still work without it.");
	console.log("  For the full ODD workflow, native review lifecycle, and memory protocol,");
	console.log("  install gentle-ai: https://github.com/Gentleman-Programming/gentle-ai");
}
// Never fail the install: gentle-ai is an optional peer, not a hard dependency.
process.exit(0);
