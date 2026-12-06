# GH11.1 migration milestones

Updated: 2026-12-06. Overall: **NO-GO for production migration**.
PR #551 merged as `96cae98fb652660f3719b4bf7a844bd70566408e`.
The 2026-12-05 header recorded it as open and unmerged; that was the status
before integration. This status correction does not change the original seven
milestones, recorded acceptance evidence or tested revisions. No production
deployment is established by the merge; UK production and GH8 changes are not
authorized here. Each milestone requires recorded evidence; a green test alone
does not establish physical-phone behaviour or production readiness.

## Delivery scope correction — 26 November 2026

The original seven milestones below remain the delivery plan. The later origin,
index, tile, import-provenance and binary-membership investigations were additional
supporting research, not new original TODOs or automatic Milestone 3 exit criteria.
They produced useful bounded evidence, but none closed the four full UK application
acceptance rows. They should have been tracked separately rather than repeatedly
presented as the next Milestone 3 delivery step. More passing tests do not by
themselves mean another delivery milestone is complete.

| Original milestone | Current honest status |
| --- | --- |
| 1. Prototype evidence review | Complete within the recorded self-review scope |
| 2. Isolated application connection | Complete for registered-case preview; operator/phone selected-case evidence only |
| 3. Mandatory rules across the app | In progress; four original full UK acceptance rows remain open |
| 4. Expanded hazard and route coverage | Pending; supporting diagnostics exist, general coverage/association proof does not |
| 5. VPS2 performance | Selected UK latency and two-client observation recorded; broader resource/capacity targets remain open |
| 6. Pixel 6 / Android 14 acceptance | Optimized selected-preview phone checklist complete; updated full application/navigation acceptance pending |
| 7. Migration and rollback rehearsal | Pending; no production migration authorized |

**Priority reset:** pause further standalone index/boundary/decoder research. Keep
that code and its limitations for Milestone 4; do not delete it or treat it as
navigation authority. A confirmed app defect or an explicitly scoped Milestone 4
acceptance requirement can justify resuming it. No safety requirement, original
unchecked row or deployment gate is waived by this scheduling correction. Unknown
mandatory compliance must still refuse; positive guidance remains blocked.

**Completed bounded slice: Milestone 3, first open row (Start/selection/replacement).**
See [UK_CALCULATE_ACCEPTANCE.md](UK_CALCULATE_ACCEPTANCE.md): normal UK Calculate
now reaches real synthetic GH11 Java through an explicit test-only connection,
displays its preview, refuses Start and preserves a synthetic active journey
against selection/reroute/Calculate replacement. The complete-request metadata
rejection and dropped preview restrictions found by this acceptance are corrected.
This is PASS within the registered synthetic scope, not completion of the whole
row or authorization for navigation/deployment. Milestone 3 remains PARTIAL.

Original acceptance scope (retained for review):
Exercise the normal UK Calculate/request/response/display path against the actual
isolated GH11 registered-fixture backend, then the actual Start/selection refusal
and failed-replacement preservation gates. Use a disposable, normally booted UK
page, synthetic accepted origin/identity and explicit test-only connection. Keep
production `/api/route`, GH8, browser storage and navigation permissions unchanged.
Unsupported rules/requests must refuse without fallback; supported registered
preview work must actually reach Java, not be replaced with a mock response.

Evidence that motivated this priority: `routing-request.js:buildCalculateRouteFetchPlan`
still selects `/api/route`; `isolated_viewer.js` uses `/api/prototype/app-route`.
`UK_HOST_BOOT.md` describes a context connector, not route-generation wiring, and
`ACTIVE_JOURNEY_ACCEPTANCE.md` records that the full UK lab blocks route HTTP calls
and requires their count to remain zero. Thus green host/refusal tests do not yet
establish the complete UK Calculate-to-GH11 connection.

This first slice must report the exact supported cases and any concrete blocker;
it cannot close the whole row through a standalone preview or grant positive GH11
guidance. Then address the remaining original rows in order: every alternative/leg
and ordered-stop/reroute settings; complete request/cache/selection binding; actual
saved-journey restore/outage/race/fallback behaviour. Do not automatically turn an
unverified general-proof question into another serial Milestone 3 prerequisite.
**Second bounded slice:** [UK_ALTERNATIVES_LEGS_ACCEPTANCE.md](UK_ALTERNATIVES_LEGS_ACCEPTANCE.md)
extends full UK Calculate to native three/two/one/zero candidate cases and three
ordered pass-through legs. Every selected alternative retains settings/bindings,
mounts its geometry and refuses Start; malformed third-candidate/last-leg output
cannot partially publish. Timed stops and optimization remain unsupported and
must refuse before Java, rather than being silently converted or disabled. The
general alternatives/multi-stop row remains PARTIAL; no deployment/navigation
authority or complete preference implementation is claimed.

**Third bounded slice:** [UK_CACHE_SELECTION_ACCEPTANCE.md](UK_CACHE_SELECTION_ACCEPTANCE.md)
exercises normal UK Calculate over disposable HTTPS with the actual separate
capability cache. Identical requests revalidate raw evidence; changed settings,
origin and ordered visits do not alias it. Each graph/source/policy mismatch and
an unsupported mandatory rule refuse before reuse. Separate browsers have separate
capabilities, and corrupted cached evidence refuses without Java fallback. Old
inspection selections retain their old binding; they do not gain navigation.

**Fourth bounded slice:** [UK_SAVED_RECOVERY_ACCEPTANCE.md](UK_SAVED_RECOVERY_ACCEPTANCE.md)
covers actual device save/reload/offline inspection, restored Start refusal,
transport/engine faults, rejection of a legacy envelope, delayed-response policy
changes, superseded requests and bounded map readiness. It fixes saved preview
restriction loss, selected-duration persistence and the reproduced temporary
map-readiness commit race. Earlier CI failed the cache UI commit; subsequent
committed-head checks must validate these fixes independently.

**Next:** review the original Milestone 3 exit criteria and remaining implementation
gaps against these four registered full-page slices. Keep positive navigation
disabled. The broad rows remain PARTIAL outside their registered synthetic scope;
timed stops, optimization, arbitrary journeys, general hazard/legal proof, real
devices and deployment are not established. No gate is waived, and no new serial
index/import research is implied.

**Exit review and next adapter step — 27 November:** all four registered full-page
slices passed on `4c2750b0` with all eight GitHub checks green. This closes their
bounded acceptance work, not the broad Milestone 3 rows. General request parsing
is now separated from operator-registered execution eligibility; see
[APP_REQUEST_BRIDGE.md](APP_REQUEST_BRIDGE.md). Arbitrary normalized coordinates
still refuse at preflight/calculation/restore before Java or cache reuse. The
remaining general execution adapter requires trusted association/coverage inputs
(Milestone 4 dependency), plus explicit stop/optimization semantics; normalization
alone cannot grant them. No additional index research or deployment is implied.

