export const meta = {
  name: 'magpie-doc-depth-audit',
  description: 'DEPTH-FIRST per-claim doc audit for a few high-stakes hubs: exhaustive claim ledger (coverage denominators) -> K decorrelated Opus lenses per doc (each a different code entry point, armed with the code-derived role map) -> adversarial refutation of every Critical/Major -> residual-density measurement. REPORTS verified findings; does NOT auto-edit docs.',
  phases: [
    { title: 'Enumerate' },
    { title: 'Audit' },
    { title: 'Verify' },
    { title: 'Measure' },
  ],
}

// ---- args (JSON string from the harness) ----
// args.round   : int (magpie-agent round number, e.g. 55)
// args.docs    : [{ path, label, klass }]   klass in module|cross_module|core
// args.lenses  : optional override of the K decorrelation lenses
// args.paths   : { agentDir, parent, dev, rolemap }  (absolute, machine-local)
const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})
const R = A.round
const DOCS = A.docs || []
// Machine-local checkout roots. Pass via args.paths = {agentDir, parent, dev, rolemap}
// to run on your own clone; the defaults below are PLACEHOLDERS and MUST be overridden.
const P = A.paths || {}
const AGENT_DIR = P.agentDir || '/path/to/magpie/magpie-agent'
const PARENT = P.parent || '/path/to/magpie'
const DEV = P.dev || '/tmp/magpie_develop_ro'   // detached origin/develop worktree (verification truth)
const ROLEMAP = P.rolemap || (AGENT_DIR + '/audit/integrated/depth_rolemap.json')

// VACUITY GUARD -- a misinvocation must FAIL LOUDLY, never emit a clean-looking zero matrix.
// 2026-08-02: this workflow was re-invoked with {scriptPath, resumeFromRunId} and NO args.
// resumeFromRunId replays cached agent() calls but does NOT restore `args`, so DOCS became []
// and R became undefined. Enumerate/Audit/Verify each iterated an empty list, zero audit
// agents were spawned, and the run returned a fully-populated all-zero residual-density
// matrix with denominator 0 -- indistinguishable at a glance from "the corpus is clean".
// A zero-scan MUST error, not read as green. Same class as the check_gams_citations_impl
// crash whose zero findings read as a blind spot for a full round.
if (!DOCS.length) {
  throw new Error('VACUITY GUARD: DOCS is empty -- no docs to audit. args.docs was not supplied. ' +
    'NOTE: resumeFromRunId does NOT restore args; a resume must pass the full args payload again. ' +
    'Expected {round:int, docs:[{path,label,klass}], paths:{agentDir,parent,dev,rolemap}}.')
}
if (R === undefined || R === null) {
  throw new Error('VACUITY GUARD: args.round is unset -- output would be written to round<undefined>_depth.')
}
if (!P.agentDir) {
  throw new Error('VACUITY GUARD: args.paths.agentDir is unset -- AGENT_DIR would fall back to the ' +
    'documented PLACEHOLDER "/path/to/magpie/magpie-agent" and every agent would read a nonexistent tree.')
}

const ARC = AGENT_DIR + '/audit/archive/rounds'
const RUBRIC = AGENT_DIR + '/audit/flywheel_rubric.md'
const VERIFIERS = AGENT_DIR + '/agent/helpers/verifiers.md'

// ---------- shared guard text (reused verbatim from doc_audit_round.workflow.js) ----------
const GREP_GUARD = `CRITICAL grep rules (a verified false-positive source in this repo):
  - A bare 'grep -r' can SILENTLY return empty even when matches exist. Never trust it alone.
  - 'find ... -exec grep {} +' returns EXIT 1 when the final batch has no match, which ABORTS any chained command and silently TRUNCATES output. Run each grep probe as its OWN standalone command (or append '|| true').
  - rg (ripgrep) IS available; prefer 'rg -n PATTERN ${DEV}/modules/' (rg also exits 1 on no-match -> isolate it).
  - ALWAYS cross-check a zero/absence result with a SECOND method AND a POSITIVE CONTROL: grep a known-present sibling token to prove the search works in that dir before concluding 'X is absent'.
  - Co-located names: a module number cited for an ADJACENT parameter on the same doc line is NOT a consumer of THIS parameter (false advisory on module_52.md:291).
  - SOLUTION-LEVEL reads: a module can consume a variable via attributes (NAME.l/.lo/.up/.fx/.m) in presolve/postsolve, invisible to a 'NAME(' grep. Grep BOTH 'NAME(' AND 'NAME.' before concluding consumption (R33: module 32 reads vm_area.l/.lo in presolve.gms:17, invisible to 'vm_area(').
  - DATA-FLOW DIRECTION (serial vs parallel): for any "M_A hands off X to M_B" / "M_B receives X from M_A" / "X flows A->B->C" claim, open BOTH endpoints: confirm whether M_B reads M_A's OUTPUT (genuine serial) OR both read the SAME shared interface var INDEPENDENTLY (PARALLEL, NOT a hand-off). DEFAULT to parallel-not-serial until code proves otherwise (R51: 'M52 routes to M56' was wrong; M56 reads vm_carbon_stock DIRECTLY in q56_emis_pricing_co2, parallel to M52. verifiers.md MANDATE 21).
  - FIND THE PRODUCER before calling any input/parameter MISSING/STALE/SILENTLY-ZERO. A file under modules/*/input/ may be a RUN-TIME product of scripts/ (*.cs* are gitignored, regenerated at run start). Before any such claim grep the WHOLE repo root (rg -n '<switch>' ${PARENT}, incl. scripts/ and .R) and read the accused commit's non-.gms files. R53's Critical was exactly this: every premise TRUE, conclusion FALSE, because scripts/start_functions.R regenerates the .cs3.
A "module does NOT consume X" / "zero consumers" claim is the highest-risk false positive: confirm twice + positive control before calling a documented consumer a phantom, and before adding an 'omitted' consumer confirm it truly references the variable (not a look-alike).`

