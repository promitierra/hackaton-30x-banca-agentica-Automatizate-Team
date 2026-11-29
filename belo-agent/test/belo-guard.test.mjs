// Behavioural tests for the Belo Agent guard.
//
// Run with `npm test` (node --test). The guard is a money boundary, so every rule here is
// asserted through the exported functions rather than by reading the source.

import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, describe, it } from "node:test";

import {
	default as beloGuard,
	evaluateBeloWriteCall,
	extractAmount,
	isBeloAgentRepo,
	isBeloWriteTool,
	readThreshold,
	redactSecrets,
	redactToolResult,
} from "../extensions/belo-guard.ts";

let repo;

function writeRules(body) {
	writeFileSync(join(repo, "config", "rules.yaml"), body);
}

before(() => {
	repo = mkdtempSync(join(tmpdir(), "belo-guard-"));
	mkdirSync(join(repo, "config"), { recursive: true });
	writeRules('agent:\n  name: "test"\napproval_threshold_usd: 100\n');
});

after(() => {
	rmSync(repo, { recursive: true, force: true });
});

describe("repo detection", () => {
	it("recognises a Belo Agent checkout", () => {
		assert.equal(isBeloAgentRepo(repo), true);
	});

	it("stays inert outside one", () => {
		assert.equal(isBeloAgentRepo(tmpdir()), false);
	});
});

describe("money tool names", () => {
	it("matches the local write tools", () => {
		assert.equal(isBeloWriteTool("pay_merchant"), true);
		assert.equal(isBeloWriteTool("swap_currency"), true);
	});

	it("matches MCP-prefixed spellings", () => {
		assert.equal(isBeloWriteTool("mcp__belo__pay_merchant"), true);
		assert.equal(isBeloWriteTool("belo.prepare_payment"), true);
		assert.equal(isBeloWriteTool("belo:convert_currency"), true);
	});

	it("ignores read tools and near-misses", () => {
		assert.equal(isBeloWriteTool("get_balance"), false);
		assert.equal(isBeloWriteTool("pay_merchant_preview"), false);
	});
});

describe("threshold reading", () => {
	it("reads the scalar from the rules file", () => {
		writeRules("approval_threshold_usd: 100\n");
		assert.deepEqual(readThreshold(repo).value, 100);
		assert.equal(readThreshold(repo).ok, true);
	});

	it("accepts a quoted number with a trailing comment", () => {
		writeRules('approval_threshold_usd: "250.5"  # raised\n');
		assert.equal(readThreshold(repo).value, 250.5);
	});

	it("reports a missing file as unreadable", () => {
		assert.equal(readThreshold(tmpdir()).ok, false);
	});

	it("reports a non-numeric value as unreadable", () => {
		writeRules("approval_threshold_usd: not-a-number\n");
		assert.equal(readThreshold(repo).ok, false);
	});

	it("reports a nested key as unreadable", () => {
		writeRules("agent:\n  approval_threshold_usd: 5\n");
		assert.equal(readThreshold(repo).ok, false);
	});
});

describe("amount extraction", () => {
	it("reads numbers and numeric strings", () => {
		assert.equal(extractAmount({ amount: 150 }), 150);
		assert.equal(extractAmount({ amount: "150.25" }), 150.25);
		assert.equal(extractAmount({ amount_usd: 42 }), 42);
	});

	it("returns undefined when the amount is absent or unusable", () => {
		assert.equal(extractAmount({ merchant: "Figma" }), undefined);
		assert.equal(extractAmount({ amount: "abc" }), undefined);
		assert.equal(extractAmount({ amount: "" }), undefined);
	});

	it("takes the largest amount when a call carries more than one", () => {
		assert.equal(extractAmount({ amount: 1, amount_usd: 500 }), 500);
		assert.equal(extractAmount({ amount_usd: 500, amount: 1 }), 500);
		assert.equal(extractAmount({ amount: 1, value: "250.5" }), 250.5);
	});
});