**Stop semantics review — 27 November:**
[STOP_SEMANTICS_REVIEW.md](STOP_SEMANTICS_REVIEW.md) traces the app's explicit
stopping/dwell contract against the runner's pass-through-only implementation.
Seven authenticated preflight/route/restore regressions start with valid warm
private evidence, then verify unsupported stopping/time/optimization requests
refuse before Java or cache validation without changing prior evidence. No
production defect was confirmed or feature enabled. Stopping execution remains
BLOCKED by missing arrival/departure/join/timing semantics; the document defines
the coherent implementation task and its Milestone 4 association dependency.

**Registered stopping implementation — 27 November:**
[CONTINUOUS_STOP_PREVIEW.md](CONTINUOUS_STOP_PREVIEW.md) adds fixed-order dwell
planning for explicitly opted-in continuous registered routes. Turn history is
not reset, every existing route/leg validation still applies, and the actual UK
Calculate/display/save/reload flow retains zero/15-minute dwell and separate driving
time while refusing Start. Cases without opt-in retain their prior refusals.
This is implemented preview functionality, not another refusal-only checkpoint.
General stopping maneuvers, arbitrary visits, optimization, mixed visits and
multi-stop alternatives remain unsupported. Milestone 3 remains PARTIAL.

**Registered mixed-visit implementation — 27 November:**
[MIXED_VISIT_PREVIEW.md](MIXED_VISIT_PREVIEW.md) extends the registered stopping
contract to the existing UK via-then-stop fixed order. A typed list retains every
visit, only actual stops carry dwell, and complete leg inspection/save/reload keep
both types. Live continuation remains refused. This supersedes the mixed-visit
limitation in the preceding checkpoint only within registered preview scope;
general execution, arbitrary interleaving, stopping maneuvers, optimization and
multi-stop alternatives remain unsupported. No new milestone or deployment is added.

**Registered whole-journey alternatives — 27 November:**
[WHOLE_JOURNEY_ALTERNATIVES.md](WHOLE_JOURNEY_ALTERNATIVES.md) adds an explicit
operator opt-in for bounded searches of complete ordered journeys. Every returned
candidate retains the full policy, stops/vias, dwell timing and independently
validated legs; no independent-leg alternatives are spliced. Generated cases and
the real UK page cover three/two/one returned alternatives and no-route refusal,
last-candidate rejection, cache revalidation, selection and saved inspection.
Search limits and non-exhaustiveness remain explicit. This supersedes only the
registered multi-stop-alternative limitation above. General journeys, stopping
maneuvers, optimization and real-scale/phone/deployment gates remain open; Milestone
3 stays PARTIAL. Extra whole-journey work must be benchmarked in Milestone 5.

**Registered stop-order comparison — 27 November:**
[REGISTERED_STOP_ORDER_PREVIEW.md](REGISTERED_STOP_ORDER_PREVIEW.md) adds explicit
operator registration of all two/six complete stop orders. Every order executes
freshly with the same policy and full-path validation before selecting the lowest
reported primary driving duration. Missing or failed comparisons refuse as a whole;
the actual UK page and saved inspection retain resolved identities/dwell and Start
refusal. This supersedes the optimization limitation only for registered two/three
stop previews. General optimization, mixed/interleaved visits, stopping maneuvers,
optimization with alternatives and schedules remain unsupported. M3 is PARTIAL;
M4 association and M5 performance dependencies are not waived.
For each next task, name the original row, observable acceptance check and result
(PASS within scope / PARTIAL / BLOCKED). If blocked, record the specific dependency
and its milestone rather than reporting more diagnostics as delivery completion.

**Regional UK Calculate integration — 6 December:**
[REGIONAL_UK_CALCULATE.md](REGIONAL_UK_CALCULATE.md) describes the explicit isolated
regional installer through the normal UK handler, device inspection metadata and
fresh Calculate acceptance. This extends the bounded Milestone 3 preview scope;
it does not close the broad row, replace earlier owner evidence or authorize
navigation, deployment or a new VPS listener.

## 1. Prototype evidence review — COMPLETE (self-review)

Reviewed code baseline: `9c44f07876fa5321c6e60bee7b5c2648203c9108`.
All six GitHub checks passed for that exact commit: Backend, Frontend, synthetic
(Java 17), SQL policy, Nginx cache policy and Windows evidence metadata.
This is an engineering self-review, not an independent reviewer approval or
permission to merge/deploy. Current documentation/workflow changes need their
own subsequent CI results.

- [x] Confirm source scope: prototype files, tests and dedicated CI only.
- [x] Confirm 36 engine/adapter and 22 boundary test cases are in dedicated CI.
- [x] Preserve operator-supplied UK selected-record detours and refusal controls.
- [x] Distinguish actual Java graph checks from synthetic Python boundary tests.
- [x] Record explicit-Start blocker and existing cache reassessment protections.
- [x] Correct prototype CI triggers for boundary-test and cache-implementation changes.
- [x] Record limitations and next acceptance gates below.

Selected UK evidence includes Red Lane exact-node detours, selected directional
camera and Castleford tests, and A61 primary, one returned native alternative,
a continuous three-point route and changed-departure provider query, with zero
selected forbidden traversals. The operator executed these on VPS2; this review
did not independently access the server. No general hazard coverage, complete
legal compliance, capacity or browser behaviour is established.

Outstanding review findings carried into implementation:

1. Actual Flask/GH11 Java transport is absent. The existing synthetic session
   accepts only synthetic complete coverage and always disables navigation.
2. Real graph/source manifests and trusted hazard-to-directed-edge compilation
   are absent. A caller-supplied version string is not evidence authentication.
3. The current UK explicit-Start advisory override is incompatible with strict
   mandatory refusal. Preserve UK behaviour while testing a separate strict mode.
4. Cache hits already receive after-request hazard reassessment; explicit
   requirements force refresh. Preserve both while adding GH11 version binding.
5. Native alternatives returned one UK route in the selected A61 test, not three.
   General multi-stop planning, stopping/heading semantics and browser rerouting
   remain unverified. Do not promote selected-case proof into these claims.
6. Synthetic boundary sessions are not an HTTP security boundary. Request/body,
   concurrency, deadlines, origin authentication and trusted evidence ownership
   must be specified before introducing a listener.

## 2. Isolated application connection — COMPLETE for registered-case preview

The local implementation was reviewed before the separately approved VPS2 start.
Existing phone-test, reverse proxy and UK application settings were preserved.

- [x] Define the selected-fixture request/response schema: ordered visits, profile, alternatives,
      mandatory rules, graph/source/policy identities, evidence state and refusals.
- [x] Build an operator-owned graph manifest/selected-fixture association registry; refuse
      client-supplied directed keys, custom Java expressions and coverage claims.