const MANDATES = `Apply the verifiers.md MANDATEs (read ${VERIFIERS} if unsure), especially:
  - 13 interface-consumer grep (verify producer/consumer SETS against code, list every module);
  - 17 direct vs transitive consumer (a module that reads a var that reads X is NOT a direct consumer of X);
  - 16 citations: full path modules/NN_name/realization/file.gms:LINE, line numbers verified in CURRENT develop;
  - 8 realization-name verification (ls ${DEV}/modules/NN_*/ for real dir names);
  - 3 default-parameter verification (grep the default in code + config/default.cfg);
  - Distinguish DECLARED vs POPULATED vs READ for interface variables (the G2 carbon-stock distinction).`

// This repo is PUBLIC and git history is permanent. Agents are handed ABSOLUTE
// machine paths (args.paths), and R55 showed they echo them straight into their
// reports -- which would bake the local username into public history forever.
// Every report-writing prompt carries this clause.
const PATH_HYGIENE = `PATH HYGIENE (this repo is PUBLIC; git history is permanent): in the REPORT TEXT you write, refer to files by REPO-RELATIVE path only -- 'modules/module_10.md', 'modules/NN_name/realization/file.gms', 'audit/...'. NEVER write an absolute machine path (no '/Users/...', '/home/...', '/p/projects/...') into a report, even when quoting the target path given to you above. Absolute paths leak the local username into permanent public history.`

const ROLEMAP_CLAUSE = `CODE-DERIVED GROUND TRUTH for interface-var attribution: read ${ROLEMAP} (JSON: var -> {declared_in, populated_by[], read_by[]}, computed deterministically from ${DEV} by scripts/check_attribution_omissions.py). For any DECLARED/POPULATED/READ or consumer/producer claim about a vm_/pm_/im_/pcm_/fm_ var, CHECK IT AGAINST THIS MAP FIRST (it is ~0-FNR on this class and kills the correlated-confabulation blind spot). The map is a SUPERSET reference: verify the specific direction (populate vs read) and confirm with a BOTH-endpoints grep before flagging; if the map and your grep disagree, re-grep (both NAME( and NAME.) and trust code, noting the discrepancy.`

function groundTruthClause(doc) {
  if (doc.klass === 'module') {
    return `GROUND TRUTH: MAgPIE code in the develop worktree ${DEV} (NEVER the working tree). For defaults/realizations read ${DEV}/config/default.cfg. Lead with the DEFAULT realization.`
  }
  return `GROUND TRUTH: MAgPIE code in the develop worktree ${DEV}. This doc makes CROSS-MODULE claims (consumer/populator/dependency sets) -> whole-tree greps required; the grep guard is load-bearing.`
}

// ---------- decorrelation lenses (engineer it, don't hope for it) ----------
// Each lens audits the WHOLE doc but ENTERS the code from a different vantage, so the
// K auditors cannot collapse to the same prior. Coverage is the union; the adversarial
// verifier culls the false positives.
const DEFAULT_LENSES = [
  { key: 'declare_populate', focus: `Enter from the DECLARING/POPULATING side: ${DEV}/modules/<owner>/*/declarations.gms and equation LHS / .fx / assignments. Prioritize claims about which module DECLARES or POPULATES each interface var, and the formulas the doc attributes to THIS module's equations (do the equation bodies match the doc's described formula/mechanism?).` },
  { key: 'consumer_read', focus: `Enter from the CONSUMER side: the presolve/postsolve/equation-RHS of modules the doc names as readers, plus a whole-tree grep of BOTH 'NAME(' and 'NAME.' for each interface var. Prioritize READ/consumer SET claims (phantoms AND omissions) and solution-level .l/.lo reads.` },
  { key: 'config_realization', focus: `Enter from ${DEV}/config/default.cfg and the realization directories (ls ${DEV}/modules/NN_*/). Prioritize default-value claims, cfg$gms$* switch behavior, realization NAMES, and which realization is DEFAULT (the doc must lead with the default; a non-default described as active is Critical-prone).` },
  { key: 'citation_formula', focus: `Enter from the exact file:line CITATIONS in the doc. For each, mechanically check: file exists (test -f), line in range (wc -l), and the line contains the claimed token/identifier. Prioritize citation drift (line now points to materially different content) and equation-formula fidelity.` },
  { key: 'mechanism_direction', focus: `Enter from equation BODIES and cross-module data-flow. Prioritize mechanism claims ("MAgPIE models/accounts for X" -> is it CALCULATED/mechanistic or PARAMETERIZED from input data?), causal DIRECTION and serial-vs-parallel hand-offs (open BOTH endpoints; default parallel-not-serial), and set-membership/count claims.` },
]
const LENSES = A.lenses || DEFAULT_LENSES

// ---------- schemas ----------
const SEV = { type: 'string', enum: ['Critical', 'Major', 'Minor', 'Informational'] }
const CLASS_ENUM = ['attribution_declare', 'attribution_populate', 'attribution_read', 'citation', 'formula', 'default_value', 'realization', 'mechanism', 'data_flow_direction', 'set_membership', 'other']

const LEDGER_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['doc', 'total_checkable', 'total_sites', 'by_class', 'notes'],
  properties: {
    doc: { type: 'string' },
    total_checkable: { type: 'integer', description: 'count of DISTINCT load-bearing, code-checkable facts (one entry per fact; restatements pooled -- see the counting unit in the prompt)' },
    total_sites: { type: 'integer', description: 'total assertion sites across the doc (>= total_checkable; a fact restated at 3 places contributes 3 here and 1 to total_checkable)' },
    by_class: {
      type: 'object', additionalProperties: false,
      required: CLASS_ENUM,
      properties: Object.fromEntries(CLASS_ENUM.map(c => [c, { type: 'integer' }])),
    },
    notes: { type: 'string', description: '<=300 chars; MUST state which section classes you excluded from scope' },
  },
}

