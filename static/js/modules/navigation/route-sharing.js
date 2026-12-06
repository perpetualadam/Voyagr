/**
 * @file Pure route-sharing payload and URL builders (no DOM, no network).
 * @module modules/navigation/route-sharing
 */
(function (root) {
    'use strict';

    function collectionText(value) {
        return String(value == null ? '' : value).replace(/[&<>"']/g, function (character) {
            return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character];
        });
    }

    function savedAction(name, id) {
        if (!(typeof id === 'number' && Number.isSafeInteger(id) || typeof id === 'string' && id.length > 0 && id.length <= 160)) return 'disabled';
        return 'onclick="' + collectionText(name + '(' + JSON.stringify(id) + ')') + '"';
    }

    function distanceAttrs(km) {
        var value = typeof km === 'number' || typeof km === 'string' && km.trim() ? Number(km) : NaN;
        return Number.isFinite(value) && value >= 0
            ? ' data-distance-meters="' + (value * 1000) + '" data-distance-style="route"' : '';
    }


    /**
     * Build the shareable route payload embedded in share links / QR codes.
     * @param {Object} route
     * @param {string} startLabel
     * @param {string} endLabel
     * @param {boolean} [includeGeometry=true]
     * @returns {Object}
     */
    function buildShareableRoutePayload(route, startLabel, endLabel, includeGeometry) {
        route = route || {};
        var payload = {
            start: startLabel,
            end: endLabel,
            distance: route.distance_km,
            time: route.time,
            fuel_cost: route.fuel_cost,
            fuel_pricing: route.fuel_pricing && JSON.parse(JSON.stringify(route.fuel_pricing)),
            toll_cost: route.toll_cost,
            caz_cost: route.caz_cost,
        };
        if (includeGeometry !== false) {
            payload.geometry = route.geometry;
        }
        return payload;
    }

    /**
     * Base64-encode a JSON-serializable payload for URL embedding.
     * @param {Object} payload
     * @returns {string}
     */
    function encodeRoutePayload(payload) {
        var json = JSON.stringify(payload);
        if (typeof btoa !== 'undefined') return btoa(json);
        return Buffer.from(json, 'utf8').toString('base64');
    }

    /**
     * @param {string} origin - e.g. window.location.origin
     * @param {string} encodedRoute
     * @returns {string}
     */
    function buildShareUrl(origin, encodedRoute) {
        return origin + '?route=' + encodedRoute;
    }

    /**
     * Decode a base64 route payload from a share URL.
     * @param {string} encoded
     * @returns {Object|null}
     */
    function decodeRoutePayload(encoded) {
        if (!encoded || typeof encoded !== 'string') return null;
        try {
            var json;
            if (typeof atob !== 'undefined') {
                json = atob(encoded);
            } else {
                json = Buffer.from(encoded, 'base64').toString('utf8');
            }
            var payload = JSON.parse(json);
            return payload && typeof payload === 'object' ? payload : null;
        } catch (e) {
            return null;
        }
    }

    /**
     * Read the `route` query param from a URL search string.
     * @param {string} search
     * @returns {string|null}
     */
    function extractRouteParamFromSearch(search) {
        try {
            return new URLSearchParams(search || '').get('route');
        } catch (e) {
            return null;
        }
    }

    /**
     * Remove the `route` query param from a full URL.
     * @param {string} href
     * @returns {string}
     */
    function stripRouteParamFromUrl(href) {
        var url = new URL(href);
        url.searchParams.delete('route');
        return url.pathname + url.search + url.hash;
    }

    /**
     * Parse duration minutes from shared payload time strings.
     * @param {string|number} time
     * @returns {number}
     */
    function parseSharedRouteDurationMinutes(time) {
        if (typeof time === 'number' && Number.isFinite(time)) return time;
        var parsed = parseInt(String(time || '').replace(/\D/g, ''), 10);
        return Number.isFinite(parsed) ? parsed : 0;
    }

    /**
     * Map a decoded share payload to lastCalculatedRoute fields.
     * @param {Object} payload
     * @returns {Object}
     */
    function buildLastCalculatedRouteFromSharedPayload(payload) {
        payload = payload || {};
        var distanceKm = payload.distance != null ? payload.distance : (payload.distance_km || 0);
        return {
            distance_km: distanceKm,
            time: payload.time,
            duration_minutes: parseSharedRouteDurationMinutes(payload.time),
            fuel_cost: payload.fuel_cost || 0,
            fuel_pricing: payload.fuel_pricing && JSON.parse(JSON.stringify(payload.fuel_pricing)),
            toll_cost: payload.toll_cost || 0,
            caz_cost: payload.caz_cost || 0,
            geometry: payload.geometry || null,
            destination: payload.end,
            destinationName: payload.end,
        };
    }

    /**
     * Display values for the route sharing summary panel.
     * @param {Object} route
     * @param {Object} fmt
     * @param {string} fmt.startLabel
     * @param {string} fmt.endLabel
     * @param {string} fmt.distanceText
     * @param {string} fmt.distUnit
     * @param {string} fmt.currencySymbol
     * @returns {Object}
     */
    function buildRouteShareSummaryValues(route, fmt) {
        route = route || {};
        fmt = fmt || {};
        var totalCost = parseFloat(route.fuel_cost || 0) +
            parseFloat(route.toll_cost || 0) +
            parseFloat(route.caz_cost || 0);
        return {
            startLabel: fmt.startLabel,
            endLabel: fmt.endLabel,
            distanceText: fmt.distanceText,
            distUnit: fmt.distUnit,
            durationText: route.time || 'N/A',
            totalCostText: fmt.currencySymbol + totalCost.toFixed(2),
            totalCost: totalCost,
        };
    }

    /**
     * WhatsApp share message body.
     * @param {Object} route
     * @param {Object} fmt
     * @returns {string}
     */
    function buildShareWhatsAppMessage(route, fmt) {
        route = route || {};
        fmt = fmt || {};
        var totalCost = parseFloat(route.fuel_cost || 0) +
            parseFloat(route.toll_cost || 0) +
            parseFloat(route.caz_cost || 0);
        return (
            '📍 Route from ' + fmt.startLabel + ' to ' + fmt.endLabel + '\n' +
            '📏 Distance: ' + fmt.distanceText + ' ' + fmt.distUnit + '\n' +
            '⏱️ Duration: ' + (route.time || 'N/A') + '\n' +
            '💰 Cost: ' + fmt.currencySymbol + totalCost.toFixed(2) + '\n\n' +
            'Shared via Voyagr Navigation'
        );
    }

    /**
     * @param {string} startLabel
     * @param {string} endLabel
     * @returns {string}
     */
    function buildShareEmailSubject(startLabel, endLabel) {
        return 'Route: ' + startLabel + ' to ' + endLabel;
    }

    /**
     * Email share body.
     * @param {Object} route
     * @param {Object} fmt
     * @returns {string}
     */
    function buildShareEmailBody(route, fmt) {
        route = route || {};
        fmt = fmt || {};
        var totalCost = parseFloat(route.fuel_cost || 0) +
            parseFloat(route.toll_cost || 0) +
            parseFloat(route.caz_cost || 0);
        return (
            "I'm sharing a route with you:\n\n" +
            'From: ' + fmt.startLabel + '\n' +
            'To: ' + fmt.endLabel + '\n' +
            'Distance: ' + fmt.distanceText + ' ' + fmt.distUnit + '\n' +
            'Duration: ' + (route.time || 'N/A') + '\n' +
            'Estimated Cost: ' + fmt.currencySymbol + totalCost.toFixed(2) + '\n\n' +
            'Shared via Voyagr Navigation'
        );
    }

    /**
     * @param {Object} route
     * @returns {number}
     */
    function computeSavedRouteTotalCost(route) {
        route = route || {};
        return parseFloat(route.fuel_cost || 0) +
            parseFloat(route.toll_cost || 0) +
            parseFloat(route.caz_cost || 0);
    }

    /**
     * @param {Object} route
     * @param {Object} opts
     * @returns {string}
     */
    function buildSavedRouteRowHtml(route, opts) {
        route = route || {};
        opts = opts || {};
        var totalCost = computeSavedRouteTotalCost(route).toFixed(2);
        return '<article class="journey-card saved-route-card">' +
            '<h4 class="journey-card-title">' + collectionText(route.name || 'Saved journey') + '</h4>' +
            '<p class="journey-card-endpoints">' + collectionText(route.start) + ' → ' + collectionText(route.end) + '</p>' +
            '<div class="journey-card-metrics"><span'+distanceAttrs(route.distance_km)+'>' + collectionText(opts.distanceText) + ' ' + collectionText(opts.distUnit) + '</span>' +
            '<span>' + collectionText(route.duration_minutes) + '</span><span title="Estimated cost">' + collectionText(opts.currencySymbol) + totalCost + '</span></div>' +
            '<div class="journey-card-actions">' +
            '<button type="button" class="collection-action collection-action--primary" '+savedAction('useSavedRoute',route.id)+' title="View saved journey" aria-label="View saved journey">' +
            '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2ZM9 3v16M15 5v16"/></svg><span>View journey</span></button>' +
            '<button type="button" class="collection-action collection-action--delete" '+savedAction('deleteSavedRoute',route.id)+' title="Delete saved route" aria-label="Delete saved route">' +
            '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7M14 10v7"/></svg><span>Delete</span></button></div></article>';
    }

    var QR_CODE_IMAGE_SIZE_PX = 200;

    /**
     * QR Server API image URL for a share link.
     * @param {string} shareLink
     * @param {number} [size=200]
     * @returns {string}
     */
    function buildQrCodeImageUrl(shareLink, size) {
        var px = Number(size) || QR_CODE_IMAGE_SIZE_PX;
        return 'https://api.qrserver.com/v1/create-qr-code/?size=' + px + 'x' + px +
            '&data=' + encodeURIComponent(shareLink || '');
    }

    /**
     * Inline style for the generated QR code image element.
     * @param {number} [size=200]
     * @returns {string}
     */
    function getQrCodeImageStyleCssText(size) {
        var px = Number(size) || QR_CODE_IMAGE_SIZE_PX;
        return 'width: ' + px + 'px; height: ' + px + 'px;';
    }

    /**
     * @param {Array<Object>} routes
     * @param {Object} opts
     * @returns {string}
     */
    function buildSavedRoutesListHtml(routes, opts) {
        if (!routes || routes.length === 0) {
            return '<div class="journey-list-empty" role="status">No saved routes yet</div>';
        }
        opts = opts || {};
        var html = '';
        for (var i = 0; i < routes.length; i++) {
            html += buildSavedRouteRowHtml(routes[i], {
                currencySymbol: opts.currencySymbol,
                distUnit: opts.distUnit,
                distanceText: opts.distanceTexts ? opts.distanceTexts[i] : opts.distanceText,
            });
        }
        return html;
    }

    var SAVED_ROUTES_STORAGE_KEY = 'savedRoutes';

    // Persist refusals, never permission. A saved inspection must not lose its
    // source scope and become eligible for explicit guidance after restoration.
    function inspectionRefusals(route) {
        var result={};
        var context=route && route.routing_context;
        var regional=context && context.scope==='PINNED_OSM_SNAPSHOT_RECORDS_ONLY' ||
            route && route.avoidance_assessment && route.avoidance_assessment.claim==='PINNED_OSM_SNAPSHOT_RECORDS_ONLY';
        var preview=regional || context && context.scope==='selected_fixture_graph_checks_only' ||
            route && route.avoidance_assessment && route.avoidance_assessment.claim==='selected_fixture_graph_checks_only';
        if(preview || route && route.navigation_allowed===false)result.navigation_allowed=false;
        if(preview || route && route.automatic_selection_allowed===false)result.automatic_selection_allowed=false;
        if(preview){
            result.routing_context=JSON.parse(JSON.stringify(context || {scope:'selected_fixture_graph_checks_only'}));
            result.routing_context.scope=regional?'PINNED_OSM_SNAPSHOT_RECORDS_ONLY':'selected_fixture_graph_checks_only';
            if(typeof route.source==='string')result.source=route.source;
        }
        return result;
    }

    /**
     * Plan for saving the current calculated route to local storage.
     * @param {Object} o
     * @param {Object|null|undefined} o.lastCalculatedRoute
     * @param {string} o.routeName
     * @param {string} o.startLabel
     * @param {string} o.endLabel
     * @param {number} [o.now]
     * @returns {Object}
     */
    function stopPreviewMetadata(route) {
        if(!route || !route.stop_semantics || route.stop_semantics.mode!=='continuous_no_turn_reset')return {};
        return {driving_duration_minutes:route.driving_duration_minutes,
            dwell_duration_minutes:route.dwell_duration_minutes,
            stop_semantics:Object.assign({},route.stop_semantics,{access_verification:'UNVERIFIED'}),
            navigation_allowed:false,automatic_selection_allowed:false};
    }

    function buildSaveCurrentRoutePlan(o) {
        o = o || {};
        if (!o.lastCalculatedRoute) {
            return { ok: false, errorStatusMessage: 'No route calculated yet' };
        }
        var routeName = String(o.routeName || '').trim();
        if (!routeName) {
            return { ok: false, errorStatusMessage: 'Please enter a route name' };
        }
        var route = o.lastCalculatedRoute;
        var now = o.now != null ? o.now : Date.now();
        return {
            ok: true,
            savedRoute: {
                ...inspectionRefusals(route),
                ...stopPreviewMetadata(route),
                id: now,
                name: routeName,
                start: o.startLabel,
                end: o.endLabel,
                distance_km: route.distance_km,
                duration_minutes: route.duration_minutes != null ? route.duration_minutes : route.time,
                fuel_cost: route.fuel_cost,
                fuel_pricing: route.fuel_pricing && JSON.parse(JSON.stringify(route.fuel_pricing)),
                toll_cost: route.toll_cost,
                caz_cost: route.caz_cost,
                geometry: route.geometry,
                geometry_precision: route.geometry_precision,
                journey_context: route.journey_context,
                maneuvers: route.maneuvers,
                leg_geometry_ranges: route.leg_geometry_ranges,
                geometry_complete: route.geometry_complete,
                timestamp: new Date(now).toISOString(),
            },
            storageKey: SAVED_ROUTES_STORAGE_KEY,
            routeNameInputId: 'routeName',
            successStatusMessage: 'Route "' + routeName + '" saved!',
            reloadList: true,
            persistProfile: true,
        };
    }

    /**
     * Execute plan for saveCurrentRoute side effects.
     * @param {Object} plan - from buildSaveCurrentRoutePlan
     * @returns {Object}
     */
    function buildSaveCurrentRouteExecutePlan(plan) {
        plan = plan || {};
        if (!plan.ok) {
            return {
                shouldSave: false,
                errorStatusMessage: plan.errorStatusMessage,
            };
        }
        return {
            shouldSave: true,
            savedRoute: plan.savedRoute,
            storageKey: plan.storageKey,
            routeNameInputId: plan.routeNameInputId,
            clearRouteNameInput: true,
            successStatusMessage: plan.successStatusMessage,
            reloadList: !!plan.reloadList,
            persistProfile: !!plan.persistProfile,
        };
    }

    /**
     * Input assembly for loadSavedRoutes list HTML.
     * @param {Array<Object>} savedRoutes
     * @param {Object} fmt
     * @param {function(number): string} fmt.convertDistance
     * @param {string} fmt.currencySymbol
     * @param {string} fmt.distUnit
     * @returns {Object}
     */
    function buildLoadSavedRoutesListInputPlan(savedRoutes, fmt) {
        fmt = fmt || {};
        var routes = savedRoutes || [];
        return {
            savedRoutes: routes,
            currencySymbol: fmt.currencySymbol,
            distUnit: fmt.distUnit,
            distanceTexts: routes.map(function (route) {
                return typeof fmt.convertDistance === 'function'
                    ? fmt.convertDistance(route.distance_km)
                    : String(route.distance_km);
            }),
            listContainerId: 'savedRoutesList',
        };
    }

    /**
     * Execute plan for rendering the saved routes list.
     * @param {Object} input - from buildLoadSavedRoutesListInputPlan
     * @returns {Object}
     */
    function buildLoadSavedRoutesExecutePlan(input) {
        input = input || {};
        return {
            shouldRender: true,
            listContainerId: input.listContainerId || 'savedRoutesList',
            listHtml: buildSavedRoutesListHtml(input.savedRoutes, {
                currencySymbol: input.currencySymbol,
                distUnit: input.distUnit,
                distanceTexts: input.distanceTexts,
            }),
        };
    }

    /**
     * Plan for loading a saved route into the navigation form.
     * @param {number|string} routeId
     * @param {Array<Object>} savedRoutes
     * @returns {Object}
     */
    function buildUseSavedRoutePlan(routeId, savedRoutes) {
        var routes = savedRoutes || [];
        var route = null;
        for (var i = 0; i < routes.length; i++) {
            if (routes[i].id === routeId) {
                route = routes[i];
                break;
            }
        }
        if (!route) {
            return { ok: false };
        }
        var restoredContext=route.journey_context && JSON.parse(JSON.stringify(route.journey_context));
        if(!restoredContext)restoredContext={version:1,purpose:'planning',origin:{kind:'unknown',coordinates:null},destination:{kind:'unknown',coordinates:null}};
        if(restoredContext){
            ['origin','destination'].forEach(function(field){if(restoredContext[field])restoredContext[field]=Object.assign({},restoredContext[field],{source_kind:restoredContext[field].source_kind&&restoredContext[field].source_kind!=='unknown'?restoredContext[field].source_kind:restoredContext[field].kind,kind:restoredContext[field].kind==='unknown'?'unknown':'saved'});});
            if(Array.isArray(restoredContext.ordered_stops))restoredContext.ordered_stops=restoredContext.ordered_stops.map(function(stop){return Object.assign({},stop,{source_kind:stop.source_kind&&stop.source_kind!=='unknown'?stop.source_kind:stop.kind,kind:stop.kind==='unknown'?'unknown':'saved'});});
            if(Array.isArray(restoredContext.ordered_visits))restoredContext.ordered_visits=restoredContext.ordered_visits.map(function(visit){return Object.assign({},visit,{source_kind:visit.source_kind&&visit.source_kind!=='unknown'?visit.source_kind:visit.kind,kind:visit.kind==='unknown'?'unknown':'saved'});});
        }
        return {
            ok: true,
            startLabel: route.start,
            endLabel: route.end,
            lastCalculatedRoutePatch: {
                ...inspectionRefusals(route),
                ...stopPreviewMetadata(route),
                id: route.id,
                saved_origin_label: route.start,
                navigation_resume_requires_fresh_gps: true,
                distance_km: route.distance_km,
                time: route.duration_minutes,
                ...(route.stop_semantics && route.stop_semantics.mode==='continuous_no_turn_reset'?{duration_minutes:route.duration_minutes}:{}),
                fuel_cost: route.fuel_cost,
                fuel_pricing: route.fuel_pricing && JSON.parse(JSON.stringify(route.fuel_pricing)),
                toll_cost: route.toll_cost,
                caz_cost: route.caz_cost,
                geometry: route.geometry,
                journey_context: restoredContext,
                maneuvers: route.maneuvers,
                leg_geometry_ranges: route.leg_geometry_ranges,
                geometry_complete: route.geometry_complete,
                geometry_precision: route.geometry_precision === 5 ? 5 : 6,
                destination: route.journey_context && route.journey_context.destination && Array.isArray(route.journey_context.destination.coordinates) ? route.journey_context.destination.coordinates.join(',') : route.end,
                destinationName: route.end,
            },
            successStatusMessage: 'Saved journey is preview only; recalculate before navigation.',
            switchTab: 'routePreview',
        };
    }

    /**
     * Plan for deleting a saved route after user confirmation.
     * @param {number|string} routeId
     * @returns {Object}
     */
    function buildDeleteSavedRoutePlan(routeId) {
        return {
            confirmMessage: 'Delete this saved route?',
            routeId: routeId,
            storageKey: SAVED_ROUTES_STORAGE_KEY,
            successStatusMessage: 'Route deleted',
            reloadList: true,
            persistProfile: true,
        };
    }

    /**
     * Execute plan for deleteSavedRoute persistence side effects.
     * @param {Object} plan - from buildDeleteSavedRoutePlan
     * @param {Array<Object>} savedRoutes
     * @returns {Object}
     */
    function buildDeleteSavedRouteExecutePlan(plan, savedRoutes) {
        plan = plan || {};
        var routes = (savedRoutes || []).filter(function (route) {
            return route.id !== plan.routeId;
        });
        return {
            shouldPersist: true,
            storageKey: plan.storageKey,
            nextRoutes: routes,
            successStatusMessage: plan.successStatusMessage,
            reloadList: !!plan.reloadList,
            persistProfile: !!plan.persistProfile,
        };
    }

    /**
     * Input assembly for saveCurrentRoute handler.
     * @param {Object} o
     * @returns {Object}
     */
    function buildCollectSaveCurrentRouteInputPlan(o) {
        return o || {};
    }

    /**
     * Entry orchestration plan for saveCurrentRoute handler.
     * @param {Object} input - from buildCollectSaveCurrentRouteInputPlan
     * @returns {Object}
     */
    function buildSaveCurrentRouteEntryOrchestrationPlan(input) {
        var plan = buildSaveCurrentRoutePlan(input);
        return {
            execute: buildSaveCurrentRouteExecutePlan(plan),
        };
    }

    /**
     * Entry orchestration plan for loadSavedRoutes handler.
     * @param {Array<Object>} savedRoutes
     * @param {Object} fmt
     * @returns {Object}
     */
    function buildLoadSavedRoutesEntryOrchestrationPlan(savedRoutes, fmt) {
        return {
            execute: buildLoadSavedRoutesExecutePlan(
                buildLoadSavedRoutesListInputPlan(savedRoutes, fmt)
            ),
        };
    }

    /**
     * Entry orchestration plan for useSavedRoute handler.
     * @param {number|string} routeId
     * @param {Array<Object>} savedRoutes
     * @returns {Object}
     */
    function buildUseSavedRouteEntryOrchestrationPlan(routeId, savedRoutes) {
        return {
            plan: buildUseSavedRoutePlan(routeId, savedRoutes),
        };
    }

    /**
     * Entry orchestration plan for deleteSavedRoute handler.
     * @param {number|string} routeId
     * @param {Array<Object>} savedRoutes
     * @returns {Object}
     */
    function buildDeleteSavedRouteEntryOrchestrationPlan(routeId, savedRoutes) {
        var deletePlan = buildDeleteSavedRoutePlan(routeId);
        return {
            deletePlan: deletePlan,
            execute: buildDeleteSavedRouteExecutePlan(deletePlan, savedRoutes),
        };
    }

    /**
     * Input assembly for prepareRouteSharing summary values.
     * @param {Object} o
     * @returns {Object}
     */
    function buildPrepareRouteSharingInputPlan(o) {
        o = o || {};
        return {
            route: o.route,
            startLabel: o.startLabel,
            endLabel: o.endLabel,
            distanceText: o.distanceText,
            distUnit: o.distUnit,
            currencySymbol: o.currencySymbol,
        };
    }

    /**
     * Execute plan for writing route share summary fields to the DOM.
     * @param {Object} input - from buildPrepareRouteSharingInputPlan
     * @returns {Object}
     */
    function buildPrepareRouteSharingExecutePlan(input) {
        input = input || {};
        if (!input.route) {
            return {
                shouldPrepare: false,
                errorStatusMessage: 'No route calculated yet',
            };
        }
        var summary = buildRouteShareSummaryValues(input.route, input);
        return {
            shouldPrepare: true,
            summary: summary,
            elementPatches: {
                shareStart: 'Start: ' + summary.startLabel,
                shareEnd: 'End: ' + summary.endLabel,
                shareDistance: 'Distance: ' + summary.distanceText + ' ' + summary.distUnit,
                shareTime: 'Duration: ' + summary.durationText,
                shareCost: 'Total Cost: ' + summary.totalCostText,
            },
        };
    }

    /**
     * Apply plan for prepareRouteSharing handler side effects.
     * @param {Object} [execute] - from buildPrepareRouteSharingExecutePlan
     * @returns {Object}
     */
    function buildPrepareRouteSharingApplyPlan(execute) {
        execute = execute || {};
        if (!execute.shouldPrepare) {
            return {
                shouldApply: false,
                errorStatusMessage: execute.errorStatusMessage,
            };
        }
        return {
            shouldApply: true,
            elementPatches: execute.elementPatches || {},
            costLogMessage: '[Cost] Route sharing prepared with costs:',
            costLogTotalCost: execute.summary ? execute.summary.totalCost : 0,
        };
    }

    /**
     * Orchestration plan for prepareRouteSharing entry.
     * @param {Object} [input] - from buildPrepareRouteSharingInputPlan
     * @returns {Object}
     */
    function buildPrepareRouteSharingOrchestrationPlan(input) {
        var execute = buildPrepareRouteSharingExecutePlan(input);
        return {
            execute: execute,
            apply: buildPrepareRouteSharingApplyPlan(execute),
        };
    }

    /**
     * Input assembly for encoded share link generation.
     * @param {Object} o
     * @returns {Object}
     */
    function buildEncodedShareLinkInputPlan(o) {
        o = o || {};
        return {
            route: o.route,
            startLabel: o.startLabel,
            endLabel: o.endLabel,
            origin: o.origin,
            includeGeometry: o.includeGeometry !== false,
        };
    }

    /**
     * Plan for building an encoded share URL from the current route.
     * @param {Object} input - from buildEncodedShareLinkInputPlan
     * @returns {Object}
     */
    function buildEncodedShareLinkPlan(input) {
        input = input || {};
        if (!input.route) {
            return { ok: false, errorStatusMessage: 'No route calculated yet' };
        }
        var payload = buildShareableRoutePayload(
            input.route,
            input.startLabel,
            input.endLabel,
            input.includeGeometry
        );
        var encodedRoute = encodeRoutePayload(payload);
        return {
            ok: true,
            shareLink: buildShareUrl(input.origin, encodedRoute),
            encodedRoute: encodedRoute,
        };
    }

    /**
     * Orchestration plan for buildEncodedShareLink entry from runtime input.
     * @param {Object} [input] - from buildEncodedShareLinkInputPlan
     * @returns {Object}
     */
    function buildEncodedShareLinkOrchestrationPlan(input) {
        return {
            input: input,
            plan: buildEncodedShareLinkPlan(input),
        };
    }

    /**
     * Execute plan for showing a generated share link in the UI.
     * @param {Object} linkPlan - from buildEncodedShareLinkPlan
     * @returns {Object}
     */
    function buildShareLinkGenerateExecutePlan(linkPlan) {
        linkPlan = linkPlan || {};
        if (!linkPlan.ok) {
            return {
                shouldGenerate: false,
                errorStatusMessage: linkPlan.errorStatusMessage,
            };
        }
        return {
            shouldGenerate: true,
            shareLink: linkPlan.shareLink,
            shareLinkInputId: 'shareLink',
            showContainerId: 'shareLinkContainer',
            hideContainerId: 'qrCodeContainer',
            successStatusMessage: 'Share link generated!',
        };
    }

    /**
     * DOM execute plan for showing a generated share link in the UI.
     * @param {Object} linkPlan - from buildEncodedShareLinkPlan
     * @returns {Object}
     */
    function buildGenerateShareLinkDomExecutePlan(linkPlan) {
        var execute = buildShareLinkGenerateExecutePlan(linkPlan);
        if (!execute.shouldGenerate) {
            return execute;
        }
        return {
            shouldGenerate: true,
            shareLink: execute.shareLink,
            shareLinkInputId: execute.shareLinkInputId,
            showContainerId: execute.showContainerId,
            showContainerDisplay: 'block',
            hideContainerId: execute.hideContainerId,
            hideContainerDisplay: 'none',
            successStatusMessage: execute.successStatusMessage,
            successStatusType: 'success',
        };
    }

    /**
     * Entry orchestration plan for generateShareLink handler.
     * @param {Object} [linkPlan] - from buildEncodedShareLinkPlan
     * @returns {Object}
     */
    function buildGenerateShareLinkEntryOrchestrationPlan(linkPlan) {
        return {
            execute: buildGenerateShareLinkDomExecutePlan(linkPlan),
        };
    }

    /**
     * Execute plan for generating and mounting a route QR code.
     * @param {Object} linkPlan - from buildEncodedShareLinkPlan
     * @returns {Object}
     */
    function buildQrCodeGenerateExecutePlan(linkPlan) {
        linkPlan = linkPlan || {};
        if (!linkPlan.ok) {
            return {
                shouldGenerate: false,
                errorStatusMessage: linkPlan.errorStatusMessage,
            };
        }
        return {
            shouldGenerate: true,
            shareLink: linkPlan.shareLink,
            qrContainerId: 'qrCode',
            qrCodeContainerId: 'qrCodeContainer',
            shareLinkContainerId: 'shareLinkContainer',
            successStatusMessage: 'QR code generated!',
            storeQrImageUrl: true,
        };
    }

    /**
     * DOM execute plan for mounting a generated QR code image.
     * @param {Object} linkPlan - from buildEncodedShareLinkPlan
     * @returns {Object}
     */
    function buildGenerateQrCodeDomExecutePlan(linkPlan) {
        var execute = buildQrCodeGenerateExecutePlan(linkPlan);
        if (!execute.shouldGenerate) {
            return execute;
        }
        return {
            shouldGenerate: true,
            shareLink: execute.shareLink,
            qrImageUrl: buildQrCodeImageUrl(execute.shareLink),
            qrContainerId: execute.qrContainerId,
            qrCodeContainerId: execute.qrCodeContainerId,
            shareLinkContainerId: execute.shareLinkContainerId,
            imageAlt: 'Route QR Code',
            imageStyleCssText: getQrCodeImageStyleCssText(),
            clearQrContainer: true,
            showQrCodeContainer: true,
            hideShareLinkContainer: true,
            storeQrImageUrl: execute.storeQrImageUrl,
            successStatusMessage: execute.successStatusMessage,
            successStatusType: 'success',
        };
    }

    /**
     * Entry orchestration plan for generateQRCode handler.
     * @param {Object} [linkPlan] - from buildEncodedShareLinkPlan
     * @returns {Object}
     */
    function buildGenerateQrCodeEntryOrchestrationPlan(linkPlan) {
        return {
            execute: buildGenerateQrCodeDomExecutePlan(linkPlan),
        };
    }

    /**
     * Input assembly for route share formatting (labels, distance, currency).
     * @param {Object} [o]
     * @returns {Object}
     */
    function buildRouteShareFormatInputPlan(o) {
        o = o || {};
        return {
            startLabel: o.startLabel,
            endLabel: o.endLabel,
            distanceText: o.distanceText,
            distUnit: o.distUnit,
            currencySymbol: o.currencySymbol,
        };
    }

    /**
     * Plan for sharing a route via WhatsApp.
     * @param {Object|null|undefined} route
     * @param {Object} fmt
     * @returns {Object}
     */
    function buildShareViaWhatsAppPlan(route, fmt) {
        if (!route) {
            return { ok: false, errorStatusMessage: 'No route calculated yet' };
        }
        return {
            ok: true,
            message: buildShareWhatsAppMessage(route, fmt),
            statusMessage: 'Opening WhatsApp...',
            whatsAppUrlPrefix: 'https://wa.me/?text=',
        };
    }

    /**
     * Plan for sharing a route via email.
     * @param {Object|null|undefined} route
     * @param {Object} fmt
     * @returns {Object}
     */
    function buildShareViaEmailPlan(route, fmt) {
        fmt = fmt || {};
        if (!route) {
            return { ok: false, errorStatusMessage: 'No route calculated yet' };
        }
        return {
            ok: true,
            subject: buildShareEmailSubject(fmt.startLabel, fmt.endLabel),
            body: buildShareEmailBody(route, fmt),
            statusMessage: 'Opening email client...',
            mailtoPrefix: 'mailto:?subject=',
        };
    }

    /**
     * Execute plan for opening WhatsApp with a share message.
     * @param {Object} plan - from buildShareViaWhatsAppPlan
     * @returns {Object}
     */
    function buildShareViaWhatsAppExecutePlan(plan) {
        plan = plan || {};
        if (!plan.ok) {
            return {
                shouldShare: false,
                errorStatusMessage: plan.errorStatusMessage,
                errorStatusType: 'error',
            };
        }
        return {
            shouldShare: true,
            openUrl: plan.whatsAppUrlPrefix + encodeURIComponent(plan.message),
            openInNewTab: true,
            statusMessage: plan.statusMessage,
            statusType: 'success',
        };
    }

    /**
     * Execute plan for opening the email client with a share message.
     * @param {Object} plan - from buildShareViaEmailPlan
     * @returns {Object}
     */
    function buildShareViaEmailExecutePlan(plan) {
        plan = plan || {};
        if (!plan.ok) {
            return {
                shouldShare: false,
                errorStatusMessage: plan.errorStatusMessage,
                errorStatusType: 'error',
            };
        }
        return {
            shouldShare: true,
            mailtoUrl: plan.mailtoPrefix
                + encodeURIComponent(plan.subject)
                + '&body='
                + encodeURIComponent(plan.body),
            statusMessage: plan.statusMessage,
            statusType: 'success',
        };
    }

    /**
     * Orchestration plan for loading a shared route from URL query params.
     * @param {string} search
     * @returns {Object}
     */
    function buildLoadSharedRouteFromUrlOrchestrationPlan(search) {
        var encoded = extractRouteParamFromSearch(search);
        if (!encoded) {
            return { shouldLoad: false };
        }
        var payload = decodeRoutePayload(encoded);
        if (!payload || !payload.start || !payload.end) {
            return {
                shouldLoad: false,
                invalidPayloadLog: '[RouteSharing] Invalid shared route payload in URL',
            };
        }
        return {
            shouldLoad: true,
            payload: payload,
            startInputId: 'start',
            endInputId: 'end',
        };
    }

    /**
     * Execute plan after a valid shared-route URL payload is decoded.
     * @param {Object} orch - from buildLoadSharedRouteFromUrlOrchestrationPlan
     * @param {string} href
     * @returns {Object}
     */
    function buildLoadSharedRouteFromUrlExecutePlan(orch, href) {
        orch = orch || {};
        if (!orch.shouldLoad) {
            return { shouldApply: false };
        }
        var lastRoute = buildLastCalculatedRouteFromSharedPayload(orch.payload);
        return {
            shouldApply: true,
            startLabel: orch.payload.start,
            endLabel: orch.payload.end,
            startInputId: orch.startInputId || 'start',
            endInputId: orch.endInputId || 'end',
            lastCalculatedRoute: lastRoute,
            cleanUrl: stripRouteParamFromUrl(href),
            urlCleanupFailedLog: '[RouteSharing] URL cleanup failed:',
            showRoutePreview: !!lastRoute.geometry,
            previewSkipMapDisplay: false,
            successStatusMessage: 'Shared route loaded',
        };
    }

    /**
     * Entry orchestration plan for loadSharedRouteFromUrl handler.
     * @param {string} [search]
     * @param {string} [href]
     * @returns {Object}
     */
    function buildLoadSharedRouteFromUrlEntryOrchestrationPlan(search, href) {
        var orch = buildLoadSharedRouteFromUrlOrchestrationPlan(search);
        if (!orch.shouldLoad) {
            return {
                shouldLoad: false,
                invalidPayloadLog: orch.invalidPayloadLog,
            };
        }
        return {
            shouldLoad: true,
            execute: buildLoadSharedRouteFromUrlExecutePlan(orch, href),
        };
    }

    /**
     * Execute plan for copying the share link input to clipboard.
     * @returns {Object}
     */
    function buildCopyShareLinkExecutePlan() {
        return {
            shouldCopy: true,
            shareLinkInputId: 'shareLink',
            successStatusMessage: 'Link copied to clipboard!',
            successStatusType: 'success',
        };
    }

    /**
     * Entry orchestration plan for copyShareLink handler.
     * @returns {Object}
     */
    function buildCopyShareLinkEntryOrchestrationPlan() {
        return {
            execute: buildCopyShareLinkExecutePlan(),
        };
    }

    /**
     * Execute plan for downloading the generated QR code image.
     * @param {string|null|undefined} qrImageUrl
     * @returns {Object}
     */
    function buildDownloadQrCodeExecutePlan(qrImageUrl) {
        if (!qrImageUrl) {
            return {
                shouldDownload: false,
                errorStatusMessage: 'Generate QR code first',
                errorStatusType: 'error',
            };
        }
        return {
            shouldDownload: true,
            imageUrl: qrImageUrl,
            downloadFileName: 'route-qr-code.png',
            successStatusMessage: 'QR code downloaded!',
            successStatusType: 'success',
        };
    }

    /**
     * Entry orchestration plan for downloadQRCode handler.
     * @param {string|null|undefined} qrImageUrl
     * @returns {Object}
     */
    function buildDownloadQrCodeEntryOrchestrationPlan(qrImageUrl) {
        return {
            execute: buildDownloadQrCodeExecutePlan(qrImageUrl),
        };
    }

    /**
     * Entry orchestration plan for shareViaWhatsApp handler.
     * @param {Object|null|undefined} route
     * @param {Object} fmt
     * @returns {Object}
     */
    function buildShareViaWhatsAppEntryOrchestrationPlan(route, fmt) {
        return {
            execute: buildShareViaWhatsAppExecutePlan(buildShareViaWhatsAppPlan(route, fmt)),
        };
    }

    /**
     * Entry orchestration plan for shareViaEmail handler.
     * @param {Object|null|undefined} route
     * @param {Object} fmt
     * @returns {Object}
     */
    function buildShareViaEmailEntryOrchestrationPlan(route, fmt) {
        return {
            execute: buildShareViaEmailExecutePlan(buildShareViaEmailPlan(route, fmt)),
        };
    }

    var api = {
        buildShareableRoutePayload: buildShareableRoutePayload,
        encodeRoutePayload: encodeRoutePayload,
        decodeRoutePayload: decodeRoutePayload,
        extractRouteParamFromSearch: extractRouteParamFromSearch,
        stripRouteParamFromUrl: stripRouteParamFromUrl,
        parseSharedRouteDurationMinutes: parseSharedRouteDurationMinutes,
        buildLastCalculatedRouteFromSharedPayload: buildLastCalculatedRouteFromSharedPayload,
        buildShareUrl: buildShareUrl,
        buildRouteShareSummaryValues: buildRouteShareSummaryValues,
        buildShareWhatsAppMessage: buildShareWhatsAppMessage,
        buildShareEmailSubject: buildShareEmailSubject,
        buildShareEmailBody: buildShareEmailBody,
        computeSavedRouteTotalCost: computeSavedRouteTotalCost,
        buildSavedRouteRowHtml: buildSavedRouteRowHtml,
        buildSavedRoutesListHtml: buildSavedRoutesListHtml,
        SAVED_ROUTES_STORAGE_KEY: SAVED_ROUTES_STORAGE_KEY,
        buildSaveCurrentRoutePlan: buildSaveCurrentRoutePlan,
        buildSaveCurrentRouteExecutePlan: buildSaveCurrentRouteExecutePlan,
        buildLoadSavedRoutesListInputPlan: buildLoadSavedRoutesListInputPlan,
        buildLoadSavedRoutesExecutePlan: buildLoadSavedRoutesExecutePlan,
        buildUseSavedRoutePlan: buildUseSavedRoutePlan,
        buildDeleteSavedRoutePlan: buildDeleteSavedRoutePlan,
        buildDeleteSavedRouteExecutePlan: buildDeleteSavedRouteExecutePlan,
        buildCollectSaveCurrentRouteInputPlan: buildCollectSaveCurrentRouteInputPlan,
        buildSaveCurrentRouteEntryOrchestrationPlan: buildSaveCurrentRouteEntryOrchestrationPlan,
        buildLoadSavedRoutesEntryOrchestrationPlan: buildLoadSavedRoutesEntryOrchestrationPlan,
        buildUseSavedRouteEntryOrchestrationPlan: buildUseSavedRouteEntryOrchestrationPlan,
        buildDeleteSavedRouteEntryOrchestrationPlan: buildDeleteSavedRouteEntryOrchestrationPlan,
        buildPrepareRouteSharingInputPlan: buildPrepareRouteSharingInputPlan,
        buildPrepareRouteSharingExecutePlan: buildPrepareRouteSharingExecutePlan,
        buildPrepareRouteSharingApplyPlan: buildPrepareRouteSharingApplyPlan,
        buildPrepareRouteSharingOrchestrationPlan: buildPrepareRouteSharingOrchestrationPlan,
        buildEncodedShareLinkInputPlan: buildEncodedShareLinkInputPlan,
        buildEncodedShareLinkPlan: buildEncodedShareLinkPlan,
        buildEncodedShareLinkOrchestrationPlan: buildEncodedShareLinkOrchestrationPlan,
        buildShareLinkGenerateExecutePlan: buildShareLinkGenerateExecutePlan,
        buildGenerateShareLinkDomExecutePlan: buildGenerateShareLinkDomExecutePlan,
        buildGenerateShareLinkEntryOrchestrationPlan: buildGenerateShareLinkEntryOrchestrationPlan,
        buildQrCodeGenerateExecutePlan: buildQrCodeGenerateExecutePlan,
        buildGenerateQrCodeDomExecutePlan: buildGenerateQrCodeDomExecutePlan,
        buildGenerateQrCodeEntryOrchestrationPlan: buildGenerateQrCodeEntryOrchestrationPlan,
        buildRouteShareFormatInputPlan: buildRouteShareFormatInputPlan,
        buildShareViaWhatsAppPlan: buildShareViaWhatsAppPlan,
        buildShareViaEmailPlan: buildShareViaEmailPlan,
        buildShareViaWhatsAppExecutePlan: buildShareViaWhatsAppExecutePlan,
        buildShareViaEmailExecutePlan: buildShareViaEmailExecutePlan,
        buildLoadSharedRouteFromUrlOrchestrationPlan: buildLoadSharedRouteFromUrlOrchestrationPlan,
        buildLoadSharedRouteFromUrlExecutePlan: buildLoadSharedRouteFromUrlExecutePlan,
        buildLoadSharedRouteFromUrlEntryOrchestrationPlan: buildLoadSharedRouteFromUrlEntryOrchestrationPlan,
        buildCopyShareLinkExecutePlan: buildCopyShareLinkExecutePlan,
        buildCopyShareLinkEntryOrchestrationPlan: buildCopyShareLinkEntryOrchestrationPlan,
        buildDownloadQrCodeExecutePlan: buildDownloadQrCodeExecutePlan,
        buildDownloadQrCodeEntryOrchestrationPlan: buildDownloadQrCodeEntryOrchestrationPlan,
        buildShareViaWhatsAppEntryOrchestrationPlan: buildShareViaWhatsAppEntryOrchestrationPlan,
        buildShareViaEmailEntryOrchestrationPlan: buildShareViaEmailEntryOrchestrationPlan,
        QR_CODE_IMAGE_SIZE_PX: QR_CODE_IMAGE_SIZE_PX,
        buildQrCodeImageUrl: buildQrCodeImageUrl,
        getQrCodeImageStyleCssText: getQrCodeImageStyleCssText,
    };

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = api;
    }
    root.VoyagrRouteSharing = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