- [x] Add bounded Java transport returning geometry, instructions, directed traces
      and version identities; keep the graph read-only and use request-local blocks.
- [x] Add a separate Flask app factory/configuration importing no production app
      and calling that real transport; synthetic test providers are insufficient.
- [x] Refuse unregistered client settings, version changes, transport failures and
      validator failures explicit refusals with no alternate-engine fallback.
- [x] Run test-client integration tests against the actual Java process and
      generated graph, with no live routing requests or datasets downloaded.
- [x] Present the complete resource/network/authentication/start/stop proposal
      before requesting approval to start the isolated VPS2 service.
- [x] After approval, show a validated route from the real isolated app on VPS2.

Local container smoke passed: actual WSGI/Java route, refusal, authentication,
graph immutability, UID 10001, read-only root and network none. The service and
its generated data were removed afterward. Exact image identity, offline transfer
archive checksum, staging guards, startup and rollback commands are recorded in
[container/README.md](container/README.md). The operator subsequently completed
the approved VPS2 startup, service checks and physical browser acceptance below.

Local implementation details, test scope and remaining service proposal:
[ISOLATED_APP.md](ISOLATED_APP.md). Registered static source snapshots are not a
freshness/coverage service; arbitrary user journeys and legal routing remain
unsupported. Request JSON cannot supply edge IDs or custom models.

Exit: actual Flask-to-Java calculation and route display demonstrated, graph and
source identities verified, failures refused, GH8/production unchanged. This does
not grant real navigation authority or complete strict hazard coverage.

Milestone-2 operator service results and Pixel 6 screenshots are recorded in
[VPS2_ACCEPTANCE_2026-11-22.md](VPS2_ACCEPTANCE_2026-11-22.md). The A61 route and
instructions rendered, and the refusal cleared the route. This acceptance covers
the registered-case experiment, not actual navigation or production migration.

## 3. Mandatory rules across the app — IN PROGRESS (opt-in gates under test)

- [x] Connect a separate strict browser mode to the isolated backend for registered
      test cases only, with navigation disabled.
- [ ] Keep mandatory refusal through explicit Start, manual selection and automatic replacement.
- [ ] Check every alternative and leg; preserve current journey on a failed replacement.
- [ ] Bind cache/selection to versions, settings, ordered stops and current origin.
- [ ] Test saved/restored plans, source outages, stale-response races, policy changes
      and refusal of legacy provider fallbacks.

Registered settings are now echoed and checked end to end, with a bounded
public-fixture cache that revalidates raw evidence on reuse. Arbitrary settings,
production-cache integration and deployed acceptance remain pending.

Registered test-plan references can now be restored through current settings/version
checks and route revalidation, preserving the preview on refusal. This is not
production saved-journey integration; see [RESTORE_PLANS.md](RESTORE_PLANS.md).

The real-app audit found a selected-route strict-context propagation gap and
distinguished advisory explicit Start from fresh-GPS reassessment. The ordered
connection plan is in [REAL_APP_CONNECTION_AUDIT.md](REAL_APP_CONNECTION_AUDIT.md);
no application code was changed by that audit. The subsequent focused merge fix
and its regression scope are recorded in [SELECTION_METADATA_FIX.md](SELECTION_METADATA_FIX.md).

The registered-case response adapter now exports real instruction text/shape
intervals and waypoint boundaries into the app planning format. Planning acceptance
and strict navigation refusal are tested through the actual shared modules; see
[RESPONSE_ADAPTER.md](RESPONSE_ADAPTER.md). This is not a full `/api/route` or map
application connection.

The isolated canonical avoidance compiler now preserves all 13 rule categories,
refuses unsupported/unverified mandatory policy before execution, and binds explicit
policies through API cache and reference restoration. Full UI normalization remains
pending; see [SETTINGS_COMPILER.md](SETTINGS_COMPILER.md).

Temporary canonical-rule controls in the standalone viewer now preflight rules,
preserve warnings/refusals and support schema-2 references without storage writes.
The offline legacy-settings adapter now shares the application's unchanged
normalizer. Rich policies retain the original settings, re-derive and compare all
canonical rows/profile, and bind the full report through isolated cache hits and
schema-2 restoration. Adapter/contract source hashes enter manifest identity.
Supplemental preferences stay UNVERIFIED and navigation stays disabled. See
[APP_SETTINGS_ADAPTER.md](APP_SETTINGS_ADAPTER.md).

The real UK UI/request connection, production cache/saved-store integration and
phone acceptance of this revision remain pending. The standalone viewer now preserves
rich settings references and accepts bounded synthetic settings with independent
browser/server normalization and stale-response guards; see
[POLICY_UI.md](POLICY_UI.md).

Real Chromium -> loopback HTTP -> local GH11 acceptance now covers registered
full-settings calculation, restoration, mandatory refusal, offline recovery,
cache revalidation and synthetic storage markers. This is an isolated checkpoint,
not a live UK request connection or phone acceptance; see
[REAL_BROWSER_ACCEPTANCE.md](REAL_BROWSER_ACCEPTANCE.md).

A second real-browser checkpoint now verifies controlled 401/403 denials at both
preflight and route delivery, validated recovery, and a delayed preflight superseded
by edited settings. Fault controls exist only in the disposable test fixture; the
normal factory rejects their paths. This does not establish Nginx credential
expiry/recovery or physical-phone behavior. See REAL_BROWSER_ACCEPTANCE.md.

Development scope and pending deployment are recorded in [STRICT_MODE.md](STRICT_MODE.md).

Exit: actual Flask/browser tests pass; the current synthetic contract is supporting
unit evidence only. No unsafe route can be made navigable by the strict Start UI.

## 4. Expanded hazard and route coverage — PENDING

The first interface slice is [association/coverage evidence](COVERAGE_EVIDENCE.md).
It validates declarations and bindings only, grants no execution authority and
does not close the acceptance rows below.

- [ ] Test opposite direction, wrong carriageway, parallel roads and junctions.
- [ ] Test missing/stale/ambiguous association evidence and graph rebuild IDs.
- [ ] Test 3/2/1/0 compliant outcomes, every leg and deviation request.
- [ ] Verify general turn restrictions and continuous-via versus stop semantics.
- [ ] Refuse unknown mandatory compliance; never pad route count with an unsafe route.

Exit: agreed deterministic matrix passes, with association provenance and any
remaining unsupported scenarios explicitly refused.

## 5. VPS2 performance — PENDING

- [ ] Agree targets before measurement; record hardware, JVM, graph/config hashes.
- [ ] Measure cold/warm long routes, alternatives, stops and concurrent requests.
- [ ] Measure peak RSS/container memory, CPU, import/storage and resource failures.
- [ ] Confirm other VPS2 services remain healthy; do not infer US capacity from UK data.

Exit: reproducible measurements meet agreed targets; no invented capacity claims.

## 6. Pixel 6 / Android 14 acceptance — PENDING