// ONE classifier, both sides of every rate (2026-08-14, R61 §3's fix): the enumerate agents
// (denominators) and the lens agents (numerators) receive THIS SAME definitions block, so a
// finding's bug_class and the ledger bucket it is rated against share a definition. R61
// measured the cost of not doing this: two per-class cells over 100% and 42% of multi-row
// defect clusters carrying inconsistent bug_class across lenses.
const CLASS_DEFS = `CLASS DEFINITIONS (bucket in the MOST SPECIFIC matching class):
  attribution_declare  - WHICH MODULE DECLARES an interface var (the declarations.gms line).
  attribution_populate - WHICH MODULE POPULATES it (defining =e= equation, assignment, or .fx; per the ratified R59(b) rule, inequalities NEVER populate).
  attribution_read     - WHICH MODULE READS/CONSUMES it (equation membership incl. inequality constraints, presolve/postsolve .l/.lo reads, consumer-set claims).
  citation             - a modules/.../file.gms:LINE reference being accurate.
  formula              - an equation formula / mathematical relationship.
  default_value        - a scalar/parameter default value.
  realization          - a realization name / which realization is default.
  mechanism            - "MAgPIE models/accounts for X" (mechanistic-vs-parameterized).
  data_flow_direction  - A hands off to B / receives from (serial-vs-parallel).
  set_membership       - a set's members / a count / a range.
  other                - any other code-checkable factual claim.`

const DOC_AUDIT_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['doc', 'lens', 'claims_verified', 'bugs', 'deferred', 'report_file', 'summary'],
  properties: {
    doc: { type: 'string' }, lens: { type: 'string' },
    claims_verified: { type: 'integer' },
    bugs: {
      type: 'array',
      items: {
        type: 'object', additionalProperties: false,
        required: ['id', 'severity', 'bug_class', 'doc_line', 'claim_in_doc', 'reality_in_code', 'file_evidence', 'verify_cmd', 'confirmed', 'proposed_fix'],
        properties: {
          id: { type: 'string' }, severity: SEV,
          bug_class: { type: 'string', enum: CLASS_ENUM },
          doc_line: { type: 'string', description: 'e.g. module_10.md:315' },
          claim_in_doc: { type: 'string' }, reality_in_code: { type: 'string' },
          file_evidence: { type: 'string', description: 'develop file:line' },
          verify_cmd: { type: 'string', description: 'exact command run, with its result' },
          confirmed: { type: 'boolean', description: 'true only if reproducible code evidence supports it' },
          proposed_fix: { type: 'string' },
        },
      },
    },
    deferred: { type: 'array', items: { type: 'string' } },
    report_file: { type: 'string' },
    summary: { type: 'string', description: '<=300 chars' },
  },
}

const VERIFY_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['verdicts', 'notes', 'report_file'],
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object', additionalProperties: false,
        required: ['bug_id', 'class', 'citation_ok', 'verdict', 'corrected_claim', 'evidence'],
        properties: {
          bug_id: { type: 'string' },
          class: { type: 'string', enum: ['consumer_set', 'producer_declaration', 'realization_structure', 'formula_or_value', 'mechanism', 'other'] },
          citation_ok: { type: 'boolean', description: 'MECHANICAL: file_evidence exists, line in range, line contains the claimed token' },
          verdict: { type: 'string', enum: ['UPHELD', 'REFUTED', 'CORRECTED', 'CITATION_FAILED', 'NOT_REVIEWABLE'] },
          corrected_claim: { type: 'string', description: 'if CORRECTED: the precise corrected claim; else ""' },
          evidence: { type: 'string', description: 'exact cmds + results: citation check AND (for attribution) BOTH NAME( and NAME. greps + positive control' },
        },
      },
    },
    notes: { type: 'string' }, report_file: { type: 'string' },
  },
}

const MEASURE_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['verdict', 'reasoning', 'expected_corpus_criticals', 'recommendation', 'report_file'],
  properties: {
    verdict: { type: 'string', enum: ['GO', 'NO_GO', 'TARGETED_ONLY'] },
    reasoning: { type: 'string' },
    expected_corpus_criticals: { type: 'string', description: 'extrapolation from hub density + how derived' },
    recommendation: { type: 'string' },
    report_file: { type: 'string' },
  },
}

// ---------- prompts ----------
function enumeratePrompt(doc) {
  return `You are a claim EXTRACTOR for a depth-first documentation audit. Do NOT verify anything against code — only ENUMERATE and COUNT.

TARGET DOC: ${AGENT_DIR}/${doc.path}

COUNTING UNIT — fixed by decision 2026-08-14 (D1). Do NOT improvise your own policy; prior
rounds let each agent pick and their denominators became mutually incomparable (213 vs 108 on
same-length docs; a 371-vs-193 occurrence-vs-fact split on one doc).
  - ONE ENTRY PER DISTINCT CODE FACT. A fact restated in several places is ONE fact with
    several SITES: it contributes 1 to total_checkable and its by_class bucket, and one per
    occurrence to total_sites.
  - Two assertions are DIFFERENT facts iff they differ in any checkable particular (value,
    set member, module, direction, cited file:line target). Otherwise they are restatements.
  - SCOPE by CONTENT TYPE, never by section number or heading. Include any statement a
    read/grep of the GAMS tree could confirm or refute, WHEREVER it appears — including
    inside testing checklists, config recipes, warnings and advisory prose. Exclude only
    sentences with no code-checkable content (pure advice, rationale, hypotheticals). Never
    drop a whole section; scope sentence by sentence.

${CLASS_DEFS}

OUTPUT DISCIPLINE (a prior enumerate agent DIED on the 64,000 output-token ceiling and its
doc entered Audit with no denominator): do NOT list every fact in your reply; tally as you
read. Your notes field states, in <=300 chars, the dedup you applied and any content you
judged out of scope.

PERSIST FIRST: before returning, write your complete ledger JSON (exactly the object you
will return) to ${ARC}/round${R}_depth/_ledger_${doc.label}.json (create directories if
needed). Repo-relative paths ONLY inside that file — this repo is public and absolute
machine paths have leaked through agent echoes before. Then return the schema.
total_checkable = sum of by_class. This is the COVERAGE DENOMINATOR for the measurement —
be thorough and honest, not conservative.`
}

