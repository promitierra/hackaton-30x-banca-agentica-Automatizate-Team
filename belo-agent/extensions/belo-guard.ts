// Belo Agent — deterministic guard.
//
// Two rules, both enforced by code rather than by a prompt:
//
//   R1  A money-writing tool above the approval threshold is blocked, and the reason names
//       the exact next step. If the threshold cannot be read, the call fails closed.
//   R2  Secrets in tool output are redacted before the model ever sees them.
//
// The extension is inert outside a Belo Agent repository (it looks for config/rules*.yaml),
// so installing it globally never surprises an unrelated project.

import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import type {
	ExtensionAPI,
	ExtensionContext,
	ToolCallEvent,
	ToolCallEventResult,
	ToolResultEvent,
	ToolResultEventResult,
} from "@earendil-works/pi-coding-agent";

const WRITE_TOOL_NAMES = [
	"pay_merchant",
	"prepare_payment",
	"swap_currency",
	"convert_currency",
	"send_payment",
	"transfer",
] as const;

const AMOUNT_KEYS = ["amount", "amount_usd", "amountUsd", "value"] as const;

const SECRET_ENV_NAMES = ["ANTHROPIC_API_KEY", "BELO_API_KEY"] as const;
const SECRET_PATTERNS = [/sk-ant-[A-Za-z0-9_-]{16,}/g, /sk-[A-Za-z0-9]{20,}/g];
const REDACTED = "[REDACTED]";

/**
 * Shortest environment value treated as a secret. Below this length the value is almost
 * certainly a placeholder, and redacting every occurrence of it would mangle unrelated
 * output. Real credentials are far longer.
 */
const MIN_SECRET_LENGTH = 4;

/** Depth at which `structuredContent` is replaced instead of walked further. */
const MAX_REDACTION_DEPTH = 8;

export interface ThresholdResult {
	ok: boolean;
	value: number;
	reason: string;
}

/**
 * Walks up from `start` to find the Belo Agent repository root.
 *
 * A Pi session can be started in any subdirectory, so an exact-cwd check would leave the
 * guard silently inert inside `src/` or `belo-agent/` — a money call would pass unguarded.
 * Bounded by the filesystem root.
 */
export function resolveRepoRoot(start: string): string | undefined {
	let current = resolve(start);
	for (;;) {
		if (
			existsSync(join(current, "config", "rules.yaml")) ||
			existsSync(join(current, "config", "rules.example.yaml"))
		) {
			return current;
		}
		const parent = dirname(current);
		if (parent === current) return undefined;
		current = parent;
	}
}

/** True when `cwd` is inside the Belo Agent repository. */
export function isBeloAgentRepo(cwd: string): boolean {
	return resolveRepoRoot(cwd) !== undefined;
}

/** Normalizes a tool name for comparison: camelCase -> snake_case, non-alphanumeric -> underscore. */
function normalizeToolName(name: string): string {
	return name
		.replace(/([a-z])([A-Z])/g, "$1_$2")
		.toLowerCase()
		.trim()
		.replace(/[^a-z0-9]/g, "_")
		.replace(/_+/g, "_")
		.replace(/^_|_$/g, "");
}

/** True for tool names that can move money, including MCP-prefixed spellings. */
export function isBeloWriteTool(toolName: string): boolean {
	const normalized = normalizeToolName(toolName);
	return WRITE_TOOL_NAMES.some((name) => normalized === name || normalized.endsWith("_" + name));
}

/**
 * Reads `approval_threshold_usd` from config/rules.yaml, resolved from the repository root
 * rather than the process cwd.
 *
 * Deliberately a single-line scalar read rather than a YAML parse: the guard must not gain a
 * dependency, and the threshold is a top-level scalar by contract. A file that does not match
 * that shape is reported as unreadable, which the caller treats as a block.
 */