- [ ] Test in the user's browser: map/GPS, navigation, warnings and selected rules.
- [ ] Test deviation, network loss, foreground return and private-access recovery.
- [ ] Verify retained local data without clearing storage or reinstalling anything.
- [ ] Record timestamps, versions and pass/fail outcomes without private journey logs.

Exit: user-observed physical-phone checks pass, separate from automated browser tests.

## 7. Migration and rollback rehearsal — PENDING

- [ ] Rehearse rollback to unchanged GH8 on the isolated setup.
- [ ] Prepare reviewed version-pinned deployment/configuration diff and monitoring.
- [ ] Document unresolved limitations and abort criteria.
- [ ] Obtain explicit approval before production deployment or configuration changes.

Exit: concrete rollout proposal and demonstrated rollback. Production readiness
must not be inferred from completing an earlier milestone.

## Subsequent Milestone 3 checkpoint: full request adapter

The direct registered-fixture app-request bridge now preserves complete initial,
ordered-via and reroute payloads, binds their identities through fresh restoration,
and refuses unsupported journey semantics. Every call bypasses the public fixture
cache; engine failure cannot reuse cached evidence. The standalone frontend now connects through dedicated registered-case endpoints;
the UK UI/HTTP `/api/route`, private cache and owner store remain unconnected. See
[APP_REQUEST_BRIDGE.md](APP_REQUEST_BRIDGE.md). Milestone 3 remains in progress.

## Subsequent Milestone 3 checkpoint: isolated private cache

HTTPS complete requests now use a separate capability-scoped instance of the actual
app cache, binding complete requests/costs/visits/versions and revalidating raw
evidence on every hit. HTTP, reroutes, forced refresh and restores remain fresh.
Secure cookies, scope isolation, expiry and corrupt-evidence refusal are tested,
including a fourth real Chromium/TLS scenario. This does not connect the UK cache,
owner-saved collections or accepted live GPS. See PRIVATE_COMPLETE_CACHE.md.
Milestone 3 remains in progress.

## Subsequent Milestone 3 checkpoint: isolated owner-saved references

The standalone preview now explicitly saves validated schema-3 selectors using the
actual device-store implementation in a separate database. Local owner/epoch guards
prevent cross-scope replay and stale UI completion; restoring always preflights and
routes afresh. Legacy records and unknown isolated entries are retained, not migrated
or silently deleted. A fifth real-browser test covers persistence/reload, owner
isolation and owner change during restore. This is not production account/owner,
private journey or accepted-GPS integration. See OWNER_SAVED_PLANS.md.

## Subsequent Milestone 3 checkpoint: owner-coordinator identity boundary

An explicit binding now follows the device coordinator's captured owner/epoch and
change notifications without invoking migration, auth or production collections.
Unknown identity blocks saved-plan access; missed events are caught by operation
checks. The real browser scenario uses the same contract with synthetic identities.
Live UK host/account wiring and accepted GPS/current-journey integration remain
pending. Milestone 3 is in progress; this is not production account authentication.

## Subsequent Milestone 3 checkpoint: ephemeral journey evidence

A packaged, explicitly supplied owner/journey/GPS context guard now reuses the real
GPS validator and invalidates delayed preview work on evidence changes. Synthetic
unit/browser checks cover this boundary without collecting a location or enabling
navigation. The host journey snapshot API, accepted GPS runtime wiring and UI commit
integration remain pending. See JOURNEY_EVIDENCE.md; Milestone 3 remains in progress.

## Subsequent Milestone 3 checkpoint: guarded isolated UI commits

An explicit journey binding now protects the standalone viewer's requests, final UI
commits, alternative display and saves. Host refresh invalidates current/pending
work; closing keeps the bound path fail-closed. Registered preview without binding
is preserved. Real guard/validator DOM regressions and an actual Chromium restore
race use synthetic evidence only. UK lifecycle/GPS wiring remains pending; no
production migration or navigation authority is introduced. See JOURNEY_EVIDENCE.md.

## Subsequent Milestone 3 checkpoint: real host contracts

An explicit isolated adapter now consumes the existing UK journey-intent,
lifecycle and accepted-origin interfaces, without importing or starting the UK
runtime. Real intent-clock/lifecycle unit tests and synthetic browser integration
cover invalidation and refusal states. The adapter is packaged but not connected
to production; accepted-fix refresh hooks and actual UK binding remain pending.
See HOST_JOURNEY_ADAPTER.md. Milestone 3 remains in progress.


## Subsequent Milestone 3 checkpoint: accepted-position refresh

A dormant, no-payload GPS subscription hook now forwards changed accepted fixes to
the explicitly bound isolated adapter. Real GPS-module/host/viewer unit integration
and a synthetic-source actual-browser restore race cover refresh and stale-result
refusal. No watcher, account service, automatic UK binding or deployment was added.
Actual UK boot integration, geometry notifications and physical-phone checks remain
pending. Milestone 3 is still in progress.

## Subsequent Milestone 3 checkpoint: explicit loopback UK boot

The isolated package now provides one explicit same-origin loopback connector for
owner/session and journey/GPS bindings. It validates ready host contracts, detects
module replacement and closes the preview fail-closed on partial setup failure.
Actual module/store integration tests and the synthetic-host real-browser scenario
cover the connection. Production UK boot activation and full host-page acceptance
are still pending. See UK_HOST_BOOT.md; Milestone 3 remains in progress.

## Subsequent Milestone 3 checkpoint: full UK page acceptance

The disposable privacy browser lab now connects normally booted UK modules to a
same-origin preview frame using the explicit connector. Eight checks cover actual
planning-state refusal before routing, owner propagation, close and retained
synthetic data/runtime identity. Test-only assets/metadata are explicit; no active
journey, engine execution, account login or hardware GPS is implied. Active UK
routing/navigation parity and phone acceptance remain pending; Milestone 3 is open.

## Subsequent Milestone 3 checkpoint: active journey refusal

The real explicit Start establishes a synthetic LIVE baseline in deterministic and
full UK-page tests. An incoming preview could previously be masked by selected-route
merge and report a redraw; it is now refused before that merge. Three alternatives,
restore/offline/GPS-replacement paths retain active state, and legitimate redraw
still works. The twelve-check UK browser scenario binds actual LIVE host context
with a synthetic fix without granting GH11 guidance. See ACTIVE_JOURNEY_ACCEPTANCE.md.
Positive GH11 guidance/route parity remains NO-GO and Milestone 3 is in progress.

## Current Milestone 3 remaining scope (23 November 2026)

The four unchecked acceptance rows above refer to full UK routing, not just the
registered-case preview. Existing isolated tests establish refusal, version/settings
binding, saved references and selected-case leg checks; they do not close these rows.

1. Guidance/start/selection/replacement capability and origin/endpoint/turn provenance,
   retaining mandatory refusal wherever proof is unavailable.