function lensAuditPrompt(doc, lens) {
  return `You are an ADVERSARIAL depth-first documentation auditor (lens: ${lens.key}) for the MAgPIE-agent. Audit ONE whole doc against code and report every code-verifiable error. Other auditors cover other vantages; YOUR decorrelation job is the lens below — but report ANY bug you find, not only lens-matching ones.

TARGET DOC: ${AGENT_DIR}/${doc.path}
${groundTruthClause(doc)}

YOUR LENS (${lens.key}): ${lens.focus}

${ROLEMAP_CLAUSE}

Read the rubric ${RUBRIC} for severity tiers and bug classes. Wrong consumer/populator SETS and inverted/false defaults are Critical-prone; citation drift to materially-different content is Major.

${CLASS_DEFS}
Your bug_class MUST use these definitions — they are the SAME definitions the coverage
ledger (your denominator) was bucketed with. A finding classified loosely lands in a class
whose denominator never counted the claim, which is how a prior round produced per-class
rates over 100%.

${MANDATES}

${GREP_GUARD}

METHOD:
1. Read the full target doc. Through your lens, enumerate the load-bearing code-checkable claims and verify EACH against ground truth. For attribution, check the role map FIRST, then confirm the direction with a BOTH-endpoints grep.
2. For every discrepancy record a bug: severity, bug_class (use the enum), exact doc quote + doc_line (${doc.label}:NN), reality_in_code, file_evidence (develop file:line), the exact verify_cmd WITH its result, confirmed (true ONLY with reproducible evidence), precise proposed_fix.
3. Anything you cannot verify or are unsure about -> one-line note in "deferred" (do NOT invent a bug; do NOT propose an edit). FALSE POSITIVES ARE WORSE THAN MISSES.

${PATH_HYGIENE}

OUTPUT: write your full report to ${ARC}/round${R}_depth/${doc.label}__${lens.key}.md and return the schema (summary <=300 chars; lens="${lens.key}").`
}

function verifyPrompt(doc, bugs) {
  return `You are an ADVERSARIAL VERIFIER (highest capability) for a depth-first doc audit. For EVERY bug below, FIRST run a MECHANICAL citation check, then adversarially adjudicate. DEFAULT TO SKEPTICISM. Auditors over/under-count sets and CONFABULATE non-default realization structure; these confabulations are CORRELATED across LLM agents, so your only reliable tool is MECHANICAL verification (test -f, wc -l, read the exact line, isolated grep + positive control) — NOT recall.

TARGET DOC: ${AGENT_DIR}/${doc.path}
${groundTruthClause(doc)}
${ROLEMAP_CLAUSE}

${GREP_GUARD}

BUGS TO VERIFY (deduped across lenses; 'cluster' marks primary-line CANDIDATE duplicates):
${JSON.stringify(bugs.map(b => ({ id: b.id, severity: b.severity, bug_class: b.bug_class, doc_line: b.doc_line, cluster: b.cluster, cluster_n: b.cluster_n, claim_in_doc: b.claim_in_doc, reality_in_code: b.reality_in_code, file_evidence: b.file_evidence, proposed_fix: b.proposed_fix })), null, 1)}

DUPLICATE ADJUDICATION (your call is ground truth): bugs sharing a 'cluster' value were
grouped mechanically by primary doc line. For EVERY such group, and for any duplicates the
clustering missed (a multi-site defect can lead with different sites in different rows),
state explicitly in your report which bug ids are ONE defect and which are DISTINCT. The
mechanical key is a proxy measured to both over-merge (two distinct defects on one line) and
under-merge; your explicit duplicate calls are what the measurement's defect-level numerator
is built from, so make them complete -- every id appears in exactly one stated group.

For EACH bug:
STEP A - MECHANICAL CITATION CHECK: for file_evidence and any file:line in proposed_fix, run test -f, wc -l, and read the exact line (does it contain the claimed token?). If the file is absent / line out of range / line lacks the content -> citation_ok=false, verdict=CITATION_FAILED. Record exact cmds+results in evidence.
STEP B - CLASSIFY 'class' (consumer_set | producer_declaration | realization_structure | formula_or_value | mechanism | other).
STEP C - ADJUDICATE (only if citation_ok=true):
  - consumer_set / producer_declaration: INDEPENDENTLY re-derive the true set from ${DEV} (role map + BOTH 'NAME(' and 'NAME.' greps + positive control + direct-vs-transitive). UPHELD / REFUTED / CORRECTED (corrected_claim = the precise claim to apply).
  - realization_structure: read the SPECIFIC realization's actual files (ls, wc -l, read the cited equations.gms). UPHELD / REFUTED / CORRECTED.
  - formula_or_value / mechanism: re-derive from the equation body / parameter source; for mechanism apply the parameterized-vs-mechanistic 3-check. UPHELD / REFUTED / CORRECTED.
  - other: NOT_REVIEWABLE.
Default to REFUTED / CORRECTED / CITATION_FAILED whenever the auditor's evidence does not reproduce. A false finding that looks freshly-verified is worse than a miss.

${PATH_HYGIENE}

OUTPUT: write full verification to ${ARC}/round${R}_depth/verify__${doc.label}.md; return the schema (notes <=300 chars).`
}

