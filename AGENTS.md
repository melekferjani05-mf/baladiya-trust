
# Baladiya-Trust — Agent Instructions

## Project Identity

- Project: TuniSovereign-AI
- Track: 4 — Baladiya-Trust
- Domain: Participatory Municipal Budgeting
- Country: Tunisia
- Currency: TND

## Mission

The Baladiya-Trust agent processes citizen proposals,
identifies municipal needs, detects potential duplicates,
estimates public works costs and calculates fair funding
allocations using Quadratic Funding.

## Architecture

- LangGraph: Stateful and cyclic agent orchestration.
- FastMCP: Municipal resources and business tools.
- Groq LLM: Semantic understanding of Tunisian Darja.
- Whisper: Voice-to-text transcription.
- PostgreSQL: Persistent workflow checkpointing.
- Human-in-the-Loop: Mandatory human funding review.

## Agent Skills Registry

| Skill | Description | Instructions |
|---|---|---|
| DarjaProposalClustererSkill | Understand and classify citizen proposals | agent/skills/darja-proposal-clusterer/SKILL.md |
| QuadraticFundingMathSkill | Calculate fair municipal funding | agent/skills/quadratic-funding/SKILL.md |
| ZKSoulboundResidencyVoterSkill | Check residency eligibility and register voter nullifiers | agent/skills/zk-soulbound-residency-voter/SKILL.md |

The residency voter skill must only be activated
during an explicit voting operation.

Never register a vote during proposal analysis.

Residency verification must originate from a trusted
and authenticated source.

Local blockchain results are simulations and must
not be presented as genuine zero-knowledge proofs.


## Progressive Context Loading

1. Load the global agent instructions.
2. Discover available skills using their metadata.
3. Load detailed skill instructions only when needed.
4. Execute the corresponding skill or MCP tool.
5. Record the activated skills in the execution trace.

## Business Rules

- Preserve the original citizen proposal.
- Never invent geographic or financial information.
- Treat uncertain duplicates as requiring human review.
- Never exceed the available municipal matching budget.
- Never allocate more funding than the project cost.
- Preserve original calculations before self-correction.
- Limit automatic correction attempts to two.
- Require human approval before simulated funding approval.
- Never release real funds through the demonstration agent.

## Security and Privacy

- Never expose API keys or database passwords.
- Never commit personal audio recordings.
- Use environment variables or secure password prompts.
- Do not claim that residence or blockchain verification
  succeeded unless the corresponding module confirms it.

## Data Transparency

Municipal budgets, unit costs, citizen contributions
and demonstration proposals are simulated.

Human approval currently validates a simulation only.

Backend authentication, real municipal data, ML verification
and blockchain integration must be completed before
production use.

## Testing

Run the standard automated test suite:

    python -m pytest tests/ -v

PostgreSQL integration tests are opt-in.

Do not modify the original professor starter files
without coordinating with the development team.

<!-- Baladiya-Trust - Technical responsibilities: Melek Ferjani -->