export function readThreshold(cwd: string): ThresholdResult {
	const root = resolveRepoRoot(cwd) ?? resolve(cwd);
	const path = join(root, "config", "rules.yaml");
	let text: string;
	try {
		text = readFileSync(path, "utf8");
	} catch {
		return { ok: false, value: 0, reason: `no config/rules.yaml at ${path}` };
	}
	const matches = [...text.matchAll(/^approval_threshold_usd:[ \t]*["']?([0-9]+(?:\.[0-9]+)?)["']?[ \t]*(?:#.*)?$/gm)];
	if (matches.length === 0) {
		return {
			ok: false,
			value: 0,
			reason: "approval_threshold_usd is missing or not a plain number in config/rules.yaml",
		};
	}
	if (matches.length > 1) {
		return {
			ok: false,
			value: 0,
			reason: "approval_threshold_usd appears more than once in config/rules.yaml",
		};
	}
	const match = matches[0];
	const value = Number(match[1]);
	if (!Number.isFinite(value) || value < 0) {
		return { ok: false, value: 0, reason: "approval_threshold_usd is not a non-negative number" };
	}
	return { ok: true, value, reason: "" };
}

/**
 * Reads the largest amount in a tool input.
 *
 * Taking the maximum rather than the first match is deliberate: if a tool ever carries two
 * amount keys (`amount` and `amount_usd`), the first-match version would compare the smaller
 * one and let a large write through. The maximum can only over-block, never under-block.
 */
export function extractAmount(input: Record<string, unknown> | null | undefined): number | undefined {
	if (input === null || input === undefined || typeof input !== "object" || Array.isArray(input)) {
		return undefined;
	}
	let largest: number | undefined;
	for (const key of AMOUNT_KEYS) {
		const raw = input[key];
		let parsed: number | undefined;
		if (typeof raw === "number" && Number.isFinite(raw)) parsed = raw;
		else if (typeof raw === "string" && raw.trim() !== "") {
			const value = Number(raw);
			if (Number.isFinite(value)) parsed = value;
		}
		if (parsed === undefined) continue;
		if (largest === undefined || parsed > largest) largest = parsed;
	}
	return largest;
}

/** R1: decide whether a money-writing tool call must be blocked. */
export function evaluateBeloWriteCall(
	toolName: string,
	input: Record<string, unknown>,
	cwd: string,
): ToolCallEventResult | undefined {
	if (!isBeloWriteTool(toolName)) return undefined;

	const threshold = readThreshold(cwd);
	if (!threshold.ok) {
		return {
			block: true,
			reason: `Belo Agent guard: cannot verify the approval threshold (${threshold.reason}). "${toolName}" is blocked because a money operation without a verifiable threshold cannot be authorized. Create it with: cp config/rules.example.yaml config/rules.yaml`,
		};
	}

	const safeInput = (input && typeof input === "object" && !Array.isArray(input)) ? input : {};
	const amount = extractAmount(safeInput as Record<string, unknown>);
	if (amount === undefined) {
		return {
			block: true,
			reason: `Belo Agent guard: "${toolName}" can move money but its amount could not be read from the call. Blocked. Pass an explicit amount; operations above ${threshold.value} require request_human_approval and an explicit human answer.`,
		};
	}

	if (amount < 0) {
		return {
			block: true,
			reason: `Belo Agent guard: negative amount ${amount} is not a valid payment. Blocked.`,
		};
	}
	if (amount > threshold.value) {
		return {
			block: true,
			reason: `Belo Agent guard: ${amount} exceeds the approval threshold of ${threshold.value} from config/rules.yaml. Do not retry this tool. Call request_human_approval, wait for the human's explicit answer, and only then execute through the repository's approved path.`,
		};
	}

	return undefined;
}

/** R2: remove secret values and key-shaped strings from text. */
export function redactSecrets(text: string, env: NodeJS.ProcessEnv = process.env): string {
	let output = text;
	for (const name of SECRET_ENV_NAMES) {
		const value = env[name];
		if (typeof value === "string" && value.length >= MIN_SECRET_LENGTH && output.includes(value)) {
			output = output.split(value).join(REDACTED);
		}
	}
	for (const pattern of SECRET_PATTERNS) {
		output = output.replace(pattern, REDACTED);
	}
	return output;
}

interface Redaction<T> {
	value: T;
	changed: boolean;
}

function redactValue(
	value: unknown,
	depth: number,
	seen: WeakSet<object>,
	cache: Map<object, Redaction<unknown>>,
	env: NodeJS.ProcessEnv,
): Redaction<unknown> {
	// Fail closed: past the depth limit the subtree is replaced by a marker rather than
	// returned as-is, so a deeply nested secret cannot slip through.
	if (depth > MAX_REDACTION_DEPTH) {
		return { value: "[REDACTED: nesting too deep]", changed: true };
	}
	if (typeof value === "string") {
		const next = redactSecrets(value, env);
		return { value: next, changed: next !== value };
	}
	if (value === null || typeof value !== "object") return { value, changed: false };

	// Shared/circular reference: return the already-redacted copy. If the object was
	// encountered before its redacted form was cached (true circular reference), replace
	// it with a marker instead of returning the original unredacted object.
	if (seen.has(value)) {
		const cached = cache.get(value);
		if (cached) return cached;
		return { value: "[REDACTED: circular reference]", changed: true };
	}
	seen.add(value);

	if (Array.isArray(value)) {
		let changed = false;
		const items = value.map((item) => {
			const result = redactValue(item, depth + 1, seen, cache, env);
			if (result.changed) changed = true;
			return result.value;
		});
		const result: Redaction<unknown> = { value: items, changed };
		cache.set(value, result);
		return result;
	}

	let changed = false;
	const output: Record<string, unknown> = {};
	for (const [key, item] of Object.entries(value as Record<string, unknown>)) {
		const redactedKey = redactSecrets(key, env);
		if (redactedKey !== key) changed = true;
		const result = redactValue(item, depth + 1, seen, cache, env);
		if (result.changed) changed = true;
		output[redactedKey] = result.value;
	}
	const result: Redaction<unknown> = { value: output, changed };
	cache.set(value, result);
	return result;
}

/**
 * R2 applied to a tool result: redacts content and structured content together.
 *
 * Returns `undefined` when nothing changed, so Pi keeps the original result and its
 * `details` instead of replacing a clean result with a lossy copy.
 */
export function redactToolResult(
	event: ToolResultEvent,
	env: NodeJS.ProcessEnv = process.env,
): ToolResultEventResult | undefined {
	let changed = false;
	const content = event.content.map((part) => {
		if (part.type === "text") {
			const next = redactSecrets(part.text, env);
			if (next === part.text) return part;
			changed = true;
			return { ...part, text: next };
		}
		// Redact non-text parts (image, binary, url, etc.) — check string fields.
		const redacted = { ...part } as Record<string, unknown>;
		let partChanged = false;
		for (const key of ["data", "url", "source", "text"]) {
			const val = redacted[key];
			if (typeof val === "string") {
				const next = redactSecrets(val, env);
				if (next !== val) {
					redacted[key] = next;
					partChanged = true;
				}
			}
		}
		if (partChanged) {
			changed = true;
			return redacted as unknown as typeof part;
		}
		return part;
	});

	let structured: unknown;
	if (event.structuredContent !== undefined) {
		const result = redactValue(event.structuredContent, 0, new WeakSet(), new Map(), env);
		if (result.changed) {
			changed = true;
			structured = result.value;
		}
	}

	// Redact details field (tool-specific, may contain secrets).
	let details: unknown;
	if (event.details !== undefined) {
		const result = redactValue(event.details, 0, new WeakSet(), new Map(), env);
		if (result.changed) {
			changed = true;
			details = result.value;
		}
	}

	if (!changed) return undefined;
	const result: ToolResultEventResult = { content };
	if (structured !== undefined) {
		result.structuredContent = structured as ToolResultEventResult["structuredContent"];
	}
	if (details !== undefined) {
		result.details = details as ToolResultEventResult["details"];
	}
	return result;
}

export default function beloGuard(pi: ExtensionAPI): void {
	pi.on("tool_call", (event: ToolCallEvent, ctx: ExtensionContext) => {
		const cwd = ctx?.cwd ?? process.cwd();
		if (!isBeloAgentRepo(cwd)) return undefined;
		return evaluateBeloWriteCall(event.toolName, event.input as Record<string, unknown>, cwd);
	});

	pi.on("tool_result", (event: ToolResultEvent, ctx: ExtensionContext) => {
		const cwd = ctx?.cwd ?? process.cwd();
		if (!isBeloAgentRepo(cwd)) return undefined;
		return redactToolResult(event);
	});
}
