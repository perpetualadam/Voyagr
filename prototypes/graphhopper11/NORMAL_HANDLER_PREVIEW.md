# Original Milestone 3: default-off real route-handler preview

28 November 2026. Registered isolated previews only. Navigation remains disabled;
production migration remains NO_GO. This supersedes the earlier test-dispatch
limitation in the four UK acceptance documents; it does not expand fixture coverage.

`voyagr_web.calculate_route` now calls `maybe_registered_preview` inside its existing
rate-limit, private-session and fuel-response decorators, before legacy parsing,
logging, engine selection and fallback. With no configuration change it returns
`None` and the existing handler runs normally. There is no environment auto-enable,
URL switch, browser header or HTTP installation endpoint.

An isolated operator factory must explicitly call `install_registered_preview`
with `isolated=True`, an actual `RegisteredAppRequestBridge` and one registered
server-selected case or a trusted server-side selector. This sets the literal
boolean `GH11_ISOLATED_PREVIEW`. Missing adapters and invalid enabled flags refuse
503. Selected unsupported/stale/malformed requests refuse; transport timeout
returns 504. No failure falls through to GH8, Valhalla or OSRM. Error responses do
not echo provider messages, coordinates, paths or credentials.

The normal avoidance request hook still validates the request contract. It saves
a copy before legacy flag/coarse-cache adaptation so that the registered compiler
receives the complete original settings, including refresh/reroute intent. The
registered native checker validates every published candidate. Only a successful
server-marked preview bypasses the legacy proximity-based response assessor:
that assessor must not replace native preview evidence, consult live hazard
sources or override disabled navigation. Every route is version/binding checked
and must explicitly disable navigation and automatic selection. The envelope also
explicitly disables both. This is an alternative preview validation path, not an
exemption from mandatory avoidance validation.

The preview cache uses its own secret and `__Host-voyagr-gh11-scope` cookie. Nested
cache context is restored before the outer decorator finishes, preventing a GH11
capability from being emitted under the legacy UK cookie name. Existing response
wrappers and access guards remain in place. Preview costs are not newly verified;
existing fuel metadata, if already supplied, retains negative permissions.

`uk_calculate_test_server.py` now installs this adapter and allows fixture route
requests through to the real decorated handler. Its headers, case switching,
stale versions, fault injection and evidence endpoint remain confined to the
disposable loopback lab. Other APIs and outbound connections stay blocked.

Validation commands:

* `PYTHONPATH=/tmp/voyagr-web-flask23:. .venv/bin/python -m pytest -q tests/test_gh11_route_handler.py`
* `GH11_PROTOTYPE_JAR=/path/to/pinned.jar GH11_BROWSER_ACCEPTANCE=1 CHROMIUM_BINARY=/usr/bin/chromium .venv/bin/python -m pytest -q tests/test_gh11_isolated_app.py`
* The backend selection in `.github/workflows/ci.yml`, `npm run lint:tests`, and
  `npm run test:ci -- --maxWorkers=2`.

The new lightweight tests cover the actual handler's default-off behavior, absent
adapter, invalid flags, rate limits, existing access-guard refusals, exception
redaction, operator case/version selection, envelope tampering, transport refusal,
fuel wrapper, legacy-assessor isolation and separate cookie namespaces. Real Java
and full-page browser tests cover the registered Calculate/alternatives/legs,
cache/selection and saved-recovery flows through that handler. A passing synthetic
access-guard test does not verify production Nginx authentication.

No installation into production, deployment, merge, service restart, phone check,
new graph or location-history access is included. General journeys and source
coverage remain open; Milestone 3 is PARTIAL and Milestones 4–7 remain pending.
