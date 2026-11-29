#!/usr/bin/env node
// Structural verification for the belo-agent package.
//
// It answers the questions a reader would otherwise have to trust: does the manifest point
// at things that exist, does every asset carry the frontmatter Pi needs, and did a secret or
// the retired product name leak into the package?
//
// Behavioural checks live in test/ (`npm test`). This script never executes agent code.

import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const problems = [];
const notes = [];

function fail(message) {
	problems.push(message);
}

function readJson(path) {
	try {
		return JSON.parse(readFileSync(path, "utf8"));
	} catch (error) {
		fail(`${relative(ROOT, path)} is not valid JSON: ${error.message}`);
		return null;
	}
}

function walk(dir, extension) {
	if (!existsSync(dir)) return [];
	const out = [];
	for (const name of readdirSync(dir)) {
		if (name === "node_modules" || name === ".git") continue;
		const path = join(dir, name);
		if (statSync(path).isDirectory()) out.push(...walk(path, extension));
		else if (path.endsWith(extension)) out.push(path);
	}
	return out.sort();
}

/** Parses the leading `---` block. Returns null when there is none. */
function frontmatter(path) {
	const text = readFileSync(path, "utf8");
	if (!text.startsWith("---\n")) return null;
	const end = text.indexOf("\n---", 4);
	if (end === -1) return null;
	const block = text.slice(4, end);
	const fields = {};
	for (const line of block.split("\n")) {
		const match = /^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$/.exec(line);
		if (match) fields[match[1]] = match[2].trim();
	}
	return { fields, body: text.slice(end + 4) };
}

// 1. Manifest integrity.
const pkg = readJson(join(ROOT, "package.json"));
if (pkg) {
	for (const key of ["skills", "prompts", "extensions"]) {
		const entries = pkg.pi?.[key];
		if (!Array.isArray(entries) || entries.length === 0) {
			fail(`package.json is missing pi.${key}`);
			continue;
		}
		for (const entry of entries) {
			const path = join(ROOT, entry);
			if (!existsSync(path)) fail(`pi.${key} points at a missing path: ${entry}`);
		}
	}
	for (const entry of pkg.files ?? []) {
		if (entry.startsWith("!")) continue;
		const path = join(ROOT, entry);
		if (!existsSync(path)) fail(`files[] points at a missing path: ${entry}`);
	}
	if (pkg.bin?.["belo-agent"] && !existsSync(join(ROOT, pkg.bin["belo-agent"]))) {
		fail(`bin.belo-agent points at a missing file: ${pkg.bin["belo-agent"]}`);
	}
}

// 2. Skills.
const skillFiles = walk(ROOT, "SKILL.md").filter(
	(path) => path.includes("/skills/"),
);
if (skillFiles.length === 0) fail("no SKILL.md found");
const skillNames = new Map();
for (const path of skillFiles) {
	const parsed = frontmatter(path);
	const label = relative(ROOT, path);
	if (!parsed) {
		fail(`${label} has no frontmatter block`);
		continue;
	}
	if (!parsed.fields.name) fail(`${label} frontmatter is missing name`);
	if (!parsed.fields.description) fail(`${label} frontmatter is missing description`);
	const dirName = dirname(path).split("/").pop();
	if (parsed.fields.name && parsed.fields.name !== dirName) {
		fail(`${label} name "${parsed.fields.name}" does not match its directory "${dirName}"`);
	}
	if (parsed.fields.name) {
		if (skillNames.has(parsed.fields.name)) {
			fail(`duplicate skill name "${parsed.fields.name}"`);
		}
		skillNames.set(parsed.fields.name, label);
	}
	if (parsed.body.trim().length < 200) {
		fail(`${label} body is too short to be a usable skill`);
	}
}

// 3. Agents.
const agentFiles = [
	...walk(join(ROOT, "agents"), ".md"),
	...walk(join(ROOT, "product", "agents"), ".md"),
];
if (agentFiles.length === 0) fail("no agent definitions found");
const agentNames = new Map();
for (const path of agentFiles) {
	const parsed = frontmatter(path);
	const label = relative(ROOT, path);
	if (!parsed) {
		fail(`${label} has no frontmatter block`);
		continue;
	}
	if (!parsed.fields.name) fail(`${label} frontmatter is missing name`);
	if (!parsed.fields.description) fail(`${label} frontmatter is missing description`);
	if (!("tools" in parsed.fields) && !/^tools:/m.test(readFileSync(path, "utf8"))) {
		fail(`${label} must declare an explicit tools list`);
	}
	const base = path.split("/").pop().replace(/\.md$/, "");
	if (parsed.fields.name && parsed.fields.name !== base) {
		fail(`${label} name "${parsed.fields.name}" does not match its filename "${base}"`);
	}
	if (parsed.fields.name) {
		if (agentNames.has(parsed.fields.name)) {
			fail(`duplicate agent name "${parsed.fields.name}"`);
		}
		agentNames.set(parsed.fields.name, label);
	}
}

// 4. Prompts.
const promptFiles = walk(join(ROOT, "prompts"), ".md");
if (promptFiles.length === 0) fail("no prompt found");
for (const path of promptFiles) {
	const parsed = frontmatter(path);
	const label = relative(ROOT, path);
	if (!parsed) fail(`${label} has no frontmatter block`);
	else if (!parsed.fields.description) fail(`${label} frontmatter is missing description`);
}

// 5. Hygiene: secrets and the retired name.
// `test/` is excluded on purpose: those fixtures contain fake secrets so the redaction tests
// can prove they are caught. Everything shipped to a user is scanned.
const scanned = [
	...walk(ROOT, ".md"),
	...walk(ROOT, ".mjs"),
	...walk(ROOT, ".ts"),
	join(ROOT, "package.json"),
].filter((path) => !relative(ROOT, path).startsWith("test/"));

const secretPatterns = [
	[/sk-ant-[A-Za-z0-9_-]{16,}/, "an Anthropic-looking key"],
	[/\bsk-[A-Za-z0-9]{20,}/, "a key-shaped string"],
	[/(ANTHROPIC_API_KEY|BELO_API_KEY)\s*[:=]\s*["'][^"']{8,}["']/, "a hardcoded secret assignment"],
];
for (const path of scanned) {
	const text = readFileSync(path, "utf8");
	const label = relative(ROOT, path);
	for (const [pattern, description] of secretPatterns) {
		if (pattern.test(text)) fail(`${label} appears to contain ${description}`);
	}
}

// The retired-name check covers what a user receives, not the tooling that enforces it:
// this script has to name the term in order to look for it.
for (const path of scanned) {
	if (relative(ROOT, path).startsWith("scripts/")) continue;
	if (/\bAutoPilot\b/.test(readFileSync(path, "utf8"))) {
		fail(`${relative(ROOT, path)} still mentions the retired product name AutoPilot`);
	}
}

// 6. Informational counts.
notes.push(`${skillFiles.length} skills, ${agentFiles.length} agents, ${promptFiles.length} prompts`);
notes.push("test/ excluded from the secret scan: its fixtures contain fake secrets on purpose");
notes.push("scripts/ excluded from the retired-name check: it must name the term to detect it");

for (const note of notes) console.log(`  ${note}`);
if (problems.length > 0) {
	console.error(`\n${problems.length} problem(s):`);
	for (const problem of problems) console.error(`  - ${problem}`);
	process.exit(1);
}
console.log("\nbelo-agent package verified");
