# Registered country-camera browser acceptance

This adds an explicit country mode to the existing isolated viewer factory:
`create_app(manifest, password=..., country_expected=..., isolated_country=True)`.
Both arguments are required together; neither a URL, header nor request body can
activate the mode. The default factory still constructs the existing local bridge.
The factory starts no listener and does not change any VPS service or production
configuration. A separate owner staging/listener action still needs review.

## Existing controls retained

Country mode constructs `RegisteredCountryCameraBridge` and its complete-request
adapter. The existing Basic authentication, same-origin POST checks, request size
limits, no-store headers, CSP, asset allowlist, source/code/version bindings and
independent native result validators remain in place. The private HTTP scope
protector remains, but the country adapter has no evidence cache and always refreshes
native work. Secure session metadata is not a cached routing verdict.

The case API supplies an operator-owned complete request with the speed-camera
category explicitly mandatory. It does not enable the normal combined camera
switch or claim red-light/other-camera capability. Legacy raw route/policy/restore
shortcuts refuse with `complete_country_request_required`; only the complete
registered request endpoints calculate or restore country previews. The existing
viewer enforces its normal request, response, geometry and ownership contracts.

## Automated evidence

`browser-country-camera-acceptance.cjs` runs a new Chromium context against an
explicit loopback origin and registered case ID (default `country_east` for the
synthetic fixture). External origins are blocked and counted; service workers are
blocked. It calculates through the actual complete-request endpoints backed by the
country bridge, checks rendered geometry and selected-rule preservation, restores
the schema-3 reference freshly, and verifies that an unsupported mandatory unpaved
rule refuses without replacing the prior rendered inspection. Start remains disabled
and a synthetic local-storage marker remains intact. This is not a real user's
browser profile, PWA/offline, GPS, street map, navigation or physical phone test.

Python integration measures four actual native Java route batches, two fresh
selected-way scans and four independent result validations for calculation and
restoration (excluding construction priming). Auth/origin, disabled legacy shortcuts
and absent country evidence cache are checked separately. Both source way orders
use small actual GH11.1 imports; these graphs are synthetic, not country data.
Default viewer browser controls are rerun to protect the unchanged mode.

Run `tests/test_gh11_country_browser.py` with the pinned `GH11_PROTOTYPE_JAR`,
`GH11_BROWSER_ACCEPTANCE=1` and an available Chromium/Playwright installation.
The backend/native selections include the guards; the browser CI selection includes
the real Chromium test. Native/browser opt-ins that are absent explicitly skip.
No skipped case is counted as a browser pass.

## Owner boundary

The [owner app-adapter result](UK_COUNTRY_CAMERA_EVIDENCE.md) initially used
in-process Flask only. The initial browser preparation added no owner deployment
or run command and did not establish the UK graph on a phone. The owner subsequently
staged and started separate private previews with distinct credentials and Unix
sockets, preserving the existing preview and production services. The selected
phone checkpoint below records the resulting calculation and restoration evidence.
General acceptance, coverage/freshness/import lineage and broader app integration
remain unverified. Navigation/automatic selection remain false and production
migration is NO_GO.

## Pixel 6 timeout observation and status correction

The owner reported the retained UK factory preflight and authenticated readiness
passing, and a direct socket complete-policy/route request returning HTTP 200 with
navigation disabled. The phone loaded the mandatory speed-camera template and rule
report but stayed at “Calculating…”; an unauthenticated tunnel HEAD still returned
401. This does not constitute phone route-preview acceptance or prove why the
browser request exceeded its budget.

The shared integrity layer already aborts a request after 35 seconds. The viewer
previously excluded aborted tickets from its error-reporting branch as well as
from evidence acceptance, leaving the pending text behind. The viewer now reports
a timeout/cancellation for an aborted ticket only when its case, settings, local
owner, journey and operation still match. Aborted responses cannot become route
evidence; older operations cannot overwrite newer status. Existing inspection and
reference remain, saving the interrupted result stays disabled, and navigation
remains unavailable. Tests cover policy, calculation and restoration timeouts,
fresh retry and an older abort arriving after a newer successful inspection.
A subsequent owner timing run returned HTTP 200 for all phases: cases 1.960s,
versions 0.002s, policy 3.491s and route 33.172s. Policy plus route took 36.664s,
exceeding the original shared browser budget of 35s. This establishes a budget
mismatch for that observed request; it is not a latency benchmark or phone pass.

The explicit country factory now advertises a fixed 90,000ms whole-operation
budget in its authenticated case response. The default viewer advertises 35,000ms;
older responses without a budget retain that default. Other values refuse viewer
initialization. Only the isolated viewer replaces its ticket timer for the fixed
country budget; the shared production integrity module remains unchanged. The
same ticket still owns policy and route/restore, settings/owner changes still
cancel immediately, and finish clears the timer. A 36.664s synthetic response can
now finish, while an unfinished country request aborts at 90s. This does not make
native computation faster, extend the server's limits, or guarantee country
performance. At implementation time physical-phone route rendering remained pending;
the subsequent selected owner checkpoint is recorded below. No VPS service was
updated by the code change itself.


## Selected owner phone checkpoint and next acceptance step

The [5 December Pixel 6 evidence](UK_COUNTRY_CAMERA_EVIDENCE.md#selected-pixel-6-preview-and-reference-restoration--5-december-2026)
records successful calculation and reference restoration for `uk_country_forward`
on the owner-started separate v2 preview. Both show one 0.310 km rendered route,
mandatory speed-camera input and navigation unavailable. This closes that selected
UI checkpoint, not broad phone or migration acceptance.

Next, test the explicit device database in the same regular Chrome profile and
same preview origin (port 18513). Incognito data is temporary and is not the target
of the persistence check. With a currently validated complete preview, expand
“Device-only saved test plans” and press “Save validated test plan on this device”.
Wait for the saved confirmation before reloading. Reload the page without changing
its origin, leave the tunnel running, expand the same section and press “Load this
owner's saved test plans”. Select the saved `uk_country_forward` entry and press
“Restore saved plan with fresh validation”. Allow up to 90 seconds in the foreground.
Expected: the saved entry survives reload, the restored complete input still has
mandatory speed-camera avoidance, the selected-check success status and 0.310 km
geometry/instructions return, and Start remains disabled. Merely seeing the saved
entry is not fresh-route validation. Do not clear browser data or alter local-owner
state during this test; nothing is saved automatically. The owner subsequently confirmed this sequence; see the device checkpoint below.

The owner also supplied the unsupported mandatory unpaved-rule refusal screenshot,
with mandatory camera input preserved and the prior inspection retained. The
[device checkpoint](UK_COUNTRY_CAMERA_EVIDENCE.md#selected-device-persistence-and-mandatory-rule-refusal--5-december-2026)
records both results and their evidence limits. The selected phone checklist is
complete; broad device, coverage and production gates remain open. These checks
are inside the existing milestones, not new milestones. The next work is the
[registered preview performance profile](COUNTRY_CAMERA_PERFORMANCE.md).
