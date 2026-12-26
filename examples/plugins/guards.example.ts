/**
 * Minimal OpenCode plugin skeleton showing out-of-band guards:
 * - session delegation circuit breaker (fail-open on internal errors)
 * - .env secret read protection (fail-closed)
 *
 * Replace the hook names with the exact OpenCode v2 runtime API in your config.
 */

const DEFAULTS = {
  maxTotalDelegations: 20,
  maxPerAgentDelegations: 8,
  maxSessionResumes: 12,
};

const ENV_SEGMENT_RE = /(^|[\\/])\.env(\.[^\\/]+)?$/;

export default {
  id: "guards-example",

  setup(ctx) {
    const stateBySession = new Map();

    function getBudget(sessionId) {
      if (!stateBySession.has(sessionId)) {
        stateBySession.set(sessionId, {
          total: 0,
          resumes: 0,
          byAgent: new Map(),
        });
      }
      return stateBySession.get(sessionId);
    }

    // Fail-closed security guard: block direct reads of .env files.
    ctx.hooks.on("tool.execute.before", async (event) => {
      if (event.tool === "read" && ENV_SEGMENT_RE.test(event.args?.filePath ?? "")) {
        throw new Error(
          "Blocked by env-protection: reading .env files is forbidden. Reference environment variables instead."
        );
      }
    });

    // Fail-open operational guard: enforce delegation caps per session.
    ctx.hooks.on("tool.execute.before", async (event) => {
      if (event.tool !== "subagent") return;
      try {
        const budget = getBudget(event.sessionId ?? "default");
        const isResume = Boolean(event.args?.resumeSessionId);
        const agent = event.args?.agent ?? "unknown";

        if (isResume) {
          if (budget.resumes >= DEFAULTS.maxSessionResumes) {
            throw new Error(
              `Resume cap reached (${DEFAULTS.maxSessionResumes}). Summarize current evidence and escalate.`
            );
          }
          budget.resumes += 1;
          return;
        }

        const agentCount = budget.byAgent.get(agent) ?? 0;
        if (budget.total >= DEFAULTS.maxTotalDelegations) {
          throw new Error(
            `Session delegation cap reached (${DEFAULTS.maxTotalDelegations}). Resume an unfinished child session or escalate.`
          );
        }
        if (agentCount >= DEFAULTS.maxPerAgentDelegations) {
          throw new Error(
            `Per-agent cap reached for '${agent}' (${DEFAULTS.maxPerAgentDelegations}). Verify existing output first.`
          );
        }

        budget.total += 1;
        budget.byAgent.set(agent, agentCount + 1);
      } catch (err) {
        if (err instanceof Error && err.message.includes("cap reached")) {
          throw err;
        }
        ctx.log?.warn?.("guards-example circuit-breaker internal error (fail-open)", err);
      }
    });
  },
};