2. Every candidate/leg through full UK settings, ordered visits, multi-stop and
   deviation-reroute paths, including fewer/no compliant routes.
3. Live origin, versions, settings, ordered stops and owner-bound cache/selection
   in the complete UK request path.
4. Full saved-journey restore, outage, stale-response/policy races and provider-fallback
   acceptance beyond registered fixtures and separate preview references.

The leg projection now uses canonical begin/end indices and the viewer validates
actual UK inspection for every candidate. Actual generated-graph primary/alternative/
via/reroute outputs pass inspection while remaining non-navigable. Collapsed bounds
and malformed third alternatives refuse without partial UI replacement. This closes
a concrete compatibility defect, not general turn/stop or guidance proof. See
LEG_PLANNING_CONTRACT.md. Milestone 3 remains in progress; no deployment is included.

## Subsequent Milestone 3 checkpoint: independent registered endpoint checks

The Python bridge independently checks each candidate's indexed origin, destination
and intermediate visits against operator-registered coordinates and snap bounds.
Transport corruption and both public-fixture/private-cache corruption refuse without
fallback. Recomputed observations remain coordinate-proximity evidence only, with
GPS unverified and navigation disabled. Anchor-only cases without registered
coordinates remain unverified. See LEG_PLANNING_CONTRACT.md. The four full UK
acceptance rows remain open; no deployment or physical-phone check is implied.

## Subsequent Milestone 3 checkpoint: profile turn validation

Normal response validation now checks finite, nonnegative request-profile turn
weights alongside original-edge continuity and imported car turn restrictions.
Generated-graph forward/reverse/via-U-turn paths pass; invalid-cost injection
refuses, and configured finite U-turn costs remain accepted. Unsupported approach
heading fields explicitly refuse in adapter regressions. Approach direction,
QueryGraph snapping and general turn/legal completeness remain unverified; the
four full UK acceptance rows are still open. See TURN_PROVENANCE.md. Navigation
remains disabled and no VPS/production deployment is included.

## Subsequent Milestone 3 checkpoint: actual request-graph traversal

A GH11 path-detail hook now records actual QueryGraph edges/nodes, original directed
keys and node coordinates for each response. The bridge requires complete matching
geometry/edge coverage and connected node identities on every candidate and cache
hit. Interior endpoints, reverse travel, virtual via splits and a nearby parallel
road are covered by generated fixtures; transport/cache corruption refuses. Query
IDs are explicitly request-scoped. This is calculated-route evidence, not physical
approach direction or general turn/legal proof. See QUERY_GRAPH_EVIDENCE.md. The
four full UK acceptance rows remain open and navigation stays disabled.

## Subsequent Milestone 3 checkpoint: request-origin/accepted-fix binding

The explicit browser journey bridge now compares each request's registered start
with the current accepted fix before any policy/routing HTTP work. Opaque tokens
retain owner/journey/fix freshness and late-result guards. Matching-origin unit
and actual-browser restore races still execute, while mismatched Calculate,
Restore, reroute and legacy/unknown-origin paths refuse without network work.
Saved data/settings remain retained. This is coordinate binding at the browser
boundary, not server GPS attestation, physical road/heading proof or arbitrary
live-origin routing. See REQUEST_ORIGIN_BINDING.md. The four full UK acceptance
rows remain open, navigation stays disabled and no deployment is included.

## Supporting Milestone 4 research: imported origin ambiguity observations

An opt-in native diagnostic observes nearby encoded car traversals independently
of hazard exclusions or the selected route. Synthetic parallel, reverse, one-way,
junction, empty and truncated-scan cases preserve uncertainty/refusal flags. No
candidate count grants a physical road/heading claim, and partial scans cannot
claim uniqueness. The bounded graph-wide scan is diagnostic-only, not a scalable
UK/US live locator; HTTP clients cannot enable it and normal requests do not scan.
See ORIGIN_AMBIGUITY_DIAGNOSTIC.md. General live-origin association and all four
full UK acceptance streams remain open; navigation is disabled and no deployment
is included.

## Supporting Milestone 4 research: indexed candidate retrieval

An opt-in native index mode retrieves stored edge candidates without avoidance
filtering and applies the full-scan oracle's geometry test. Differential synthetic
checks include confirmed tile borders, long/diagonal edges and translated UK/US
latitudes. Faults, duplicated callbacks, unsupported regions and budgets preserve
refusal/uncertainty. Query completion is explicitly separate from index coverage;
a silently empty index cannot claim absence or uniqueness. This is a diagnostic
lookup prototype, not measured real-graph scalability or live-origin authority.
See INDEXED_ORIGIN_LOOKUP.md. All four full UK acceptance streams remain open,
navigation stays disabled and no deployment is included.

## Supporting Milestone 4 research: manifest-bound index inventory

An explicit offline audit reconciles base-graph and stored-index edge IDs, recording
manifest/config/engine/code/runtime identities and pre/post artifact checks. Missing
IDs, execution limits, malformed evidence and changed inputs refuse or remain
unverified. A matched-but-spatially-wrong index control prevents inventory equality
from becoming geometry coverage or guidance authority. No normal HTTP request can
enable audit mode, and no VPS run is included. See INDEX_INVENTORY_EVIDENCE.md.
Construction lineage, real-graph spatial coverage/performance and all four full UK
acceptance streams remain open; navigation stays disabled and migration is NO-GO.

## Supporting Milestone 4 research: finite geometry differential audit

A manifest-bound offline audit selects deterministic graph geometry vertices and
segment midpoints, comparing full-scan and indexed directed-car candidates. The
matched-global-inventory/spatially-empty negative control now produces observed
mismatches. Sampling/scan/query limits preserve unknown verdicts; even all probes
matching never establishes exhaustive spatial coverage or construction lineage.
See INDEX_GEOMETRY_EVIDENCE.md for the implemented scope and required reproducible
construction experiment. No real-graph/VPS run is included; all four UK acceptance
streams remain open, navigation is disabled and migration remains NO-GO.

## Supporting Milestone 4 research: observed fixed-fixture import provenance

An operator-only harness now performs two clean imports of its embedded synthetic
fixture using the pinned GH11.1 engine and hash-recorded car model. It records
actual process outcomes, input/runtime/code/log bindings and complete graph-file
manifests, rechecks earlier outputs and reports byte differences without ignoring
metadata. Failures/limits/tampering refuse or retain false observation flags. This
is not trusted attestation, general reproducibility or routing/legal/coverage
proof. See IMPORT_PROVENANCE.md. Binding read-only load and diagnostic audits to
the observed output remains next; no real-data/VPS import is included. All four UK
acceptance streams remain open, navigation is disabled and migration remains NO-GO.

## Supporting Milestone 4 research: observed graph read-only audit chain