describe("R1 — approval threshold", () => {
	it("blocks a write above the threshold", () => {
		writeRules("approval_threshold_usd: 100\n");
		const result = evaluateBeloWriteCall("pay_merchant", { amount: 150 }, repo);
		assert.equal(result?.block, true);
		assert.match(result?.reason ?? "", /request_human_approval/);
		assert.match(result?.reason ?? "", /100/);
	});

	it("allows a write exactly at the threshold", () => {
		writeRules("approval_threshold_usd: 100\n");
		assert.equal(evaluateBeloWriteCall("pay_merchant", { amount: 100 }, repo), undefined);
	});

	it("blocks one cent above the threshold", () => {
		writeRules("approval_threshold_usd: 100\n");
		assert.equal(evaluateBeloWriteCall("pay_merchant", { amount: 100.01 }, repo)?.block, true);
	});

	it("blocks a numeric string above the threshold", () => {
		writeRules("approval_threshold_usd: 100\n");
		assert.equal(evaluateBeloWriteCall("pay_merchant", { amount: "150" }, repo)?.block, true);
	});

	it("blocks a money write whose amount cannot be read", () => {
		writeRules("approval_threshold_usd: 100\n");
		assert.equal(evaluateBeloWriteCall("pay_merchant", {}, repo)?.block, true);
	});

	it("leaves read tools untouched", () => {
		writeRules("approval_threshold_usd: 100\n");
		assert.equal(evaluateBeloWriteCall("get_balance", { amount: 9999 }, repo), undefined);
	});

	it("fails closed when the threshold cannot be verified", () => {
		const result = evaluateBeloWriteCall("pay_merchant", { amount: 1 }, tmpdir());
		assert.equal(result?.block, true);
		assert.match(result?.reason ?? "", /cp config\/rules\.example\.yaml/);
	});
	it("does not throw on null or undefined input", () => {
		writeRules("approval_threshold_usd: 100\n");
		for (const inp of [null, undefined]) {
			let r;
			try { r = evaluateBeloWriteCall("pay_merchant", inp, repo); } catch (e) { r = { block: false, threw: true }; }
			assert.equal(r?.block, true, `input ${JSON.stringify(inp)}`);
			assert.equal(r?.threw, undefined, `input ${JSON.stringify(inp)} threw`);
		}
	});

	it("blocks a negative amount", () => {
		writeRules("approval_threshold_usd: 100\n");
		assert.equal(evaluateBeloWriteCall("pay_merchant", { amount: -500 }, repo)?.block, true);
		assert.equal(evaluateBeloWriteCall("pay_merchant", { amount: -1 }, repo)?.block, true);
	});

	it("fails closed on multiple threshold lines", () => {
		writeRules("approval_threshold_usd: 1000000\napproval_threshold_usd: 100\n");
		assert.equal(readThreshold(repo).ok, false);
		assert.equal(evaluateBeloWriteCall("pay_merchant", { amount: 500 }, repo)?.block, true);
	});

	it("normalizes tool name variants", () => {
		writeRules("approval_threshold_usd: 100\n");
		for (const name of ["pay_merchant", "PayMerchant", "payMerchant", "pay-merchant", "pay merchant", "mcp__belo__Pay_Merchant", "belo/pay_merchant", "mcp:belo:pay_merchant"]) {
			assert.equal(isBeloWriteTool(name), true, name);
			assert.equal(evaluateBeloWriteCall(name, { amount: 500 }, repo)?.block, true, name);
		}
	});

	it("rejects near-miss tool names", () => {
		assert.equal(isBeloWriteTool("pay_merchant_v2"), false);
		assert.equal(isBeloWriteTool("pay_merchants"), false);
		assert.equal(isBeloWriteTool("xpay_merchant"), false);
		assert.equal(isBeloWriteTool("payMerchantX"), false);
	});


	it("blocks a dual-amount call on the larger value", () => {
		writeRules("approval_threshold_usd: 100\n");
		assert.equal(
			evaluateBeloWriteCall("pay_merchant", { amount: 1, amount_usd: 500 }, repo)?.block,
			true,
		);
	});

	it("stays armed from a subdirectory of the repository", () => {
		writeRules("approval_threshold_usd: 100\n");
		const sub = join(repo, "src", "agent");
		mkdirSync(sub, { recursive: true });
		assert.equal(isBeloAgentRepo(sub), true);
		assert.equal(readThreshold(sub).value, 100);
		assert.equal(evaluateBeloWriteCall("pay_merchant", { amount: 500 }, sub)?.block, true);
	});
});