// Rewritten 2026-08-02. The previous version carried three defects that fed every measure
// agent a false frame, which is the correlated-confabulation failure mode with the shared
// prior supplied by the instrument itself:
//   1. It hard-coded R55's doc set ("3 hub docs: M10 land, M52 carbon, M56 ghg_policy")
//      regardless of what the round actually audited.
//   2. It asserted "the hubs are highest-centrality -> an UPPER-BOUND sample of corpus bug
//      density". This project's own data INVERTS that: R55 measured 5.6% on the 3 MOST-
//      audited hubs, R58 7.7% on stale hubs, R60 19-32% on a never-depth-audited doc. Audit
//      ATTENTION drives measured density down, so hubs are a LOWER bound.
//   3. It cited "the 2026-06-29 wide-net 9.52 pass" as a baseline. No round record carries
//      that date (nearest is R52, 2026-06-28), and AGENT.md documents 9.52 as the project's
//      canonical unmeasured number -- one prose sentence later cited 35 times across 14
//      files as if corroborated. An instrument must not hard-code that as a premise.
// The output filename is also per-round-and-doc-set now: a fixed MEASUREMENT.md meant a
// second block silently overwrote the first block's report.
function measurePrompt(matrix, perDoc) {
  // liveDocs, not DOCS: an aborted-at-Enumerate doc was NOT audited and must not be
  // presented to the synthesizer as if it were (it appears in validity instead).
  const labels = liveDocs.map(d => `${d.label} [${d.klass}]`).join(', ')
  const slug = liveDocs.map(d => d.label).join('+').slice(0, 80)
  return `You are the MEASUREMENT synthesizer for a depth-first doc-accuracy audit.

DOCS ACTUALLY AUDITED THIS RUN (${liveDocs.length}): ${labels}
Reason about THESE docs only. Do not assume they are hubs, central, stale, or representative
of anything; their selection is stated in the round record, not inferable from this prompt.

The matrix was computed deterministically from findings where only UPHELD/CORRECTED survive,
against claim-ledger denominators.

RESIDUAL-DENSITY MATRIX (confirmed bugs / claims-checked, per class x severity, per doc + pooled):
${JSON.stringify(matrix, null, 1)}

PER-DOC DETAIL (ledger totals, verified counts, refuted/corrected/citation-failed):
${JSON.stringify(perDoc, null, 1)}

MEASURED PRIORS from earlier rounds -- context, NOT a rule to apply:
  R55  3 most-audited hub docs   498 claims  28 confirmed  5.6%   1 Critical
  R58  3 stale hub docs          595 claims  46 confirmed  7.7%   7 Criticals
  R60  module_34, never audited  114 claims  22-37         19-32% 6 Criticals
The gradient runs OPPOSITE to centrality: the more a doc has been audited, the lower its
measured residual. Treat a hub result as a FLOOR on corpus density, never a ceiling. The
R55-vs-R58 comparison is additionally confounded (imposed vs open-ended taxonomy).

WHAT TO REPORT
  - Defect rate PER CLAIM, per class and per doc, each with a 95% interval. Never pool
    across docs whose lens coverage differs, and never report a share-of-findings as a rate.
  - State the coverage denominator for every cell. A rate whose numerator came from partial
    lens coverage against a full ledger denominator is biased downward -- say so and refuse it.
  - Report the attribution classes SEPARATELY, and note they must NEVER be relayed as, or
    alongside, an answer-quality score.
  - If a criterion cannot be evaluated on the data present, return UNDECIDED and state the n
    that would decide it. UNDECIDED is a correct answer; a verdict on a straddling interval
    is not.
  - Any extrapolation to the wider corpus must name every inherited numerator it rests on and
    carry its interval. If it rests on a single event, say that in the same sentence.

${PATH_HYGIENE}

OUTPUT: write the full report to ${ARC}/round${R}_depth/MEASUREMENT_${slug}.md; return the schema.`
}

// ---------- helpers ----------
function normClaim(b) {
  return `${(b.doc_line || '').trim()}::${(b.claim_in_doc || '').trim().slice(0, 80).toLowerCase()}`
}

// CODEFACT_KEY_BEGIN  (extracted verbatim by audit/tools/test_codefact_dedup.js -- keep the markers)
// A SECOND, REPORTING-ONLY grouping. One defect = one code fact, however many doc sites,
// lenses or phrasings surfaced it. normClaim() keys on claim PROSE and is scoped PER DOC,
// so it cannot collapse (a) several phrasings of one defect at one doc line, or (b) one
// code fact documented in two different docs -- the two double counts R55's verification
// pass had to retire by hand (round55_depth/MEASUREMENT.md:65-79).
//
// This does NOT replace normClaim. Keyed on evidence alone it would over-merge two
// genuinely distinct defects that happen to cite the same file, so the run reports BOTH:
//   findings          = normClaim groups   (upper bound; over-counts duplicates)
//   distinct_defects  = codeFactKey groups (lower bound; may over-merge)
//   doc_sites         = distinct doc_line values
// Carry the range. A point estimate off either key alone is the failure mode this exists
// to prevent.
function codeFactKey(b) {
  const ev = String(b.file_evidence || b.evidence || '')
  // First cited source path, line numbers stripped: 'modules/14_yields/x/presolve.gms:66' -> '.../presolve.gms'
  const m = ev.match(/((?:modules|core|config|scripts)\/[A-Za-z0-9_./-]*\.(?:gms|cfg|R|csv))/)
  const path = m ? m[1] : `NOEVIDENCE::${String(b.doc_line || '').trim()}`
  return `${path}::${(b.bug_class || 'other').trim()}`
}
// CODEFACT_KEY_END

// ---------- run ----------
log(`Depth-first R${R}: ${DOCS.length} docs x ${LENSES.length} lenses. Ground-truth role map: ${ROLEMAP}`)

