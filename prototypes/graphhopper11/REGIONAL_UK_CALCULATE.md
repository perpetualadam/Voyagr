# Regional snapshot previews through UK Calculate

Original delivery row: Milestone 3, mandatory policy through the normal UK
Calculate/display/save/reload path, using the bounded Milestone 4 regional adapter.
Production migration remains **NO_GO**. Navigation and automatic selection remain
disabled. This is local synthetic acceptance, not a VPS rollout or phone acceptance.

## Explicit installation

An isolated application factory may call
`install_regional_preview(app, region, isolated=True)` from
`voyagr.services.routing.gh11_preview`. `region` must be an actual, freshly verified
`RegionalSnapshotPreview` built from complete observed import/source inventory.
No environment variable, client header or JSON flag installs this adapter. No
production factory calls it. The existing registered installer is retained.

Once explicitly installed, ordinary `/api/route` requests reach regional execution
through the normal handler, rate/access/session decorators and response boundary.
Regional execution accepts supported two-point car requests with mandatory camera
rules only. It retains full source-camera assessment, separate extract/permitted
route bounds, receipt/source/graph/policy identity, expiry and independent native
candidate validation. Unknown associations and unsupported settings refuse. There
is no registered-case, legacy-provider or stale-cache fallback. Every request
executes freshly; the regional adapter does not write a legacy capability cache.
The UK boundary rejects duplicate JSON keys and regional bodies over 4 KiB.

Every displayed route retains its regional version triple, request binding and
snapshot scope. Device saving and reopening retain that metadata and the negative
permissions. The lifecycle also refuses this scope if a caller changes permission
flags. Existing registered preview metadata retains its original scope.

## Device inspection and fresh calculation are separate actions

`useSavedRoute` remains offline inspection; it does not validate current evidence
or restore execution authority. An explicit subsequent Calculate sends the current
request/settings through fresh regional validation. It may have a new binding
because restored endpoint provenance differs. It cannot reuse the saved evidence
as a cache hit. Regional plan-reference restoration remains separately bound to
its original identities in `RegionalSnapshotPreview.restore`; this change does
not silently rebind old references or add a new saved-reference HTTP endpoint.

## Acceptance

`uk-regional-acceptance.cjs` boots a disposable copy of the actual UK page over
loopback HTTPS and executes actual Java against a generated observed snapshot in
both source orders. It checks two endpoint pairs absent from the seed registry,
route geometry/display, mandatory camera exclusion, explicit device save/reload/
inspection, fresh Calculate from reopened endpoints/settings, disabled Start,
unsupported mandatory-rule refusal, outside-region refusal and transport failure.
Failed replacements must retain the displayed route and map layer. All outbound
browser requests are blocked; this is not physical-device, TLS deployment or
real-map acceptance.

Native handler tests additionally check duplicate/oversized JSON, fresh repeated
requests, regional identities, expiry and absence of legacy routing/assessment.
Existing native regional/bounds tests retain leave-and-re-enter, snapped endpoint,
receipt identity and stale-reference controls. The existing registered UK browser
acceptance remains selected separately.

The independent browser CI job selects the new browser/handler acceptance. The
40-minute native job and separate browser job remain intact. Local commands:

```sh
GH11_PROTOTYPE_JAR=/path/to/verified/graphhopper-web-11.1.jar \
  .venv/bin/python -m pytest -q tests/test_gh11_route_handler.py \
  tests/test_gh11_regional_preview.py tests/test_gh11_regional_bounds.py \
  tests/test_gh11_camera_association.py
GH11_BROWSER_ACCEPTANCE=1 GH11_PROTOTYPE_JAR=/path/to/verified/graphhopper-web-11.1.jar \
  .venv/bin/python -m pytest -q tests/test_gh11_regional_preview.py \
  tests/test_gh11_route_handler.py tests/test_gh11_isolated_app.py \
  -k 'full_uk_regional or full_uk_handler or full_uk_calculate_registered_gh11'
```

The earlier owner regional checks, optimized Pixel 6 checklist, four alternating
optimization pairs and six-flow concurrency observation remain evidence for their
original revisions. They are not rerun, reset or promoted by this change. A real
regional UK-page rollout would require a separate version-pinned proposal and
owner authorization, including fresh manifest/context verification after the
camera-marker fix. No server command, import of real map data or production
routing change is part of this work.

## Local working-tree results — 6 December 2026

Prepared on main base `43e666c0119d4d44ce9c6673377a614774ca24d7`:

- Native handler/regional/bounds/camera selection: 175 passed, 2 browser-only skipped.
- Final combined regional browser, native handler and existing registered UK browser
  selection: 5 passed, 412 deselected (both source orders).
- Required backend file selection: 2908 passed, 361 skipped, 94 subtests passed.
- JavaScript: 208 suites, 4126 tests passed; test lint passed.
- Workflow YAML and diff checks passed; native/browser budgets preserved.

These are local results for the prepared files, not hosted CI for a committed PR.


## Dedicated phone package preparation

The separate [phone package](container/phone/README.md) now packages this actual
UK-page flow with an operator-only authenticated Unix-socket entrypoint and a
network-disabled synthetic socket/Chromium smoke test. This is local preparation;
it does not start a VPS service, refresh old evidence or close physical-phone
acceptance. A separately approved version-pinned stage/preflight/start remains
required after the package change is committed and CI has passed.