describe("R2 — secret redaction", () => {
	const env = {
		ANTHROPIC_API_KEY: "sk-ant-supersecretvalue123",
		BELO_API_KEY: "belo-key-abcdefgh",
	};

	it("redacts values of the known secret variables", () => {
		assert.equal(
			redactSecrets("key is sk-ant-supersecretvalue123 ok", env),
			"key is [REDACTED] ok",
		);
		assert.equal(redactSecrets("belo-key-abcdefgh", env), "[REDACTED]");
	});

	it("redacts key-shaped strings even without the environment", () => {
		assert.equal(redactSecrets("sk-ant-aaaaaaaaaaaaaaaaaaaa", {}), "[REDACTED]");
	});

	it("leaves clean text alone", () => {
		assert.equal(redactSecrets("nothing here", env), "nothing here");
	});

	it("redacts a short environment value, but not a placeholder", () => {
		assert.equal(redactSecrets("token abcd end", { BELO_API_KEY: "abcd" }), "token [REDACTED] end");
		assert.equal(redactSecrets("token abc end", { BELO_API_KEY: "abc" }), "token abc end");
	});

	it("replaces a too-deeply nested subtree instead of leaking it", () => {
		let deep = { secret: "belo-key-abcdefgh" };
		for (let i = 0; i < 12; i += 1) deep = { nested: deep };
		const result = redactToolResult(
			{
				type: "tool_result",
				toolCallId: "3",
				toolName: "bash",
				input: {},
				content: [{ type: "text", text: "ok" }],
				structuredContent: deep,
				isError: false,
				details: undefined,
			},
			env,
		);
		const serialized = JSON.stringify(result?.structuredContent);
		assert.doesNotMatch(serialized, /belo-key-abcdefgh/);
		assert.match(serialized, /nesting too deep/);
	});

	it("redacts both content and structured content", () => {
		const result = redactToolResult(
			{
				type: "tool_result",
				toolCallId: "1",
				toolName: "bash",
				input: {},
				content: [{ type: "text", text: "leak sk-ant-supersecretvalue123" }],
				structuredContent: {
					nested: { key: "belo-key-abcdefgh" },
					list: ["belo-key-abcdefgh"],
				},
				isError: false,
				details: undefined,
			},
			env,
		);
		assert.equal(result?.content?.[0]?.text, "leak [REDACTED]");
		assert.deepEqual(result?.structuredContent, {
			nested: { key: "[REDACTED]" },
			list: ["[REDACTED]"],
		});
	});

	it("returns undefined for a clean result so details are preserved", () => {
		const result = redactToolResult(
			{
				type: "tool_result",
				toolCallId: "2",
				toolName: "bash",
				input: {},
				content: [{ type: "text", text: "all good" }],
				isError: false,
				details: undefined,
			},
			env,
		);
		assert.equal(result, undefined);
	});
	it("redacts non-text parts (image, binary, url)", () => {
		const result = redactToolResult(
			{
				type: "tool_result",
				toolCallId: "3",
				toolName: "bash",
				input: {},
				content: [{ type: "image", data: "belo-key-abcdefgh", url: "https://x/belo-key-abcdefgh" }],
				isError: false,
				details: undefined,
			},
			env,
		);
		assert.notEqual(result, undefined);
		assert.equal(result?.content?.[0]?.data, "[REDACTED]");
		assert.equal(result?.content?.[0]?.url, "https://x/[REDACTED]");
	});

	it("redacts shared references (no leak on second encounter)", () => {
		const shared = { secret: "belo-key-abcdefgh" };
		const result = redactToolResult(
			{
				type: "tool_result",
				toolCallId: "4",
				toolName: "bash",
				input: {},
				content: [{ type: "text", text: "ok" }],
				structuredContent: { a: shared, a2: shared },
				isError: false,
				details: undefined,
			},
			env,
		);
		assert.equal(result?.structuredContent?.a?.secret, "[REDACTED]");
		assert.equal(result?.structuredContent?.a2?.secret, "[REDACTED]");
	});

	it("redacts object keys that contain secrets", () => {
		const result = redactToolResult(
			{
				type: "tool_result",
				toolCallId: "5",
				toolName: "bash",
				input: {},
				content: [{ type: "text", text: "ok" }],
				structuredContent: { "belo-key-abcdefgh": "value" },
				isError: false,
				details: undefined,
			},
			env,
		);
		assert.deepEqual(result?.structuredContent, { "[REDACTED]": "value" });
	});

	it("redacts the details field", () => {
		const result = redactToolResult(
			{
				type: "tool_result",
				toolCallId: "6",
				toolName: "bash",
				input: {},
				content: [{ type: "text", text: "ok" }],
				details: { key: "belo-key-abcdefgh" },
				isError: false,
			},
			env,
		);
		assert.equal(result?.details?.key, "[REDACTED]");
	});

});

describe("extension registration", () => {
	// A stub of the slice of ExtensionAPI this extension uses. It proves the factory registers
	// the handlers Pi dispatches to, which is the seam between our code and the host.
	function register() {
		const handlers = new Map();
		const pi = { on: (event, handler) => handlers.set(event, handler) };
		beloGuard(pi);
		return handlers;
	}

	it("registers tool_call and tool_result", () => {
		const handlers = register();
		assert.deepEqual([...handlers.keys()].sort(), ["tool_call", "tool_result"]);
	});

	it("blocks through the registered tool_call handler", () => {
		writeRules("approval_threshold_usd: 100\n");
		const handler = register().get("tool_call");
		const result = handler(
			{ type: "tool_call", toolCallId: "1", toolName: "pay_merchant", input: { amount: 500 } },
			{ cwd: repo },
		);
		assert.equal(result?.block, true);
	});

	it("stays inert outside a Belo Agent repository", () => {
		const handler = register().get("tool_call");
		assert.equal(
			handler(
				{ type: "tool_call", toolCallId: "1", toolName: "pay_merchant", input: { amount: 500 } },
				{ cwd: tmpdir() },
			),
			undefined,
		);
	});

	it("redacts through the registered tool_result handler", () => {
		const handler = register().get("tool_result");
		const result = handler(
			{
				type: "tool_result",
				toolCallId: "1",
				toolName: "bash",
				input: {},
				content: [{ type: "text", text: "sk-ant-aaaaaaaaaaaaaaaaaaaa" }],
				isError: false,
				details: undefined,
			},
			{ cwd: repo },
		);
		assert.equal(result?.content?.[0]?.text, "[REDACTED]");
	});
});