phase('Enumerate')
const ledgers = await parallel(DOCS.map((doc) => async () =>
  agent(enumeratePrompt(doc), { label: `ledger:${doc.label}`, phase: 'Enumerate', model: 'sonnet', schema: LEDGER_SCHEMA }).catch(() => null)
))
const ledgerByLabel = {}
DOCS.forEach((d, i) => { ledgerByLabel[d.label] = ledgers[i] })

// NULL-LEDGER ABORT (2026-08-14, R62 stage-1 fix). A doc whose enumerate died must NOT
// proceed: module_38's agent hit the 64k output-token ceiling, `.catch(() => null)`
// swallowed it, and 8+ Opus lens agents ran against a doc with NO denominator, yielding
// total_checkable:0 downstream. The vacuity guard covers an empty DOC LIST; this covers a
// null LEDGER. Aborted docs are named in validity and cost nothing further.
const deadDocs = DOCS.filter(d => !ledgerByLabel[d.label])
deadDocs.forEach(d => log(`!! NULL-LEDGER ABORT ${d.label}: enumerate returned no ledger -- doc EXCLUDED from Audit/Verify/Measure (it has no denominator). Fix the enumerate failure and re-run; no Opus lens will be spent on it.`))
const liveDocs = DOCS.filter(d => ledgerByLabel[d.label])
if (!liveDocs.length) throw new Error('NULL-LEDGER ABORT: every enumerate failed -- nothing to audit.')

phase('Audit')
// For each doc, run K decorrelated Opus lenses (all in one flat parallel pool).
const auditJobs = []
liveDocs.forEach((doc) => LENSES.forEach((lens) => {
  auditJobs.push({ doc, lens })
}))
const audits = await parallel(auditJobs.map((j) => async () =>
  agent(lensAuditPrompt(j.doc, j.lens), { label: `audit:${j.doc.label}:${j.lens.key}`, phase: 'Audit', model: 'opus', schema: DOC_AUDIT_SCHEMA })
    .then(r => (r ? { ...r, _label: j.doc.label } : null))
    .catch(() => null)
))

// Dedup bugs per doc across lenses (union coverage, single verification per unique claim).
const bugsByDoc = {}
liveDocs.forEach(d => { bugsByDoc[d.label] = {} })
audits.filter(Boolean).forEach(a => {
  const label = a._label
  ;(a.bugs || []).filter(b => b && b.confirmed).forEach(b => {
    const k = normClaim(b)
    if (!bugsByDoc[label][k]) bugsByDoc[label][k] = { ...b, id: `${label}:${Object.keys(bugsByDoc[label]).length + 1}`, lenses: [a.lens] }
    else bugsByDoc[label][k].lenses.push(a.lens)
  })
})

// PRIMARY-LINE CLUSTER ANNOTATION (2026-08-14, R61 §2's fix -- annotate, do not merge).
// normClaim keys on prose, so one defect filed by 5 lenses with 5 phrasings survives as up
// to 5 rows (R61: 136 rows = 69 defects, 2.0x pooled). Cluster candidates on the FIRST line
// number in doc_line (the primary range; "(also ...)" tails ignored by construction). The
// clusters are CANDIDATES handed to the refuter, never auto-merged: measured against the
// verify agents' own duplicate calls, this key both over-merges (two distinct defects on one
// line: module_35:991) and under-merges (a four-site defect whose rows lead with different
// sites: module_59 :19/:28/:38 vs :50), so the refuter's call is ground truth and every
// pre-registration must name which numerator convention it will score.
liveDocs.forEach(d => {
  const byLine = {}
  Object.values(bugsByDoc[d.label]).forEach(b => {
    const m = String(b.doc_line || '').match(/:(\d+)/)
    const key = m ? `${d.label}@${m[1]}` : `${d.label}@?${b.id}`
    ;(byLine[key] = byLine[key] || []).push(b)
  })
  Object.entries(byLine).forEach(([key, bs]) => bs.forEach(b => { b.cluster = key; b.cluster_n = bs.length }))
})

// ---------- STRUCTURED CHECKPOINT, per doc, BEFORE the expensive Verify phase ----------
// 2026-08-02: a mid-run cap left 21 lens REPORTS on disk but only 18 structured returns, so
// water_balance had 5/5 complete reports that were unusable as data -- the structured tally
// only materialised in the final return value, which never arrived. Reports are prose;
// prose cannot be re-merged into a rate without changing substrate. Persist the STRUCTURE
// as soon as it exists, so a cap costs the remaining agents and nothing already earned.
// Same principle as disk-first reports, applied to the data rather than the narrative.
// The workflow script itself has NO filesystem access, so the write goes through one cheap
// agent. Only the STRUCTURE needed to recompute rates is checkpointed (ids, severities,
// classes, doc_line, first evidence path) -- the full prose already lives in the per-lens
// reports, and duplicating it here would make the prompt fragile.
const CKPT = `${ARC}/round${R}_depth/_checkpoint_audits.json`
const ckpt = {
  round: R,
  docs: DOCS.map(d => ({ label: d.label, klass: d.klass })),
  docs_aborted_null_ledger: deadDocs.map(d => d.label),
  lens_coverage: Object.fromEntries(liveDocs.map(d => [d.label, audits.filter(a => a && a._label === d.label).map(a => a.lens)])),
  ledgers: Object.fromEntries(liveDocs.map(d => [d.label, { total_checkable: ledgerByLabel[d.label].total_checkable, total_sites: ledgerByLabel[d.label].total_sites, by_class: ledgerByLabel[d.label].by_class }])),
  bugs_by_doc: Object.fromEntries(liveDocs.map(d => [d.label, Object.values(bugsByDoc[d.label]).map(b => ({
    id: b.id, severity: b.severity, bug_class: b.bug_class, doc_line: b.doc_line,
    evidence: String(b.file_evidence || '').slice(0, 200), lenses: b.lenses,
    cluster: b.cluster, cluster_n: b.cluster_n,
  }))])),
  NOTE: 'PRE-VERIFY CHECKPOINT. Auditor-confirmed, NOT adversarially refuted -- Critical/Major are below this project\'s bar until a refuter verdict exists. Written before Verify so a rate-limit cap cannot destroy structured findings that already cost full price.',
}
await agent(
  `Write EXACTLY the following JSON to ${CKPT}, byte for byte, with no commentary, no reformatting and no added fields. Create the directory if needed. Then reply with only the number of bytes written.\n\n${JSON.stringify(ckpt, null, 1)}`,
  { label: 'checkpoint', phase: 'Audit', model: 'haiku' },
).catch(e => log(`CHECKPOINT WRITE FAILED (findings survive only as prose reports): ${e && e.message}`))