The fixed synthetic two-import observer now feeds a separate artifact-bound
continuation: explicit load-only config mapping, exact observed graph/source/model
and receipt checks, actual read-only native loads, and nested inventory/finite
geometry evidence for both builds. Pre/post changes, mismatched claims and audit
workspace reuse refuse; incomplete probes never become coverage proof. See
OBSERVED_GRAPH_AUDITS.md. This closes only the synthetic construction-to-diagnostic
binding checkpoint. Exhaustive geometry coverage, real artifacts/scale and all four
UK acceptance streams remain open; navigation stays disabled and migration NO-GO.

## Supporting Milestone 4 research: finite segment-and-tile probes

The offline geometry selector now preserves segment endpoints/original midpoints
and adds loaded-grid crossings and cell-interval midpoints. A metadata-derived
spatial-hole control passes global inventory and former probes but is detected by
the stronger strategy. Counts/limits/unsupported grids preserve unknown results;
even complete selection is finite sampling, not exhaustive cell-membership proof.
See SEGMENT_TILE_PROBES.md. The observed-import read-only chain retains its exact
bindings. Real coverage/scale, independent leaf membership and all four UK journey
acceptance streams remain open; navigation is disabled and migration remains NO-GO.

## Supporting Milestone 4 research: stored strict-interior membership diagnostic

A bounded independent Python decoder now reads pinned GH11.1 MMAP leaf memberships
without query deduplication, and a separate rational clipping oracle checks necessary
strict-interior cell memberships. Missing/wrong-cell controls preserve all global
IDs yet are detected; malformed trees/budgets refuse and boundary-only cases remain
unknown. Actual synthetic files and manifest/code/graph bindings are checked. See
STORED_INDEX_MEMBERSHIP.md. Layout metadata, boundary/numeric semantics, construction
integration, real artifacts/scale and all four UK acceptance streams remain open;
no full coverage/route/legal claim is added, navigation is disabled and migration NO_GO.

## 28 November: next existing-settings parity slice

Registered mapped toll exclusion now has an isolated compiler/native validation
path; see [MAPPED_TOLL_PREVIEW.md](MAPPED_TOLL_PREVIEW.md). This addresses the
original Milestone 3 selected-settings requirement, not a new milestone. It does
not close general mandatory avoidance: imported NO values can conceal missing
OSM tagging, and unrelated rules remain unsupported/unverified. Milestones 4–7
remain open; no deployment or phone acceptance is inferred.

## 28 November: registered ferry settings parity

The next existing Milestone 3 settings slice is [mapped ferry exclusion](MAPPED_FERRY_PREVIEW.md),
including GH11.1 vehicle shuttle-train semantics. Registered previews receive
custom-model exclusion and independent native/transport/cache validation. This
does not close general ferry-data coverage or permit navigation. Unpaved surface
classification remains a settings gap; Milestones 4–7 stay open.

## 28 November: source-aware surface validator

The [source-surface validator](SOURCE_SURFACE_VALIDATOR.md) implements a bounded
raw-source paving allow-list with missing/ambiguous context refusal and native
GH11.1 parser regressions. Matching observations grant no routing authority;
mandatory unpaved avoidance remains unsupported until exact imported-edge/source
association, actual traversal validation and model integration are established.
This closes only the source-validator slice of the original Milestone 3 settings
work. Milestone 3 remains PARTIAL; no new graph, deployment or phone acceptance
is implied, and Milestones 4–7 remain open.

## 28 November: registered source-aware surface enforcement

[Surface routing](SOURCE_SURFACE_ROUTING.md) now connects an observed fresh
synthetic/operator XML import, complete native inventory, exact quantized source-way
geometry checks, strict surface model/source-context edge exclusions and independent
per-candidate/leg/virtual traversal validation. Registered previews cover three/two/one
compliant alternatives and no-compliant-preview refusal, restoration and rerouting.
This is bounded XML evidence only. Milestone 3 remains PARTIAL for general-data
coverage; Milestones 4–7 remain open. No UK/US production import, capacity result,
phone acceptance or deployment is implied.

## 28 November: default-off registered previews through the real handler

[Normal-handler preview](NORMAL_HANDLER_PREVIEW.md) replaces the disposable UK
lab's route short-circuit with the actual decorated `/api/route` handler. The
operator-installed adapter preserves original settings and separate cache scopes,
checks preview permissions/version bindings, and refuses before legacy fallback.
The legacy assessor cannot override native negative preview permissions. This
closes the real-handler connection gap within registered fixtures, subject to
its recorded test results; it does not close general coverage or enable navigation.
Milestone 3 remains PARTIAL and Milestones 4–7 remain open. Production is unchanged.

## 28 November: merge checkpoint and first crossing-association slice

PR #540 merged into main at `9c845ec7` after its eight checks passed. No deployment
or production activation accompanied the merge. The next existing Milestone 4
item now has [bounded crossing source/inventory association](CROSSING_ASSOCIATION.md):
shared source-node topology, observed exact imported-edge geometry, separate
parallel/bridge/footpath controls, bound fresh inventory and stale graph/source
refusal. It grants no routing authority; mandatory crossing avoidance still refuses.
Registered exclusion/traversal integration and general coverage remain open.
Milestone 3 is PARTIAL; Milestones 4–7 are not closed by this supporting evidence.

## 28 November: registered crossing exclusions and independent traversal checks

[Registered crossing preview](REGISTERED_CROSSING_PREVIEW.md) connects the bounded
source/inventory proof to explicit operator registration, request-local native edge
exclusion and independent native/Python validation of every candidate and complete
leg. Cache evidence, restored settings, reroutes and negative permissions remain
bound. Unregistered or ambiguous mandatory crossing avoidance still refuses.
General coverage/freshness, legal correctness and Milestones 4–7 remain open;
Milestone 3 stays PARTIAL. PR #541 remains unmerged. No deployment, VPS operation
or physical-phone acceptance accompanies this change.

## 28 November: directional camera relation association

[Camera association](CAMERA_ASSOCIATION.md) adds the next bounded Milestone 4
source-to-native observation path: explicit enforcement roles select a road and
approach independently of device position, bearing and source way order. Speed
and red-light relations remain distinct from ordinary signal nodes. Unsupported
relations and standalone bearings remain unverified, and every camera category
still refuses mandatory avoidance before engine work. No routing/alert capability
is activated. Registered exclusions, junction/turn semantics and general coverage
remain open; Milestone 3 is PARTIAL and production migration stays NO_GO.

## 28 November: registered directional camera exclusions

[Registered camera preview](REGISTERED_CAMERA_PREVIEW.md) connects explicit
speed/red-light relation evidence to request-local directed exclusions and
independent validation of every returned alternative and complete leg. Opposite
directions remain independent; crossing exclusions compose without erasing camera
rules. Ordinary signals stay separate. Partial journeys may take compliant detours;
bounded refusal does not establish global impossibility. This advances the existing
Milestone 4 enforcement item, without adding a new milestone. Milestone 3 remains
PARTIAL; general coverage, legal correctness and later performance/phone/rollback
gates remain open. PR #541 stays unmerged and production migration stays NO_GO.

