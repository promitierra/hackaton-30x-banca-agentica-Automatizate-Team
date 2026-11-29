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
import { join } from "node:path";
import type {
	ExtensionAPI,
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

export interface ThresholdResult {
	ok: boolean;
	value: number;
	reason: string;
}

/** True when the working directory looks like the Belo Agent repository. */
export function isBeloAgentRepo(cwd: string): boolean {
	return (
		existsSync(join(cwd, "config", "rules.yaml")) ||
		existsSync(join(cwd, "config", "rules.example.yaml"))
	);
}

/** True for tool names that can move money, including MCP-prefixed spellings. */
export function isBeloWriteTool(toolName: string): boolean {
	const normalized = toolName.toLowerCase();
	return WRITE_TOOL_NAMES.some(
		(name) =>
			normalized === name ||
			normalized.endsWith(`_${name}`) ||
			normalized.endsWith(`.${name}`) ||
			normalized.endsWith(`:${name}`),
	);
}

/**
 * Reads `approval_threshold_usd` from config/rules.yaml.
 *
 * Deliberately a single-line scalar read rather than a YAML parse: the guard must not gain a
 * dependency, and the threshold is a top-level scalar by contract. A file that does not match
 * that shape is reported as unreadable, which the caller treats as a block.
 */
export function readThreshold(cwd: string): ThresholdResult {
	const path = join(cwd, "config", "rules.yaml");
	let text: string;
	try {
		text = readFileSync(path, "utf8");
	} catch {
		return { ok: false, value: 0, reason: `no config/rules.yaml at ${path}` };
	}
	const match = /^approval_threshold_usd:[ \t]*["']?([0-9]+(?:\.[0-9]+)?)["']?[ \t]*(?:#.*)?$/m.exec(text);
	if (!match) {
		return {
			ok: false,
			value: 0,
			reason: "approval_threshold_usd is missing or not a plain number in config/rules.yaml",
		};
	}
	const value = Number(match[1]);
	if (!Number.isFinite(value) || value < 0) {
		return { ok: false, value: 0, reason: "approval_threshold_usd is not a non-negative number" };
	}
	return { ok: true, value, reason: "" };
}

/** Reads an amount from a tool input without assuming a single key name. */
export function extractAmount(input: Record<string, unknown>): number | undefined {
	for (const key of AMOUNT_KEYS) {
		const raw = input[key];
		if (typeof raw === "number" && Number.isFinite(raw)) return raw;
		if (typeof raw === "string" && raw.trim() !== "") {
			const parsed = Number(raw);
			if (Number.isFinite(parsed)) return parsed;
		}
	}
	return undefined;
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

	const amount = extractAmount(input);
	if (amount === undefined) {
		return {
			block: true,
			reason: `Belo Agent guard: "${toolName}" can move money but its amount could not be read from the call. Blocked. Pass an explicit amount; operations above ${threshold.value} require request_human_approval and an explicit human answer.`,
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
		if (typeof value === "string" && value.length >= 8 && output.includes(value)) {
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
	env: NodeJS.ProcessEnv,
): Redaction<unknown> {
	if (depth > 8) return { value, changed: false };
	if (typeof value === "string") {
		const next = redactSecrets(value, env);
		return { value: next, changed: next !== value };
	}
	if (value === null || typeof value !== "object") return { value, changed: false };
	if (seen.has(value)) return { value, changed: false };
	seen.add(value);

	if (Array.isArray(value)) {
		let changed = false;
		const items = value.map((item) => {
			const result = redactValue(item, depth + 1, seen, env);
			if (result.changed) changed = true;
			return result.value;
		});
		return { value: items, changed };
	}

	let changed = false;
	const output: Record<string, unknown> = {};
	for (const [key, item] of Object.entries(value as Record<string, unknown>)) {
		const result = redactValue(item, depth + 1, seen, env);
		if (result.changed) changed = true;
		output[key] = result.value;
	}
	return { value: output, changed };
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
		if (part.type !== "text") return part;
		const next = redactSecrets(part.text, env);
		if (next === part.text) return part;
		changed = true;
		return { ...part, text: next };
	});

	let structured: unknown;
	if (event.structuredContent !== undefined) {
		const result = redactValue(event.structuredContent, 0, new WeakSet(), env);
		if (result.changed) {
			changed = true;
			structured = result.value;
		}
	}

	if (!changed) return undefined;
	const result: ToolResultEventResult = { content };
	if (structured !== undefined) {
		result.structuredContent = structured as ToolResultEventResult["structuredContent"];
	}
	return result;
}

export default function beloGuard(pi: ExtensionAPI): void {
	pi.on("tool_call", (event, ctx) => {
		const cwd = ctx?.cwd ?? process.cwd();
		if (!isBeloAgentRepo(cwd)) return undefined;
		return evaluateBeloWriteCall(event.toolName, event.input as Record<string, unknown>, cwd);
	});

	pi.on("tool_result", (event, ctx) => {
		const cwd = ctx?.cwd ?? process.cwd();
		if (!isBeloAgentRepo(cwd)) return undefined;
		return redactToolResult(event);
	});
}
