/**
 * @file Turn-by-turn navigation start/stop lifecycle orchestration.
 * Extracted from voyagr-app.js to shrink the monolith; receives live deps via bind().
 */
(function (root) {
    'use strict';

    var runtime = null;
    var preserveStoppedPersistence=false;

    var navigationFailure = null;
    var startEpoch = 0;
    var navigationStarting = false;
    var routeStarted = false;
    var routeInProgress = false;
    var wakeRequest = null, wakeRetryTimer = null, wakeRetries = 0, wakeEpoch = 0;
    function clearWakeRetry() { clearTimeout(wakeRetryTimer); wakeRetryTimer=null; }
    function wakeVisible() { return typeof document==='undefined' || document.visibilityState==='visible'; }
    function retryWakeLock() {
        if (!getRouteInProgress() || !wakeVisible() || wakeRetryTimer || wakeRetries>=3) return;
        const delays=[1000,3000,10000];
        wakeRetryTimer=setTimeout(function(){wakeRetryTimer=null;ensureNavWakeLock({retry:true});},delays[wakeRetries++]);
    }
    var currentRouteSteps = [];
    var currentStepIndex = 0;
    var nextManeuverDistance = 0;
    var routePolyline = null;
    var lastSnappedRouteIndex = 0;

    var lastTurnDetectRouteVertexIndex = 0;
    var navigationArrivalTriggered = false;
    var navigationArrivalZoneSince = 0;
    var navTraveledMeters = 0;
    var navOdometerLastGeo = null;
    var navStartedAt = 0;

    function getRouteStarted() { return routeStarted; }
    function setRouteStarted(val) { routeStarted = !!val; }
    function getRouteInProgress() { return routeInProgress; }
    function setRouteInProgress(val) {
        if (routeInProgress!==!!val) { wakeEpoch++; wakeRequest=null; clearWakeRetry(); wakeRetries=0; }
        routeInProgress = !!val;
        if (typeof window !== 'undefined') window.dispatchEvent(new window.Event('voyagr:journey-state-change'));
    }
    function getCurrentRouteSteps() { return currentRouteSteps; }
    function setCurrentRouteSteps(val) { currentRouteSteps = val; }
    function getCurrentStepIndex() { return currentStepIndex; }
    function setCurrentStepIndex(val) { currentStepIndex = val; }
    function getNextManeuverDistance() { return nextManeuverDistance; }
    function setNextManeuverDistance(val) { nextManeuverDistance = val; }
    function getRoutePolyline() { return routePolyline; }
    function setRoutePolyline(val) {
        if(root.VoyagrRouteWarnings)root.VoyagrRouteWarnings.invalidate();
        routePolyline = val;
        var poi = root.VoyagrPoiSearchOrchestration;
        if(poi&&typeof poi.invalidateAlongRouteForGeometry==='function'){
            try{poi.invalidateAlongRouteForGeometry(val);}catch(_error){console.warn('[POI] Route search cleanup failed');}
        }
    }
    function getLastSnappedRouteIndex() { return lastSnappedRouteIndex; }
    function setLastSnappedRouteIndex(val) { lastSnappedRouteIndex = val; }

    function getLastTurnDetectRouteVertexIndex() { return lastTurnDetectRouteVertexIndex; }
    function setLastTurnDetectRouteVertexIndex(val) { lastTurnDetectRouteVertexIndex = val; }
    function getNavigationArrivalTriggered() { return navigationArrivalTriggered; }
    function setNavigationArrivalTriggered(val) { navigationArrivalTriggered = !!val; }
    function getNavigationArrivalZoneSince() { return navigationArrivalZoneSince; }
    function setNavigationArrivalZoneSince(val) { navigationArrivalZoneSince = val; }
    function getNavTraveledMeters() { return navTraveledMeters; }
    function setNavTraveledMeters(val) { navTraveledMeters = val; }
    function getNavOdometerLastGeo() { return navOdometerLastGeo; }
    function setNavOdometerLastGeo(val) { navOdometerLastGeo = val; }
    function getNavStartedAt() { return navStartedAt; }
    function setNavStartedAt(val) { navStartedAt = val; }

    function resetNavigationArrivalState() {
        setNavigationArrivalTriggered(false);
        setNavigationArrivalZoneSince(0);
    }

    function rt() {
        if (!runtime) {
            throw new Error('[NavigationLifecycle] Orchestration runtime not bound');
        }
        return runtime;
    }

    function getNavigationStarting() { return navigationStarting; }
    function getNavigationFailure() { return navigationFailure; }
    function failNavigation(reason) {
        var retainedJourney=false;
        try{
            const modes=root.VoyagrJourneyModes;
            if(modes&&modes.retainLiveJourney)modes.retainLiveJourney();
            retainedJourney=!!(modes&&modes.getContinuation&&modes.getContinuation(window.lastCalculatedRoute));
        }catch(_){/* Never delay a safety stop. */}
        navigationFailure = reason || 'navigation_initialization_failed';
        startEpoch++; navigationStarting = false;
        setRouteInProgress(false); setRouteStarted(false);
        setCurrentRouteSteps([]); setCurrentStepIndex(0); setNextManeuverDistance(0);
        resetNavigationArrivalState();
        if (root.VoyagrNavigationSafetyUX) root.VoyagrNavigationSafetyUX.reset();
        const call = runtime && runtime.call;
        for (const name of ['stopLiveDataRefresh','stopAutoTrafficUpdates','stopRouteTrafficUpdates',
            'clearInitialETAAnnouncement','clearRerouteFailureRetries','hideTurnInstructionWidget',
            'hideJourneySummaryBar','updateNavigationFabVisibility','cancelNavigationSpeech','clearPersistedRoute']) {
            try { if(name==='clearPersistedRoute'&&(retainedJourney||root.VoyagrJourneyModes&&root.VoyagrJourneyModes.isJourneyCommitPending&&root.VoyagrJourneyModes.isJourneyCommitPending()))continue; if (call && typeof call[name] === 'function') call[name](); } catch (_) { /* bounded best effort after synchronous guidance stop */ }
        }
        try { if (root.VoyagrVoiceAnnouncementsOrchestration) root.VoyagrVoiceAnnouncementsOrchestration.cancelNavigationSpeech(); } catch (_) { /* state already stopped */ }
        try { if (call && call.showStatus) call.showStatus('Navigation stopped: initialization or map recovery failed. Recover the map and recalculate.', 'error'); } catch (_) { /* unavailable UI */ }
        return false;
    }

    function recoverNavigationMap() {
        if (getRouteInProgress() !== false || navigationStarting || !navigationFailure) return false;
        try {
            const map = rt().getMap(), helpers = rt().getMapLibreHelpers();
            if (!map || !map.isStyleLoaded() || helpers.reconcilePolylineLayers(map) !== true ||
                    rt().call.clearAllRouteLayerHandles() !== true) return false;
            const oldLayer = rt().getRouteLayer();
            if (oldLayer) {
                oldLayer.remove();
                if (!helpers.isPolylineLayerRemoved(map,oldLayer)) return false;
            }
            rt().setRouteLayer(null);setRoutePolyline(null);setCurrentRouteSteps([]);
            if (window.lastCalculatedRoute) window.lastCalculatedRoute = Object.assign({},window.lastCalculatedRoute,
                {navigation_resume_requires_fresh_gps:true});
            navigationFailure = null;
            const comparison = root.VoyagrRouteComparisonOrchestration;
            if (comparison) { comparison.setRouteOptions([]); comparison.setSelectedRouteIndex(0); }
            rt().call.showStatus('Map recovered. Recalculate from your actual location before starting navigation.', 'warning');
            return true;
        } catch (_) { return false; }
    }

    function MC() { return rt().mapControls(); }

    function applyNavStartRuntimeFromPlan(apply) {
        if (!apply || !apply.shouldApply) return;

        if (apply.resetVoiceOnStart) {
            rt().call.resetVoiceAnnouncementStateForNewRoute();
        }

        setRouteInProgress(apply.routeInProgress);
        setCurrentStepIndex(apply.currentStepIndex);
        setCurrentRouteSteps(apply.maneuvers);

        if (apply.resetSessionCounters) {
            setLastTurnDetectRouteVertexIndex(0);
            VoyagrRerouteMapOrchestration.setRouteJoinConfirmedForDeviation(false);
            rt().call.resetVehicleMarkerDisplayState();
            resetNavigationArrivalState();
            setNavTraveledMeters(0);
            setNavOdometerLastGeo(null);
            setNavStartedAt(Date.now());
            rt().setLastETAAnnouncementTime(Date.now());
            rt().setLastAnnouncedETA(null);
            rt().setLastNavTrafficFetchAt(0);
            rt().setInitialETAMovementRetries(0);
            if (typeof rt().clearLastDistanceToNextTurn === 'function') {
                rt().clearLastDistanceToNextTurn();
            }
        }

        if (apply.createEmptyEtaSnapshot) {
            rt().call.resetNavETASnapshot();
        }
    }

    function requestWakeLockFromExecutePlan(wakeLockExecute) {
        if (!wakeLockExecute || !wakeLockExecute.shouldRequest) {
            if (wakeLockExecute && wakeLockExecute.unsupportedLog) {
                console.log(wakeLockExecute.unsupportedLog);
            }
            return;
        }

        if (!getRouteInProgress() || !wakeVisible() || wakeRequest
            || window.screenWakeLock && window.screenWakeLock.released!==true
            || !navigator.wakeLock || typeof navigator.wakeLock.request!=='function') return;
        const request={epoch:wakeEpoch};wakeRequest=request;
        Promise.resolve().then(()=>navigator.wakeLock.request(wakeLockExecute.lockType))
            .then((wakeLock) => {
                if (request.epoch!==wakeEpoch || !getRouteInProgress() || !wakeVisible()) {
                    return wakeLock.release();
                }
                window[wakeLockExecute.windowProperty] = wakeLock;
                console.log(wakeLockExecute.acquireLog);
                if (wakeLockExecute.successStatusMessage && !wakeLockExecute.quietStatus) {
                    rt().call.showStatus(wakeLockExecute.successStatusMessage,wakeLockExecute.successStatusType || 'success');
                }
                wakeLock.addEventListener('release', () => {
                    if (window[wakeLockExecute.windowProperty] !== wakeLock) return;
                    console.log(wakeLockExecute.releaseLog);
                    window[wakeLockExecute.windowProperty] = null;
                    retryWakeLock();
                });
                if (wakeLock.released===true) {
                    window[wakeLockExecute.windowProperty]=null;retryWakeLock();
                }
            })
            .catch((err) => {
                console.log(wakeLockExecute.failureLogPrefix, err.name, err.message);
                if (request.epoch===wakeEpoch) retryWakeLock();
            })
            .finally(()=>{if(wakeRequest===request)wakeRequest=null;});
    }

    function applyNavStartWakeLockFromPlan(stateInit, wakeLockApiAvailable) {
        const wakeLockExecute = MC().buildNavStartWakeLockExecutePlan(!!wakeLockApiAvailable, stateInit);
        requestWakeLockFromExecutePlan(wakeLockExecute);
    }

    /**
     * Reacquire wake lock after app foreground / screen wake during navigation.
     * @param {Object} [opts]
     * @param {boolean} [opts.documentVisible]
     */
    function ensureNavWakeLock(opts) {
        opts = opts || {};
        if (!opts.retry) { clearWakeRetry(); wakeRetries=0; }
        if (wakeRequest) return {shouldRequest:false,reason:'request_pending'};
        const plan = MC().buildNavForegroundWakeLockEnsurePlan({
            documentVisible: opts.documentVisible !== false &&
                (typeof document === 'undefined' || document.visibilityState !== 'hidden'),
            routeInProgress: getRouteInProgress(),
            wakeLockApiAvailable: typeof navigator !== 'undefined' && 'wakeLock' in navigator,
            hasWakeLock: !!window.screenWakeLock && window.screenWakeLock.released!==true,
        });
        requestWakeLockFromExecutePlan(plan);
        return plan;
    }

    function applyNavStartFabDomFromPlan(fabExecute) {
        if (!fabExecute || !fabExecute.shouldApply) return;

        rt().setMapFollowingActive(fabExecute.mapFollowingActive);
        (fabExecute.elementDisplays || []).forEach(({ id, display }) => {
            const el = document.getElementById(id);
            if (el) el.style.display = display;
        });
        const zoomFollowBtn = document.getElementById('zoomFollowToggle');
        if (zoomFollowBtn && fabExecute.applyZoomFollowButton) {
            rt().call.applyZoomFollowButtonUi(zoomFollowBtn, rt().getZoomAndFollowEnabled());
        }
        const driverPerspectiveBtn = document.getElementById('driverPerspectiveToggle');
        if (driverPerspectiveBtn && fabExecute.applyDriverPerspectiveToggle) {
            rt().toggleUI().applyToggleButton(driverPerspectiveBtn, fabExecute.applyDriverPerspectiveToggle);
        }
        if (fabExecute.updateRoadReportFab) rt().call.updateRoadReportFabVisibility();
        if (fabExecute.updateRecenterButton) rt().call.updateRecenterButtonVisibility();
        if (fabExecute.updateSpeedWidget) rt().call.updateSpeedWidgetVisibility();
    }

    function applyNavStartServicesFromPlan(services, options) {
        if (!services) return;
        options = options || {};

        const epoch = startEpoch;
        const lifecycle = services.lifecycle || {};
        if (lifecycle.startGpsIfInactive) rt().call.startGPSTracking();
        // A watch may already be active before Start. Use its still-fresh fix
        // for initial route association without waiting for movement/new GPS.
        const gps=root.VoyagrGpsOrchestration;
        if (gps && gps.seedNavigationPositionFromAcceptedFix) {
            try {
                if (gps.seedNavigationPositionFromAcceptedFix() && root.VoyagrSpeedWidgetOrchestration && root.VoyagrSpeedWidgetOrchestration.refreshFromNavigationPosition) {
                    root.VoyagrSpeedWidgetOrchestration.refreshFromNavigationPosition();
                }
            }
            catch (_) { /* Enrichment must not interrupt navigation startup. */ }
        }

        const driverViewSchedule = services.driverViewSchedule;
        if (driverViewSchedule && driverViewSchedule.shouldSchedule) {
            setTimeout(() => {
                if (!getRouteInProgress() || epoch !== startEpoch) return;
                const when = driverViewSchedule.applyWhenReady;
                if (!when.hasMap || !when.hasPosition) return;
                if (when.zoomAndFollowEnabled && when.mapFollowingActive) {
                    rt().call.applyLiveNavigationCamera();
                }
            }, driverViewSchedule.delayMs);
        }

        if (lifecycle.startLiveDataRefresh) rt().call.startLiveDataRefresh();
        if (lifecycle.updateEta) void rt().call.updateETACalculation();
        if (lifecycle.scheduleInitialEtaAnnouncement) rt().call.scheduleInitialETAAnnouncement();

        if (lifecycle.startAutoTraffic) {
            rt().call.startAutoTrafficUpdates();
            console.log(lifecycle.autoTrafficLogMessage);
        }
        if (lifecycle.startRouteTraffic) {
            rt().call.startRouteTrafficUpdates();
            console.log(lifecycle.routeTrafficLogMessage);
        }

        applyNavStartFabDomFromPlan(services.fabExecute);

        if (lifecycle.showTurnWidget) {
            const TI = rt().turnInstructions();
            const RG = rt().routeGeometry();
            const turnExecute = TI.buildNavStartTurnWidgetExecutePlan({
                currentLat: rt().getCurrentLat(),
                currentLon: rt().getCurrentLon(),
                steps: getCurrentRouteSteps(),
                stepIndex: getCurrentStepIndex(),
                polyline: getRoutePolyline(),
                haversineDistanceMeters: RG.haversineDistanceMeters,
                resolveRoadClass: (step) => step.road_class || RG.inferRoadClassFromManeuver(step),
            });
            if (turnExecute.shouldShowWidget) {
                rt().call.showTurnInstructionWidget();
                if (turnExecute.updateFromGps) {
                    rt().call.updateTurnWidgetFromPosition(rt().getCurrentLat(), rt().getCurrentLon());
                } else if (turnExecute.initFromRoute) {
                    const turnInit = TI.buildNavStartTurnInstructionInit(
                        turnExecute.steps,
                        turnExecute.stepIndex,
                        turnExecute.polyline,
                        {
                            haversineDistanceMeters: turnExecute.haversineDistanceMeters,
                            resolveRoadClass: turnExecute.resolveRoadClass,
                        }
                    );
                    if (turnInit) {
                        rt().call.updateTurnInstructionDisplay(turnInit);
                    }
                }
            }
        }

        if (lifecycle.showJourneySummaryBar) rt().call.showJourneySummaryBar();
        if (lifecycle.updateNavFabVisibility) rt().call.updateNavigationFabVisibility();
        try {
            rt().call.voyagrShowMapIconHint(lifecycle.showMapIconHint);
        } catch (_hintErr) {
            /* ignore */
        }

        const volumeHintSchedule = rt().deviceEnvironment().buildNavStartVolumeHintSchedulePlan({
            delayMs: services.volumeHintDelayMs,
        });
        try {
            if (volumeHintSchedule.shouldSchedule) {
                setTimeout(() => {
                    try {
                        if (!getRouteInProgress() || epoch !== startEpoch) return;
                        rt().call.showVolumeHintForNavigation();
                    } catch (e) {
                        console.warn(volumeHintSchedule.errorLogPrefix, e);
                    }
                }, volumeHintSchedule.delayMs);
            }
        } catch (e) {
            console.warn(volumeHintSchedule.scheduleErrorLogPrefix, e);
        }
    }

    function applyNavStopRuntimeFromPlan(apply) {
        if (!apply || !apply.shouldApply) return;

        setRouteInProgress(apply.routeInProgress);
        VoyagrRerouteMapOrchestration.setRouteJoinConfirmedForDeviation(apply.routeJoinConfirmedForDeviation);
        if (apply.clearRerouteFailureRetries) rt().call.clearRerouteFailureRetries();
        setCurrentStepIndex(apply.currentStepIndex);
        if (apply.clearRouteSteps) setCurrentRouteSteps([]);
        if (apply.resetVehicleMarker) rt().call.resetVehicleMarkerDisplayState();
        if (apply.clearPersistedRoute && !preserveStoppedPersistence) rt().call.clearPersistedRoute();
        rt().setMapFollowingActive(apply.mapFollowingActive);
        rt().setJourneyOverviewActive(apply.journeyOverviewActive);
        rt().setSavedMapState(apply.savedMapState);
        rt().setInitialETAMovementRetries(apply.initialETAMovementRetries);
        if (typeof rt().clearLastDistanceToNextTurn === 'function') {
            rt().clearLastDistanceToNextTurn();
        }
    }

    function applyNavStopWakeLockReleaseFromPlan(lifecycle) {
        if (!lifecycle || !lifecycle.releaseWakeLock || !window.screenWakeLock) return;

        const lock=window.screenWakeLock;window.screenWakeLock=null;
        Promise.resolve().then(()=>lock.release())
            .then(() => {
                console.log(lifecycle.wakeLockReleaseLog);
            })
            .catch((err) => {
                console.log(lifecycle.wakeLockReleaseErrorLogPrefix, err);
            });
    }

    function applyNavStopFabDomFromPlan(fabExecute) {
        if (!fabExecute || !fabExecute.shouldApply) return;

        (fabExecute.elementDisplays || []).forEach(({ id, display }) => {
            const el = document.getElementById(id);
            if (el) el.style.display = display;
        });
        if (fabExecute.updateRoadReportFab) rt().call.updateRoadReportFabVisibility();
        if (fabExecute.updateNavFabVisibility) rt().call.updateNavigationFabVisibility();
        if (fabExecute.updateSpeedWidget) rt().call.updateSpeedWidgetVisibility();
        if (fabExecute.hideTurnWidget) rt().call.hideTurnInstructionWidget();
        if (fabExecute.hideJourneySummaryBar) rt().call.hideJourneySummaryBar();
    }

    function applyNavStopServicesFromPlan(services, wasRouteInProgress) {
        if (!services) return false;

        const lifecycle = services.lifecycle || {};
        if (lifecycle.resetNavigationArrival) resetNavigationArrivalState();

        const traveled = services.traveledSummary;
        if (traveled && traveled.shouldBuild && window.lastCalculatedRoute && wasRouteInProgress) {
            const summaryRoute = rt().call.buildTraveledJourneyRoute(window.lastCalculatedRoute);
            if (traveled.persistCompletedTrip) void rt().call.persistCompletedTrip(summaryRoute);
            if (traveled.showJourneySummary) rt().call.showJourneySummary(summaryRoute);
        }

        if (lifecycle.stopGpsTracking) rt().call.stopGPSTracking();
        if (lifecycle.hideRoadNameBar) rt().call.hideRoadNameBar();

        applyNavStopWakeLockReleaseFromPlan(lifecycle);

        if (lifecycle.stopLiveDataRefresh) rt().call.stopLiveDataRefresh();
        if (lifecycle.clearInitialEtaAnnouncement) rt().call.clearInitialETAAnnouncement();

        if (lifecycle.stopAutoTraffic) {
            rt().call.stopAutoTrafficUpdates();
            console.log(lifecycle.autoTrafficStopLog);
        }
        if (lifecycle.stopRouteTraffic) {
            rt().call.stopRouteTrafficUpdates();
            console.log(lifecycle.routeTrafficStopLog);
        }

        applyNavStopFabDomFromPlan(services.fabExecute);

        if (lifecycle.stopArModeIfActive && rt().getArModeActive()) {
            rt().call.stopARMode();
        }

        const pitch = services.mapPitchReset;
        const map = rt().getMap();
        if (pitch && pitch.shouldApply && map) {
            if (pitch.driverPerspectiveEnabled) {
                rt().call.applyDriverPerspective();
            } else {
                map.easeTo({ pitch: pitch.pitch, bearing: pitch.bearing, duration: pitch.durationMs });
            }
        }

        const pwa = services.pwaUpdate;
        if (pwa && pwa.shouldApply && rt().getUpdatePending()) {
            rt().call.showStatus(pwa.statusMessage, 'success');
            rt().call.saveAppState();
            setTimeout(() => {
                window.location.reload();
            }, pwa.reloadDelayMs);
            return true;
        }

        const feedback = services.userFeedback;
        if (feedback) {
            rt().call.showStatus(feedback.statusMessage, feedback.statusType || 'info');
            if (feedback.notification) {
                rt().call.sendNotification(feedback.notification.title, feedback.notification.body, 'info');
            }
        }
        return false;
    }

    async function replaceActiveJourney(routeData) {
        const modes=root.VoyagrJourneyModes,integrity=root.VoyagrAvoidanceIntegrity;
        const refuse=()=>false;
        if(navigationStarting||navigationFailure||!getRouteInProgress()||!modes||modes.liveStartPermitted(routeData)!==true)return refuse();
        let stage=null,committed=false,cancelled=false,timer,unsubscribe=()=>{};
        const epoch=++startEpoch;
        const intentToken=modes.captureIntent&&modes.captureIntent();
        const intentCurrent=()=>!!(modes.intentCurrent&&modes.intentCurrent(intentToken));
        const current=window.lastCalculatedRoute;
        const candidate=integrity.prepareNavigationCandidate(routeData);
        const eligible=()=>root.VoyagrJourneyModes===modes&&root.VoyagrAvoidanceIntegrity===integrity&&intentCurrent()&&epoch===startEpoch&&getRouteInProgress()&&window.lastCalculatedRoute===current&&
            modes.liveStartPermitted(routeData)===true&&integrity.gate(candidate,{storage:localStorage,offline:navigator.onLine===false,quiet:true})===true;
        function bounded(work){
            return Promise.race([Promise.resolve(work),new Promise(resolve=>{timer=setTimeout(()=>resolve(null),5000);})]).finally(()=>clearTimeout(timer));
        }
        try {
            if(!candidate||!eligible()||typeof rt().call.stageActiveRoute!=='function')return false;
            navigationStarting=true;
            const work=Promise.resolve(rt().call.stageActiveRoute(candidate));
            work.then(value=>{if(cancelled&&value&&typeof value.discard==='function')void Promise.resolve().then(()=>value.discard()).catch(()=>{});},()=>{});
            stage=await bounded(work);
            if(!stage||typeof stage.commit!=='function'||typeof stage.discard!=='function'||!eligible()||!modes.endpointIntentCompatible||modes.endpointIntentCompatible()!==true)throw Error('Replacement staging cancelled');
            unsubscribe=modes.onIntentCancelled?modes.onIntentCancelled(intentToken,()=>{if(stage.abort)stage.abort();}):()=>{};
            // Keep the existing line, progress, arrival state and durable record until
            // the real verifier-backed synchronous replacement transaction succeeds.
            const result=root.VoyagrRerouteMapOrchestration.updateRouteOnMap(candidate,{isCurrent:intentCurrent});
            if(!result||result.ok!==true)throw Error('Replacement refused');
            committed=true;
            const selected=window.lastCalculatedRoute;
            const durable=await bounded(stage.commit(()=>intentCurrent()&&modes.endpointIntentCompatible()===true&&epoch===startEpoch&&getRouteInProgress()&&window.lastCalculatedRoute===selected));
            if(durable!==true||!intentCurrent()||modes.endpointIntentCompatible()!==true||epoch!==startEpoch||!getRouteInProgress()||window.lastCalculatedRoute!==selected)throw Error('Replacement persistence interrupted');
            return true;
        } catch (_) {
            // After a successful map transition, persistence failure is a safety stop,
            // never permission to resurrect the old completed-stop context.
            if(committed&&epoch===startEpoch)failNavigation('replacement_persistence_failed');
            return false;
        } finally {
            cancelled=true;unsubscribe();
            if(stage&&stage.discard){try{await bounded(stage.discard());}catch(_){/* Pending records cannot authorize resume. */}}
            if(epoch===startEpoch)navigationStarting=false;
        }
    }

    function startTurnByTurnNavigation(routeData, navStartOpts) {
        const intentOwner=root.VoyagrJourneyModes;
        if((intentOwner||root.VOYAGR_JOURNEY_PROTOCOL===1)&&(!root.VoyagrOfflineNavigationOrchestration||root.VoyagrOfflineNavigationOrchestration.DURABLE_OWNERSHIP_PROTOCOL!==1))return false;
        if(intentOwner&&intentOwner.isAbandoning&&intentOwner.isAbandoning())return false;
        if(!(navStartOpts&&navStartOpts.gpsReplacement===true&&getRouteInProgress())&&
            (intentOwner||root.VOYAGR_JOURNEY_PROTOCOL===1)&&(!intentOwner||!intentOwner.endpointIntentCompatible||intentOwner.endpointIntentCompatible()!==true))return false;
        if(navStartOpts&&navStartOpts.gpsReplacement===true&&getRouteInProgress())return replaceActiveJourney(routeData);
        if (!getRouteInProgress() && (root.VOYAGR_JOURNEY_PROTOCOL===1 || routeData && routeData.journey_context || root.VoyagrJourneyModes)) {
            var modes=root.VoyagrJourneyModes;
            if (!modes || modes.PROTOCOL!==1 || typeof modes.liveStartPermitted!=='function' || modes.liveStartPermitted(routeData)!==true) {
                if (runtime && runtime.call && runtime.call.showStatus) runtime.call.showStatus('Choose Navigate From My Location, or inspect the journey in simulation. Reload if journey controls are unavailable.','warning');
                return false;
            }
        }
        if (navStartOpts === undefined) navStartOpts = null;
        const refuse = message => {
            try { if (runtime && runtime.call && runtime.call.showStatus) runtime.call.showStatus(message, 'warning'); } catch (_) { /* fail closed during partial startup */ }
            return false;
        };
        // An incoming refusal cannot be replaced with another option's authority
        // during selection merge, including an otherwise valid active-route redraw.
        if (routeData && ((getRouteInProgress() && routeData.navigation_allowed===false) ||
            (routeData.routing_context && ['selected_fixture_graph_checks_only','PINNED_OSM_SNAPSHOT_RECORDS_ONLY'].includes(routeData.routing_context.scope)) ||
            (routeData.avoidance_assessment && ['selected_fixture_graph_checks_only','PINNED_OSM_SNAPSHOT_RECORDS_ONLY'].includes(routeData.avoidance_assessment.claim)))) {
            return refuse('This route is preview only. Navigation was not changed.');
        }
        const manualGuidance=!!(intentOwner && intentOwner.userGuidanceStartPermitted && intentOwner.userGuidanceStartPermitted(routeData));
        // No persisted assessment establishes a fresh complete request context.
        // Refuse before selection can replace its geometry, destination or evidence.
        if (!manualGuidance && ((navStartOpts && (navStartOpts.fromPersistedResume || navStartOpts.persistedPolyline!==undefined)) ||
            (routeData && (routeData.navigation_resume_requires_fresh_gps ||
                (routeData.avoidance_assessment && routeData.avoidance_assessment.resume_state))))) {
            return refuse('Saved journey is preview only. Recalculate from your actual location and destination before navigation.');
        }
        if (navigationFailure) return refuse('Navigation is stopped after an initialization or map failure. Recover the map and recalculate.');
        let mergedRoute;
        try {
            const integrity = root.VoyagrAvoidanceIntegrity;
            if (!integrity || typeof integrity.gate!=='function' || typeof integrity.prepareNavigationCandidate!=='function') {
                return refuse('Safety verification unavailable; navigation not started. Reload online and recalculate.');
            }
            mergedRoute = rt().routeSelection().mergeNavigationRouteFromSelected(
                routeData, rt().getRouteOptions(), rt().getSelectedRouteIndex()
            );
            if (getRouteInProgress()) {
                const updater = root.VoyagrRerouteMapOrchestration;
                if (!updater || typeof updater.updateRouteOnMap!=='function') return refuse('Route replacement unavailable; current route retained.');
                const result = updater.updateRouteOnMap(mergedRoute);
                return !!result && result.ok===true;
            }
            mergedRoute = manualGuidance ? integrity.prepareGuidanceCandidate(mergedRoute) : integrity.prepareNavigationCandidate(mergedRoute);
            if (!mergedRoute) return refuse('Route geometry or instructions are incomplete; recalculate before navigation.');
            // The gate contract is synchronous boolean permission, never a truthy
            // object, promise, legacy metadata flag or confirmation substitute.
            if (!manualGuidance && integrity.gate(mergedRoute, {
                storage:localStorage, offline:navigator.onLine===false,
                showStatus:rt().call.showStatus,
            })!==true) return refuse('Route safety is not established; navigation not started. Recalculate with the current requirements.');
        } catch (_) {
            return refuse('Safety verification unavailable; navigation not started. Reload online and recalculate.');
        }
        if (navigationStarting) return refuse('Navigation initialization is already in progress.');
        const previous = {last:window.lastCalculatedRoute, polyline:getRoutePolyline(), steps:getCurrentRouteSteps(),
            step:getCurrentStepIndex(), snap:getLastSnappedRouteIndex(), turn:getLastTurnDetectRouteVertexIndex(),
            next:getNextManeuverDistance(), started:getRouteStarted(), layer:null};
        let staged = null, helpers, map, mutated = false, oldRemoved = false, stateInit;
        const epoch = ++startEpoch;
        const owner=root.VoyagrJourneyModes;
        const intentToken=owner&&owner.captureIntent?owner.captureIntent():null;
        const intentCurrent=()=>!owner||root.VoyagrJourneyModes===owner&&!!(owner.intentCurrent&&owner.intentCurrent(intentToken)&&owner.endpointIntentCompatible&&owner.endpointIntentCompatible()===true);
        const abortStart = () => {
            // A cancelled persistence completion owns only its staged resource;
            // it must never roll an unrelated newer session back to its preview.
            if (epoch !== startEpoch) {
                let clean = true;
                if (staged) {
                    try { staged.remove(); clean = helpers.isPolylineLayerRemoved(map,staged) === true; }
                    catch (_) { clean = false; }
                }
                if (!clean) failNavigation('inconsistent_map');
                return refuse('Navigation initialization was cancelled; no new guidance started.');
            }
            navigationStarting = false;
            let clean = true;
            if (staged) {
                try { staged.remove(); clean = helpers.isPolylineLayerRemoved(map,staged) === true; }
                catch (_) { clean = false; }
            }
            if (previous.layer && helpers && staged && !helpers.isPolylineLayerMounted(map,previous.layer,previous.polyline)) clean=false;
            if (mutated) failNavigation('navigation_initialization_failed');
            if (clean && !oldRemoved && (mutated || staged)) {
                window.lastCalculatedRoute = previous.last;
                setRoutePolyline(previous.polyline); setCurrentRouteSteps(previous.steps);
                setCurrentStepIndex(previous.step); setLastSnappedRouteIndex(previous.snap);
                setLastTurnDetectRouteVertexIndex(previous.turn); setNextManeuverDistance(previous.next);
                setRouteStarted(previous.started); setRouteInProgress(false);
                try { if (runtime && runtime.setRouteLayer) runtime.setRouteLayer(previous.layer); } catch (_) { clean = false; }
            }
            if (!clean || oldRemoved) failNavigation('inconsistent_map');
            return refuse('Navigation start failed; guidance is stopped. Recover the map and recalculate before retrying.');
        };
        const completeStart = persisted => {
            try {
                if (persisted !== true || epoch !== startEpoch || !intentCurrent()) throw new Error('Persistence or startup cancelled');
                const integrity = root.VoyagrAvoidanceIntegrity;
                const selected = rt().routeSelection().mergeNavigationRouteFromSelected(routeData,rt().getRouteOptions(),rt().getSelectedRouteIndex());
                if (JSON.stringify(manualGuidance ? integrity.prepareGuidanceCandidate(selected) : integrity.prepareNavigationCandidate(selected)) !== JSON.stringify(mergedRoute) ||
                    (manualGuidance ? !(intentOwner.userGuidanceStartPermitted && intentOwner.userGuidanceStartPermitted(routeData)) : integrity.gate(mergedRoute,{storage:localStorage,offline:navigator.onLine===false,quiet:true}) !== true) ||
                    !helpers.isPolylineLayerMounted(map,staged,mergedRoute.polyline)) throw new Error('Startup context changed');
                mutated = true;
                window.lastCalculatedRoute = mergedRoute;
                applyNavStartRuntimeFromPlan(MC().buildNavStartRuntimeApplyPlan(stateInit));
                setRoutePolyline(mergedRoute.polyline);
                if (previous.layer) {
                    previous.layer.remove();
                    if (!helpers.isPolylineLayerRemoved(map,previous.layer)) throw new Error('Old line cleanup failed');
                    oldRemoved = true;
                }
                rt().setRouteLayer(staged);
                if (rt().call.clearAllRouteLayerHandles() !== true) throw new Error('Preview cleanup failed');
                const traffic = rt().call.getTrafficSettingsSnapshot();
                const services = MC().buildNavStartServicesOrchestrationPlan({stateInit,
                    isTrackingActive:rt().getIsTrackingActive(),autoTrafficUpdateEnabled:traffic.autoTrafficUpdateEnabled,
                    routeTrafficEnabled:traffic.routeTrafficEnabled,hasMap:true,
                    hasPosition:rt().getCurrentLat()!=null && rt().getCurrentLon()!=null,
                    zoomAndFollowEnabled:rt().getZoomAndFollowEnabled(),mapFollowingActive:rt().getMapFollowingActive(),
                    driverPerspectiveActive:rt().call.shouldUsePitchedDrivingCamera(),wakeLockApiAvailable:'wakeLock' in navigator});
                applyNavStartServicesFromPlan(services);
                if (rt().getRouteLayer() !== staged || !helpers.isPolylineLayerMounted(map,staged,mergedRoute.polyline)) throw new Error('Map changed during startup');
                if (!root.VoyagrRerouteMapOrchestration.authoriseCurrentRouteRedraw()) throw new Error('Recovery context unavailable');
                if(!intentCurrent())throw new Error('Journey intent changed during map commitment');
                navigationFailure = null; navigationStarting = false; setRouteStarted(true);
                try { if (root.VoyagrNavigationSafetyUX) root.VoyagrNavigationSafetyUX.committed(mergedRoute); } catch (_) { /* Presentation cannot change gate permission. */ }
                applyNavStartWakeLockFromPlan(stateInit,'wakeLock' in navigator);
                if (services.userFeedback) {
                    const feedback = services.userFeedback;
                    rt().call.sendNotification(feedback.notificationTitle,feedback.notificationBody,'success');
                    if (feedback.speakMessage) rt().call.speakMessage(feedback.speakMessage);
                    rt().call.showStatus(feedback.statusMessage,feedback.statusType);
                }
                return true;
            } catch (_) { return abortStart(); }
        };
        try {
            const entry = MC().buildNavStartEntryOrchestrationPlan(mergedRoute, navStartOpts);
            if (!entry.shouldStart) return refuse(entry.errorStatusMessage);
            stateInit = entry.stateInit;
            map = rt().getMap(); helpers = rt().getMapLibreHelpers();
            previous.layer = rt().getRouteLayer();
            if (!map || !map.isStyleLoaded() || !helpers ||
                    typeof helpers.isPolylineLayerMounted !== 'function' ||
                    typeof helpers.isPolylineLayerRemoved !== 'function') throw new Error('Map verification unavailable');
            const MT = root.VoyagrMapTheme;
            const mount = rt().routeSelection().buildNavActiveRouteLayerMountPlan({routePolyline:mergedRoute.polyline,
                navRouteColor:rt().call.navActiveRouteColor(),mapTheme:MT && MT.readStoredMapTheme ? MT.readStoredMapTheme() : 'standard'});
            if (!mount.valid) throw new Error('Invalid mount');
            if (rt().getMapLibreHelpers().invalidateDeferredPolylineMounts(map) !== true) throw new Error('Deferred map ownership unavailable');
            staged = helpers.addPolyline(map,mount.polyline,mount.style);
            if (!helpers.isPolylineLayerMounted(map,staged,mergedRoute.polyline)) throw new Error('Map mount failed');
            if(!intentCurrent())throw new Error('Journey intent changed before persistence');
            navigationStarting = true;
            const persisted = rt().call.persistActiveRoute(mergedRoute);
            if (persisted && typeof persisted.then === 'function') {
                // Bounded pending start: flags/guidance/services remain inactive.
                let timer;
                const timeout = new Promise(resolve => { timer = setTimeout(() => resolve(false),5000); });
                return Promise.race([Promise.resolve(persisted).catch(() => false),timeout])
                    .then(completeStart).finally(() => clearTimeout(timer));
            }
            return completeStart(persisted);
        } catch (_) { return abortStart(); }
    }

    function stopTurnByTurnNavigation(options) {
        try{if(root.VoyagrJourneyModes&&root.VoyagrJourneyModes.retainLiveJourney)root.VoyagrJourneyModes.retainLiveJourney();}catch(_){/* Stopping remains unconditional. */}
        if (navigationStarting) { failNavigation('navigation_start_cancelled'); return false; }
        startEpoch++;
        const entry = MC().buildNavStopEntryOrchestrationPlan({
            routeInProgress: getRouteInProgress(),
            isTrackingActive: rt().getIsTrackingActive(),
            lastCalculatedRoute: window.lastCalculatedRoute,
            hasWakeLock: !!window.screenWakeLock,
            arModeActive: rt().getArModeActive(),
            driverPerspectiveEnabled: rt().getDriverPerspectiveEnabled(),
            updatePending: root.VoyagrServiceWorkerOrchestration.getUpdatePending(),
        });
        if (!entry.shouldStop) {
            if (entry.updateNavFabOnly) rt().call.updateNavigationFabVisibility();
            return;
        }

        preserveStoppedPersistence=!!(options&&options.preservePersistedJourney===true);
        try{applyNavStopRuntimeFromPlan(MC().buildNavStopRuntimeApplyPlan(entry.stateReset));}finally{preserveStoppedPersistence=false;}
        applyNavStopServicesFromPlan(entry.services, entry.wasRouteInProgress);
        if (root.VoyagrNavigationSafetyUX) root.VoyagrNavigationSafetyUX.reset();
        if (root.VoyagrJourneyModes) root.VoyagrJourneyModes.liveStopped();
    }

    function updateTurnGuidance(userLat, userLon) {
        const activeRoutePolyline = getRoutePolyline();
        if (!getRouteInProgress() || !activeRoutePolyline || activeRoutePolyline.length === 0) return;

        const progress = rt().routeGeometry().buildVertexDestinationProgress(userLat, userLon, activeRoutePolyline);

        const turnInfo = document.getElementById('turnInfo');
        if (turnInfo) {
            const distanceKm = progress.distanceToEndMeters / 1000;
            turnInfo.innerHTML = rt().eta().buildDestinationProgressPanelHtml(
                rt().call.convertDistance(distanceKm),
                rt().call.getDistanceUnit(),
                progress.progressPercent
            );
        }
    }

    function bind(nextRuntime) {
        runtime = nextRuntime;
    }

    var api = {
        DURABLE_OWNERSHIP_PROTOCOL:1,
        ENDPOINT_INTENT_PROTOCOL:1,
        endpointIntentReady:function(){return !!runtime;},
        INTENT_OWNERSHIP_PROTOCOL: 1,
        JOURNEY_REPLACEMENT_PROTOCOL: 1,
        PERSISTENCE_TRANSACTION_PROTOCOL:1,
        bind: bind,
        getNavigationFailure:getNavigationFailure,
        getNavigationStarting:getNavigationStarting,
        failNavigation:failNavigation,
        recoverNavigationMap:recoverNavigationMap,
        startTurnByTurnNavigation: startTurnByTurnNavigation,
        stopTurnByTurnNavigation: stopTurnByTurnNavigation,
        ensureNavWakeLock: ensureNavWakeLock,
        updateTurnGuidance: updateTurnGuidance,
        getRouteStarted: getRouteStarted,
        setRouteStarted: setRouteStarted,
        getRouteInProgress: getRouteInProgress,
        setRouteInProgress: setRouteInProgress,
        getCurrentRouteSteps: getCurrentRouteSteps,
        setCurrentRouteSteps: setCurrentRouteSteps,
        getCurrentStepIndex: getCurrentStepIndex,
        setCurrentStepIndex: setCurrentStepIndex,
        getNextManeuverDistance: getNextManeuverDistance,
        setNextManeuverDistance: setNextManeuverDistance,
        getRoutePolyline: getRoutePolyline,
        setRoutePolyline: setRoutePolyline,
        getLastSnappedRouteIndex: getLastSnappedRouteIndex,
        setLastSnappedRouteIndex: setLastSnappedRouteIndex,
        getLastTurnDetectRouteVertexIndex: getLastTurnDetectRouteVertexIndex,
        setLastTurnDetectRouteVertexIndex: setLastTurnDetectRouteVertexIndex,
        getNavigationArrivalTriggered: getNavigationArrivalTriggered,
        setNavigationArrivalTriggered: setNavigationArrivalTriggered,
        getNavigationArrivalZoneSince: getNavigationArrivalZoneSince,
        setNavigationArrivalZoneSince: setNavigationArrivalZoneSince,
        getNavTraveledMeters: getNavTraveledMeters,
        setNavTraveledMeters: setNavTraveledMeters,
        getNavOdometerLastGeo: getNavOdometerLastGeo,
        setNavOdometerLastGeo: setNavOdometerLastGeo,
        getNavStartedAt: getNavStartedAt,
        setNavStartedAt: setNavStartedAt,
        resetNavigationArrivalState: resetNavigationArrivalState,
    };

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = api;
    }
    root.VoyagrNavigationLifecycleOrchestration = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