phase('Verify')
// Adversarially refute every Critical/Major (cap per doc to bound cost); Minor/Info pass through unverified but are NOT counted as confirmed in the density.
const verifyByDoc = await parallel(liveDocs.map((doc) => async () => {
  const all = Object.values(bugsByDoc[doc.label])
  const toVerify = all.filter(b => b.severity === 'Critical' || b.severity === 'Major').slice(0, 30)
  if (!toVerify.length) return { label: doc.label, verdicts: [] }
  const v = await agent(verifyPrompt(doc, toVerify), { label: `verify:${doc.label}`, phase: 'Verify', model: 'opus', schema: VERIFY_SCHEMA }).catch(() => null)
  return { label: doc.label, verdicts: (v && v.verdicts) || [], report_file: v && v.report_file }
}))
const verdictByBug = {}
verifyByDoc.forEach(vd => (vd.verdicts || []).forEach(v => { verdictByBug[v.bug_id] = v }))

// ---------- compute the residual-density matrix (JS; deterministic) ----------
const SURVIVE = new Set(['UPHELD', 'CORRECTED'])
// PARTIAL-RUN ACCOUNTING (added 2026-08-02). isConfirmed() drops any Critical/Major that has
// no refuter verdict. That is CORRECT when the refuter ran and refuted; it is CATASTROPHIC
// when the refuter never ran, because the matrix then reports Critical:0 / Major:0 in every
// cell -- which reads as "no serious defects" when it means "the refutation phase died".
// R60 hit exactly this: 0 of 9 refuters ran (monthly spend limit) and 122 Critical/Major
// findings were silently zeroed. Count the drops explicitly so the run cannot hide them.
let droppedNoVerdict = 0
function isConfirmed(b) {
  if (b.severity === 'Critical' || b.severity === 'Major') {
    const v = verdictByBug[b.id]
    if (!v) { droppedNoVerdict += 1; return false }   // NOT refuted -- unadjudicated, and counted
    return SURVIVE.has(v.verdict)                      // Crit/Major MUST survive refutation
  }
  return true  // Minor/Info: auditor-confirmed, not adversarially re-checked
}
const emptyCell = () => ({ Critical: 0, Major: 0, Minor: 0, Informational: 0 })
const matrix = { pooled: { by_class: {}, denominator: { total: 0, by_class: {} } }, per_doc: {} }
CLASS_ENUM.forEach(c => { matrix.pooled.by_class[c] = emptyCell(); matrix.pooled.denominator.by_class[c] = 0 })

const perDoc = liveDocs.map(doc => {
  const led = ledgerByLabel[doc.label] || { total_checkable: 0, by_class: {} }
  const bugs = Object.values(bugsByDoc[doc.label])
  const confirmed = bugs.filter(isConfirmed)
  const cell = {}; CLASS_ENUM.forEach(c => cell[c] = emptyCell())
  confirmed.forEach(b => {
    const c = CLASS_ENUM.includes(b.bug_class) ? b.bug_class : 'other'
    cell[c][b.severity] = (cell[c][b.severity] || 0) + 1
    matrix.pooled.by_class[c][b.severity] += 1
  })
  CLASS_ENUM.forEach(c => {
    const d = (led.by_class && led.by_class[c]) || 0
    matrix.pooled.denominator.by_class[c] += d
  })
  matrix.pooled.denominator.total += led.total_checkable || 0
  const vd = verifyByDoc.find(v => v.label === doc.label) || { verdicts: [] }
  matrix.per_doc[doc.label] = { by_class: cell, denominator: led.by_class || {}, total_checkable: led.total_checkable || 0 }
  return {
    label: doc.label,
    total_checkable: led.total_checkable || 0,
    confirmed_total: confirmed.length,
    confirmed_critical: confirmed.filter(b => b.severity === 'Critical').length,
    confirmed_major: confirmed.filter(b => b.severity === 'Major').length,
    attribution_omissions: confirmed.filter(b => b.bug_class && b.bug_class.startsWith('attribution')).length,
    refuted: (vd.verdicts || []).filter(v => v.verdict === 'REFUTED').length,
    corrected: (vd.verdicts || []).filter(v => v.verdict === 'CORRECTED').length,
    citation_failed: (vd.verdicts || []).filter(v => v.verdict === 'CITATION_FAILED').length,
    dropped_lenses: LENSES.length - audits.filter(a => a && a._label === doc.label).length,
    confirmed_bugs: confirmed.map(b => ({ id: b.id, severity: b.severity, bug_class: b.bug_class, doc_line: b.doc_line, claim: b.claim_in_doc, reality: b.reality_in_code, evidence: b.file_evidence, fix: b.proposed_fix, lenses: b.lenses })),
  }
})