## 29 November: ordinary traffic-signal registered preview

PR #541 merged as `ce7f4b5d` after seven pre-merge checks passed; its post-merge
main CI passed. No deployment accompanied the merge. Earlier entries describing
that PR as unmerged are historical checkpoints.

[Registered signal preview](REGISTERED_SIGNAL_PREVIEW.md) addresses the next
existing Milestone 4 enforcement gap: ordinary mapped traffic signals, independent
of speed/red-light cameras. Explicitly registered fresh source/inventory proof,
request-local paired-direction exclusions and independent native/Python checks
apply to every returned alternative and complete leg. Ambiguous or unsupported
contexts still refuse. This is bounded preview functionality, not completion of
general hazard coverage or Milestone 3. Navigation remains disabled and later
performance, physical-phone and rollback gates stay open.

## 29 November: signal nodes shared by split roads and junctions

The next existing Milestone 4 junction case extends the registered signal preview
to every supported source road explicitly sharing a signal node. Every observed
arm must match; all corresponding directed edges are excluded in both directions.
A missing or unsupported arm prevents partial proof. Nearby roads and colocated
bridges remain separate. This conservative topology treatment does not prove the
physical signal's controlled movements, legal turns, complete coverage or live
state. PR #542 remains unmerged; navigation stays disabled and production is
unchanged. No new milestone or general coverage completion is claimed.

## 29 November: operator source-to-preview preparation

[Operator source preview](OPERATOR_SOURCE_PREVIEW.md) adds a concrete local intake
for checksum-pinned operator XML, registered cases and complete acceptance requests.
It creates a separate observed GH11 import and bound private manifest/report,
validates routes and restoration, and publishes a hashed readiness marker last.
This makes the existing bounded pipeline usable without embedding operator data
in tests. It does not adopt the existing UK PBF graph or allow arbitrary live
journeys. Actual approved public-source acceptance remains unperformed; general
coverage, country scale and Milestones 3–7 remain open. No VPS execution,
service start, production deployment or migration accompanies this command.

## 29 November: real-source tag gate and independent source observation

PR #542 merged as `8cf08097` after seven pre-merge checks passed; post-merge main
CI passed. The owner subsequently confirmed the pinned UK PBF and explicit opposite
camera relations on public way 1146841914, which has no surface tag. This is source
inspection evidence only. It exposed the source-proof/unpaved-policy coupling.
[Independent source observation](INDEPENDENT_SOURCE_OBSERVATION.md) separates the
operator inventory proof from the optional user exclusion without guessing paving
or relaxing a selected mandatory rule. Registered unknown/gravel-surface previews
can retain hazard proof while unpaved avoidance is off. Actual real-source import,
country coverage, navigation and the remaining migration gates are still open.
No production/VPS changes or deployment accompany this implementation.

## Milestone 4 camera provenance slice — 3 December 2026

The [revalidatable camera artifact](CAMERA_PROVENANCE.md) connects the existing
bounded native association validator to retained review evidence. Revalidation
rechecks current source/graph/import/inventory bindings and recomputes associations;
it grants no coverage, freshness or routing authority. Country-scale association
production and the original Milestone 4 acceptance matrix remain open.

## Milestone 4 source inventory slice — 1 December 2026

The [streaming source inventory](STREAMING_HAZARD_INVENTORY.md) supplies aggregate
observations only. It does not establish country-scale association, trusted coverage
or routing eligibility, and does not close the original acceptance matrix.

## Milestone 4 selected country-graph pilot — 4 December 2026

The [read-only camera pilot](COUNTRY_CAMERA_PILOT.md) scans selected OSM way IDs on
an existing graph and compares bounded explicit source relations with native edge
geometry/direction. It does not require importing the country graph into the small
source validator. Matches remain observations: import lineage, parent extraction,
coverage, freshness and traversal are unverified; routing permissions stay false.
Native regression uses small synthetic graphs. Owner UK execution remains pending;
no VPS commands, graph writes, deployment or general eligibility are authorized here.

## Selected UK traversal evidence and app adapter — 4 December 2026

The [owner-reported country evidence](UK_COUNTRY_CAMERA_EVIDENCE.md) records two
opposite selected camera associations and four primary/alternative traversal checks
on the retained 10,879,324-edge UK graph. Each returned one 0.310148 km compliant
candidate with zero forbidden traversals and input identities revalidated. This is
selected engine evidence, not coverage, freshness or app/phone acceptance.

The [registered country camera bridge](REGISTERED_COUNTRY_CAMERA_BRIDGE.md) connects
a fresh selected-way scan and baseline/exclusion work to the existing guarded app
request/response validators. Its native Flask/restore tests use small synthetic
graphs. No owner-country app run, server installation, cache activation, arbitrary
journey permission or navigation is included. Broad Milestone 3 and Milestone 4
remain open; this does not add a new milestone or require more route-count hunting.

## Owner country-adapter acceptance and browser preparation — 4 December 2026

The [owner report](UK_COUNTRY_CAMERA_EVIDENCE.md) closes the selected in-process
UK adapter/restore/refusal slice at `87a5f921`: five checks passed with no navigation
or service activation. It does not establish general app, browser or phone acceptance.
The [explicit country browser factory](COUNTRY_BROWSER_ACCEPTANCE.md) reuses the
isolated viewer and full-request protocol, retaining auth/origin/refusal checks and
country cache bypass. Chromium regression uses small synthetic graphs only. Owner
UK browser staging/acceptance remains pending; this adds no new milestone and
closes neither broad Milestone 3 nor general Milestone 4 coverage.

## Bounded parent-to-region source stage — 5 December 2026

[REGION_EXPORT.md](REGION_EXPORT.md) implements a retained export from an existing
checksum-pinned parent, with fixed-point enforcement/restriction parent/reference
closure, tool/observer/validator identities and an explicit source-only assessment.
Real synthetic PBF tests cover complete-way escape and off-box camera references.
The owner command targets the public Ecclesfield area in a new private directory.
No graph import, service change or routing authority is included. Real-data output
is pending; source-only success still requires a separately observed import and
complete native/source inventory before regional execution can be enabled.
## Bounded snapshot regional execution — 5 December 2026

The owner chose pinned OSM camera records, refusing unresolved associations.
[REGIONAL_SNAPSHOT_PREVIEW.md](REGIONAL_SNAPSHOT_PREVIEW.md) implements new two-point
journeys within a completely observed small snapshot graph rather than requiring
the seed's exact visits. Full-graph containment, all source camera associations,
operator validity, every candidate validator and fresh restoration are required.
This is a working bounded Milestones 3/4 slice. The retained country graph still
lacks the required complete regional import/inventory; real-region adoption and
full app/network integration remain pending. Existing registered previews,
navigation and production are unchanged.

