#!/usr/bin/env node
// Belo Agent — managed asset sync.
//
// Pi does not declare agents in a package manifest, so this command materialises the
// package's agent definitions into a directory Pi already discovers:
//   project (default): <cwd>/.pi/agents
//   global:            $PI_CODING_AGENT_DIR/agents, else ~/.pi/agent/agents
//
// It never overwrites a file it does not own, and it records what it wrote in a manifest
// next to the files so a later sync can tell "unchanged" from "modified by the user".

import { createHash } from "node:crypto";
import {
	existsSync,
	mkdirSync,
	readFileSync,
	readdirSync,
	rmSync,
	statSync,
	writeFileSync,
} from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const PACKAGE_ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const SOURCE_DIRS = [
	join(PACKAGE_ROOT, "agents"),
	join(PACKAGE_ROOT, "product", "agents"),
];
const MANIFEST_NAME = ".belo-agent-manifest.json";
const SCHEMA_VERSION = 1;

function sha256(content) {
	return createHash("sha256").update(content).digest("hex");
}

function readManifest(target) {
	const path = join(target, MANIFEST_NAME);
	if (!existsSync(path)) return { schemaVersion: SCHEMA_VERSION, files: {} };
	try {
		const parsed = JSON.parse(readFileSync(path, "utf8"));
		if (!parsed || typeof parsed !== "object" || typeof parsed.files !== "object") {
			return { schemaVersion: SCHEMA_VERSION, files: {} };
		}
		return { schemaVersion: SCHEMA_VERSION, files: parsed.files };
	} catch {
		return { schemaVersion: SCHEMA_VERSION, files: {} };
	}
}

function collectSources() {
	const byName = new Map();
	for (const dir of SOURCE_DIRS) {
		if (!existsSync(dir)) continue;
		for (const name of readdirSync(dir)) {
			if (!name.endsWith(".md")) continue;
			const path = join(dir, name);
			if (!statSync(path).isFile()) continue;
			const previous = byName.get(name);
			if (previous) {
				throw new Error(`duplicate agent "${name}" in ${previous.dir} and ${dir}`);
			}
			const content = readFileSync(path);
			byName.set(name, { name, dir, path, content, hash: sha256(content) });
		}
	}
	return [...byName.values()].sort((a, b) => a.name.localeCompare(b.name));
}

function parseArgs(argv) {
	const options = { command: argv[0], global: false, dryRun: false, force: false };
	for (const arg of argv.slice(1)) {
		if (arg === "--global") options.global = true;
		else if (arg === "--dry-run") options.dryRun = true;
		else if (arg === "--force") options.force = true;
		else if (arg === "--help" || arg === "-h") options.command = "help";
		else throw new Error(`unknown argument: ${arg}`);
	}
	return options;
}

function resolveTarget(options) {
	if (options.global) {
		const home = process.env.PI_CODING_AGENT_DIR || join(homedir(), ".pi", "agent");
		return join(home, "agents");
	}
	return join(process.cwd(), ".pi", "agents");
}

function plan(sources, target, manifest, force) {
	const actions = [];
	for (const source of sources) {
		const destination = join(target, source.name);
		const owned = manifest.files[source.name];
		const actual = existsSync(destination) ? sha256(readFileSync(destination)) : null;
		if (actual === null) {
			actions.push({ action: "install", source, destination });
		} else if (actual === source.hash) {
			actions.push({ action: "unchanged", source, destination });
		} else if (owned && force) {
			actions.push({ action: "overwrite-modified", source, destination });
		} else if (owned) {
			actions.push({ action: "skip-modified", source, destination });
		} else if (force) {
			actions.push({ action: "overwrite-foreign", source, destination });
		} else {
			actions.push({ action: "skip-foreign", source, destination });
		}
	}

	const current = new Set(sources.map((source) => source.name));
	for (const [name, hash] of Object.entries(manifest.files)) {
		if (current.has(name)) continue;
		const destination = join(target, name);
		if (!existsSync(destination)) continue;
		const actual = sha256(readFileSync(destination));
		actions.push({
			action: actual === hash ? "prune" : "skip-prune-modified",
			source: { name },
			destination,
		});
	}
	return actions;
}

function report(actions, target, dryRun) {
	const width = Math.max(...actions.map((entry) => entry.action.length), 10);
	for (const entry of actions) {
		console.log(`${entry.action.padEnd(width)}  ${entry.source.name}`);
	}
	const pending = actions.filter((entry) =>
		["install", "overwrite-modified", "overwrite-foreign", "prune"].includes(entry.action),
	);
	const conflicts = actions.filter((entry) =>
		["skip-modified", "skip-foreign", "skip-prune-modified"].includes(entry.action),
	);
	console.log("");
	console.log(`target: ${target}`);
	console.log(`${pending.length} to apply, ${conflicts.length} conflict(s)${dryRun ? " (dry run)" : ""}`);
	if (conflicts.length > 0) {
		console.log("conflicts were left untouched; re-run with --force only if you mean to replace them");
	}
	return { pending, conflicts };
}

function apply(actions, target, manifest) {
	mkdirSync(target, { recursive: true });
	for (const entry of actions) {
		if (entry.action === "install" || entry.action === "overwrite-modified" || entry.action === "overwrite-foreign") {
			writeFileSync(entry.destination, entry.source.content);
			manifest.files[entry.source.name] = entry.source.hash;
		} else if (entry.action === "prune") {
			rmSync(entry.destination, { force: true });
			delete manifest.files[entry.source.name];
		}
	}
	writeFileSync(
		join(target, MANIFEST_NAME),
		`${JSON.stringify({ schemaVersion: SCHEMA_VERSION, files: manifest.files }, null, 2)}\n`,
	);
}

function usage() {
	console.log(`belo-agent <command> [options]

Commands
  sync                 copy the package's agent definitions into a Pi agents directory
  help                 show this message

Options
  --global             target $PI_CODING_AGENT_DIR/agents (default ~/.pi/agent/agents)
  --dry-run            print the plan without writing anything
  --force              replace files that this command does not own

Default target: <cwd>/.pi/agents (project scope, discovered by Pi).`);
}

function main(argv) {
	const options = parseArgs(argv);
	if (!options.command || options.command === "help") {
		usage();
		return 0;
	}
	if (options.command !== "sync") {
		throw new Error(`unknown command: ${options.command}`);
	}

	const target = resolveTarget(options);
	const sources = collectSources();
	if (sources.length === 0) throw new Error("no agent definitions found in the package");
	const manifest = readManifest(target);
	const actions = plan(sources, target, manifest, options.force);
	const { pending, conflicts } = report(actions, target, options.dryRun);
	if (!options.dryRun) apply(pending, target, manifest);
	return conflicts.length > 0 ? 1 : 0;
}

try {
	process.exitCode = main(process.argv.slice(2));
} catch (error) {
	console.error(`belo-agent: ${error instanceof Error ? error.message : String(error)}`);
	process.exitCode = 2;
}