// ---------- code-fact dedup, ACROSS docs (reporting only; see codeFactKey) ----------
// The prose key above is scoped per doc, so a single code fact documented in two docs
// survives as two findings. Group the whole confirmed set once more, globally.
const allConfirmed = perDoc.flatMap(d => d.confirmed_bugs)
const factGroups = {}
allConfirmed.forEach(b => {
  const k = codeFactKey(b)
  ;(factGroups[k] = factGroups[k] || []).push(b)
})
const crossDocGroups = Object.entries(factGroups)
  .map(([k, bs]) => ({ key: k, n: bs.length, ids: bs.map(b => b.id), doc_lines: [...new Set(bs.map(b => b.doc_line))] }))
  .filter(g => g.n > 1)
  .sort((a, b) => b.n - a.n)
const dedup = {
  findings: allConfirmed.length,                                   // prose key: UPPER bound
  distinct_defects: Object.keys(factGroups).length,                // code-fact key: LOWER bound
  doc_sites: new Set(allConfirmed.map(b => b.doc_line)).size,
  merged_groups: crossDocGroups,
  cross_doc_merges: crossDocGroups.filter(g => g.doc_lines.length > 1).length,
  NOTE: 'findings and distinct_defects BRACKET the true count; the prose key over-counts phrasings, the code-fact key can over-merge two defects citing one file. Quote the range, never one endpoint. Control: audit/tools/test_codefact_dedup.js',
}
log(`dedup: ${dedup.findings} findings -> ${dedup.distinct_defects} distinct defects across ${dedup.doc_sites} doc sites (${dedup.cross_doc_merges} cross-doc merges)`)

// ---------- VALIDITY BLOCK: a partial run must not read as a measurement ----------
// Coverage is a precondition for a rate, not a footnote. Every number above is computed over
// whatever agents happened to return, while the DENOMINATOR comes from the ledgers, which
// nearly always succeed (they are cheap and run first). A partial run therefore produces a
// FULL denominator against a PARTIAL numerator and understates density by construction.
const lensesByDoc = {}
liveDocs.forEach(d => { lensesByDoc[d.label] = audits.filter(a => a && a._label === d.label).length })
const incompleteDocs = liveDocs.filter(d => lensesByDoc[d.label] < LENSES.length).map(d => d.label)
const refutersRun = verifyByDoc.filter(v => (v.verdicts || []).length > 0 || v.report_file).length
const armsCovered = [...new Set(liveDocs.filter(d => lensesByDoc[d.label] === LENSES.length).map(d => d.klass))]
const validity = {
  reportable: incompleteDocs.length === 0 && droppedNoVerdict === 0 && deadDocs.length === 0,
  lenses_expected: liveDocs.length * LENSES.length,
  lenses_returned: audits.filter(Boolean).length,
  docs_aborted_null_ledger: deadDocs.map(d => d.label),
  docs_with_full_lens_coverage: liveDocs.length - incompleteDocs.length,
  docs_incomplete: incompleteDocs,
  refuters_run: refutersRun,
  refuters_expected: liveDocs.length,
  crit_major_dropped_unadjudicated: droppedNoVerdict,
  arms_with_full_coverage: armsCovered,
  WARNING: null,
}
if (!validity.reportable) {
  validity.WARNING =
    'PARTIAL RUN -- THE MATRIX IS NOT A MEASUREMENT. ' +
    (deadDocs.length ? `${deadDocs.length} doc(s) ABORTED at Enumerate with a null ledger (${deadDocs.map(d => d.label).join(', ')}) and are ABSENT from every cell -- the round did not measure its full pre-registered draw. ` : '') +
    `${droppedNoVerdict} Critical/Major finding(s) were dropped for lack of a refuter verdict, so ` +
    'Critical/Major cells read 0 because refutation did not run, NOT because none were found. ' +
    `${incompleteDocs.length} doc(s) have partial lens coverage while their FULL ledger denominator is ` +
    'still counted, biasing every rate DOWNWARD. Rate only the docs listed as fully covered, mark ' +
    'findings UNREFUTED (below this project\'s confirmation bar), and if an arm has no fully covered ' +
    'doc, that arm is UNMEASURED -- no cross-arm comparison is available at any confidence.'
  log('!! ' + validity.WARNING)
}

phase('Measure')
const measure = await agent(measurePrompt(matrix, perDoc.map(d => ({ ...d, confirmed_bugs: undefined }))) +
  (validity.reportable ? '' : `\n\n!! VALIDITY: ${validity.WARNING || `${deadDocs.length} doc(s) were ABORTED at Enumerate (null ledger) and are absent from every number above.`}\nFully covered docs ONLY: ${liveDocs.filter(d => lensesByDoc[d.label] === LENSES.length).map(d => d.label).join(', ') || 'NONE'}. Return verdict UNDECIDED unless every pre-registered criterion can be evaluated on fully covered docs alone.`),
  { label: 'measure', phase: 'Measure', model: 'opus', schema: MEASURE_SCHEMA }).catch(() => null)

return {
  round: R,
  docs: DOCS.map(d => d.label),                                       // the pre-registered draw
  docs_audited: liveDocs.map(d => d.label),                           // the docs every number covers
  doc_klass: Object.fromEntries(DOCS.map(d => [d.label, d.klass])),   // locus arm, for post-hoc aggregation
  lenses: LENSES.map(l => l.key),
  matrix,
  validity,          // READ THIS FIRST -- if reportable:false the matrix is not a measurement
  per_doc: perDoc,
  dedup,
  measurement: measure,
  totals: {
    confirmed: perDoc.reduce((n, d) => n + d.confirmed_total, 0),
    critical: perDoc.reduce((n, d) => n + d.confirmed_critical, 0),
    major: perDoc.reduce((n, d) => n + d.confirmed_major, 0),
    refuted: perDoc.reduce((n, d) => n + d.refuted, 0),
    citation_failed: perDoc.reduce((n, d) => n + d.citation_failed, 0),
  },
}
