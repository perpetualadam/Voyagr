# Isolated regional UK phone package — local preparation only

This package serves the actual UK app's Calculate/save/inspection path with the
explicit regional installer. It does not change a production factory or the
registered-country viewer. No VPS stage, listener, import or replacement is
performed by these build/test tools. Navigation stays disabled; migration NO_GO.

The separate Dockerfile uses the same immutable Python/JDK bases as the original
prototype image and its own hash-locked binary dependencies. The build-context
assembler enumerates source files, rejects symlinks and excludes credentials,
Git data, runtime databases, map inputs, test-server entrypoints and local Docker/
browser test control scripts. It records copied file hashes in /app/package.json.
Do not build this image from an unrestricted repository COPY.

## Build and test locally

```sh
python -m prototypes.graphhopper11.container.phone.prepare_wheels --output /absolute/new/phone-wheels
python -m prototypes.graphhopper11.container.phone.package \
  --repository /absolute/Voyagr --output /absolute/new/phone-context \
  --wheels /absolute/new/phone-wheels
docker --host=unix:///var/run/docker.sock build --platform linux/amd64 --network=none \
  -t voyagr-gh11-phone-local /absolute/new/phone-context
python -m prototypes.graphhopper11.container.phone.check \
  --image voyagr-gh11-phone-local --jar /absolute/verified/graphhopper-web-11.1.jar \
  --workspace /absolute/local-test-workspace
```

The check imports only generated synthetic XML in a fresh local directory. It
starts a disposable container with read-only inputs/root, network none, UID/GID
10001, dropped capabilities, no-new-privileges, one CPU, 1 GiB memory/swap,
128 PIDs, 512 MiB Java heap, bounded tmpfs and no published port. Gunicorn has one
synchronous worker, binds only /run/gh11/service.sock and the entrypoint enforces
socket mode 0600. A temporary host loopback relay exercises actual Chromium via
that private socket; it is a test tool, never an operator gateway. Credentials
stay in a private file and in process pipes, not command arguments or logs.
The check stops/removes only its own container in a finally block. Synthetic
artifacts remain in the newly generated directory for inspection; no recursive
host cleanup is performed. The optional low-level smoke --keep option is solely
for local debugging and requires stopping that exact disposable container.

The check tools explicitly select the local managed Docker socket and discard
remote-context overrides, while preserving registry credential configuration.
Requires local Docker and Node/Playwright Chromium. No real map datasets are
needed. The independent regional-phone-package CI job repeats this check; the
existing 40-minute native and independent browser jobs remain unchanged in budget.

## Runtime contract

- Fixed inputs: /inputs/manifest.json and /inputs/region.json, with manifest data
  paths below /inputs. Region JSON permits only bounds, observed_at_epoch,
  valid_until_epoch and the optional route_bounds/export_receipt/export_receipt_sha256.
  A supplied receipt path must be inside /inputs. Existing source/import/receipt,
  camera, candidate and identity validators all remain in the execution path.
- /app and /inputs must be read-only. /state is a private bounded ephemeral tmpfs
  used by the normal app's local SQLite/cache/release initialization. It is not a
  production or owner-data mount. Device saves remain in separate browser storage.
- /run/secrets/gh11-password: exactly the existing 64-hex secret format, regular
  file, mode 0400 and owned by the serving UID. No production/external credentials
  are allowed. Dotenv loading is disabled; outbound Python HTTP is refused.
- All page/assets/API requests require Basic authentication. Access is limited to
  loopback hostnames; cross-origin/cross-site writes and preflight are refused.
  Normal UK handler access/rate/session guards remain installed.
- Only page/config/local assets, regional context and POST /api/route are exposed.
  Unrelated account, provider, upload, admin, fixture and service-worker endpoints
  refuse. Body size is 4 KiB and the regional adapter rejects duplicate JSON keys.
- Final response headers are private/no-store, no CORS grants, no-referrer and a
  self-only CSP with local worker/inline allowances needed by the existing app.
- Route geometry is shown on a deliberately empty local style, with a visible
  "no basemap / navigation disabled" banner. No road tiles, map/legal coverage,
  traffic or physical-camera completeness is fabricated or downloaded.
- Saved reopening is offline inspection. Explicit Calculate validates freshly;
  saved evidence cannot enable navigation or silently rebind old references.
- Startup and context/route calls verify current pinned snapshot validity. Restart
  does not extend it. Expired or changed evidence refuses rather than falling back.

This is a new operator package, not an instruction to expose the normal production
application. No proxy trust or forwarded-header access is installed. The proposed
phone access remains a separately approved SSH tunnel to this private socket.
A physical Pixel 6 checklist, secure access confirmation, version-pinned real-data
preflight and approval of exact start/stop commands are still required.

## Evidence and limits

Local smoke checks authenticate the actual page/assets, reject anonymous and
cross-origin access, check resource and socket settings, execute two endpoint
pairs beyond the seed case and repeat freshly, refuse unsupported/outside requests,
and compare all input graph/receipt hashes before/after. Chromium exercises the
actual package's Calculate, route layer, explicit save/reload, fresh calculation,
Start refusal and retained prior display on failed replacements. There are no
fixture fault headers or fixture APIs in the serving entrypoint.

These results are synthetic/local, not phone, VPS, physical coverage, capacity or
production acceptance. The previous owner evidence keeps its original tested
revision and validity. A future operator stage must retain original evidence and
create a new checked manifest/context; an old expired context is not refreshed by
restarting this image. If its import lineage is incompatible, refuse and review
that prerequisite separately rather than importing automatically.

## Explicit owner policy setup

The isolated banner contains **Use supported car settings**. The owner must click
it to select a two-point petrol/diesel car request with mandatory speed-camera
avoidance only and the other optional avoidance/journey settings off. This changes
the active device profile explicitly; it does not choose endpoints, calculate,
select a route or enable navigation. The production page has no such control.
The button refuses while a journey is active or a journey commit is pending.

The packaged Chromium acceptance uses this button and types coordinates through
the normal inputs. Earlier package acceptance seeded the narrow policy directly
in device storage; that did not establish that an owner could select it in the UI.
The original generic camera toggle requests additional camera categories that this
snapshot cannot verify. Those requests continue to refuse. Existing selected Pixel
6 and concurrency evidence is preserved at its original scope and revision.