## Selected country-graph Pixel 6 checkpoint — 5 December 2026

[Owner screenshots](UK_COUNTRY_CAMERA_EVIDENCE.md#selected-pixel-6-preview-and-reference-restoration--5-december-2026)
show calculation and reference restoration completing on the separate v2 viewer
at `c2789920`, with mandatory speed-camera input, one 0.310 km route, geometry,
instructions and navigation unavailable. The earlier 35s budget was shorter than
the owner's 36.664s policy-plus-route measurement; the isolated country viewer now
uses a bounded 90s budget and reports aborts. This does not improve computation
latency or close performance acceptance.

Next selected phone checks: explicit device save/reload/fresh restoration, then
unsupported mandatory avoidance refusal with the prior inspection retained. These
remain inside the existing browser/phone acceptance scope. Broad Milestones 3, 4
and 6 and the original migration/rollback gates remain open. No new milestone,
general coverage claim or production GH8 replacement is established.


## Selected phone checklist complete; performance handoff — 5 December 2026

The owner confirmed explicit device save/reload/fresh restoration and showed
unsupported mandatory unpaved avoidance refusing with the prior inspection
retained. Together with calculation and reference restoration, this completes the
finite selected Pixel 6 checklist on the v2 country preview. See the
[owner evidence](UK_COUNTRY_CAMERA_EVIDENCE.md#selected-device-persistence-and-mandatory-rule-refusal--5-december-2026).
Broad Milestone 6 is not closed, and no additional phone-test hunt is added here.

Next is the existing performance milestone: the
[one-shot country profiler](COUNTRY_CAMERA_PERFORMANCE.md) separates repeated
identity checks, selected-way scanning, Java batches and independent validation.
It keeps the original fresh-work checks and claims no country-scale speedup from
synthetic tests. The owner timing remains 36.664s until a new measurement proves
otherwise. Production migration remains NO_GO.

## First performance experiment: verified compiled runner — 5 December 2026

The owner's retained-country profile measured 39.163766s policy-plus-route time,
with 16.041088s in Java batches, 11.994532s in repeated identity verification and
11.110804s in the selected-way scan. Engine query time alone was about 81ms.
The [compiled-runner experiment](COUNTRY_CAMERA_PERFORMANCE.md#verified-compiled-runner-experiment)
compares normal source launches with process-private verified bytecode reuse.
Fresh route JVMs, camera scans, identity checks and independent validations remain.

Local synthetic comparisons returned equivalent routes with reduced request wall
time, and negative tests refused bytecode/source changes without fallback. These
are experiment results, not a retained-country or production speedup. The next
owner run compares both modes on the same UK inputs and reports compilation/setup
separately. Default viewer behavior and running services remain unchanged; the
performance/capacity milestone and production migration gates remain open.

## Compiled UK comparison and request-local identity experiment — 5 December 2026

The owner comparison observed equivalent 0.310148 km selected routes, with policy
plus route reducing from 40.284384s source launch to 24.385070s compiled launch.
Compilation/setup was reported separately and both modes retained fresh-work and
validation counts. This is a single source-first comparison with cache/load bias,
not a performance/capacity gate pass or an update of the running viewer.

The next experiment targets the remaining 11.941993s identity-check hotspot with
request-local full boundary hashes and intermediate metadata/memory drift checks.
It is explicitly opt-in, requires read-only mounts in the owner CLI and preserves
fresh camera scans and route validators. See the performance protocol. Its country
result is still pending; no new milestone or production migration is introduced.


## Request-local UK result and remaining phase attribution — 5 December 2026

The owner observed equivalent selected routes in 23.635870s compiled-strict and
16.495700s request-scoped, with read-only mounts verified, four full native checks,
20 metadata checks and the original scan/query/validation counts preserved. This
is a one-sample result with order/cache bias, not a capacity or production gate.

Next, finer native association/setup and scan-hash/process/matching timings break
down the remaining 6.349887s Java-batch and 5.625176s selected-scan phases. Final-case
query milliseconds alone omit association-control work. These additions retain
all work and make no further speedup claim; the next optimization follows that
measurement within the existing performance milestone. Services remain unchanged.

The owner phase diagnostic at 89eb9a41 observed 16.969768s scoped versus
23.250450s strict, equivalent selected routes and unchanged fresh checks.
The next isolated performance experiment pairs baseline/excluded queries in one
fresh compiled process while retaining the separate fresh scan and both
independent validators. It is off by default and changes no running service.
Country timing for that experiment remains unmeasured; performance/capacity and
production migration gates remain open. This adds no migration milestone.

The owner observed equivalent selected routes at 13.576301s batched versus
16.460154s separate in the first fresh route-pair comparison. The bounded next
check repeats fresh pairs in alternating order, retaining every validation and
reporting variation. Its VPS result is pending; no running preview or migration
gate changes, and no new milestone is introduced.

Four owner alternating pairs at 759a3450 preserved equivalent selected routes and
all validations; batching was faster in all four, with 3.003286s median paired
saving. Prepare a separate optimized viewer for the same finite phone acceptance
checks. Its acceptance is pending; existing preview, coverage/freshness/lineage,
capacity and production gates are unchanged. This is evidence within the existing
performance/app milestones, not a new milestone or migration approval.

**5 December, optimized v3 selected phone slice complete:** owner screenshots on
18514 support calculation, explicit device save/reload/restore, mandatory unpaved
refusal with the camera rule retained, disabled saving for the changed request,
retained old preview/instructions and disabled navigation. See
[UK_COUNTRY_CAMERA_EVIDENCE.md](UK_COUNTRY_CAMERA_EVIDENCE.md). All eight checks
passed on fcb27b8a. This closes the finite optimized-preview phone checklist,
not broad Milestone 6 or production navigation. No more timing optimization is
required before the next bounded Milestone 5 check: observe the existing one-worker
preview under two simultaneous clients. Coverage, freshness, import lineage,
arbitrary journeys, capacity and migration gates remain open.

**5 December, selected two-client observation complete:** four sequential flows
had 13.229814s median; simultaneous flows took 26.059691s/15.588668s, group
26.063578s. All six returned the same 0.310148km candidate with zero forbidden
traversals and no timeout. This is PASS for the bounded single-worker observation,
not production capacity, resource headroom or parallel native execution. See
[COUNTRY_CAPACITY_ACCEPTANCE.md](COUNTRY_CAPACITY_ACCEPTANCE.md).

The current original-scope review and next functional priority are in
[MIGRATION_GAP_REVIEW.md](MIGRATION_GAP_REVIEW.md): stop extending the selected
phone/performance checklist; address the declared-region association/coverage
dependency before expanding general journey eligibility. Do not automatically
increase workers or resume standalone index/topology research. Broader Milestones
3–7 remain open and production remains NO_GO.
