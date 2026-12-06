/* Explicit owner action for the isolated regional preview; never route authority. */
(function (root) {
    'use strict';
    const button = root.document.getElementById('regionalUseSupportedSettings');
    const status = root.document.getElementById('regionalSetupStatus');
    if (!button || !status) return;
    button.addEventListener('click', async function () {
        button.disabled = true;
        try {
            const local = root.VoyagrLocalData;
            const profile = root.VoyagrProfileStoreOrchestration;
            const calculate = root.VoyagrCalculateRouteOrchestration;
            if (!local || !profile || !calculate?.endpointIntentReady()) throw new Error('loading');
            await local.ready();
            const owner = local.capture();
            if (!local.current(owner) || root.VoyagrJourneyModes?.isJourneyCommitPending() ||
                root.VoyagrNavigationLifecycleOrchestration?.getRouteInProgress()) throw new Error('busy');
            root.VoyagrAvoidanceIntegrity.invalidate();
            root.VoyagrAutoGpsOrchestration.setAutoGpsEnabled(false);
            root.VoyagrAutoGpsOrchestration.stopAutoGpsLocation();
            root.VoyagrVehicleRoutingOrchestration.setRoutingMode('auto');
            const vehicle = root.document.getElementById('vehicleType');
            vehicle.value = 'petrol_diesel';
            root.VoyagrVehicleRoutingOrchestration.updateVehicleType();
            for (const key of ['pref_caz', 'pref_cameras', 'pref_trafficLightsAvoid',
                'pref_railwayCrossingsAvoid', 'pref_tolls', 'pref_avoid_tollRoads',
                'pref_avoid_motorways', 'pref_avoid_ferries']) root.localStorage.setItem(key, 'false');
            root.localStorage.setItem('pref_avoidance_mode', 'mandatory');
            root.localStorage.setItem('pref_avoidance_requirements', JSON.stringify([
                {category: 'speed_cameras', enabled: true, mode: 'mandatory'}
            ]));
            root.document.getElementById('avoidanceMode').value = 'mandatory';
            for (const id of ['avoidHighways', 'preferScenic', 'preferQuiet', 'avoidUnpaved',
                'optimizeStopOrder', 'roundTrip']) {
                const field = root.document.getElementById(id);
                if (field) field.checked = false;
            }
            root.document.getElementById('departureTime').value = '';
            root.document.getElementById('routeOptimization').value = 'fastest';
            root.document.getElementById('maxDetour').value = '20';
            root.VoyagrRoutePreferencesOrchestration.saveMultiDropPreferences();
            root.VoyagrRoutePreferencesOrchestration.saveRoutePreferences();
            root.VoyagrSettingsOrchestration.saveAllSettings();
            root.VoyagrSettingsOrchestration.applySettingsToUI();
            const saved = await profile.persistActiveProfile();
            if (saved === false || !local.current(owner)) throw new Error('owner');
            status.textContent = 'Settings ready. Choose two points, then Calculate. Navigation remains disabled.';
        } catch (_) {
            status.textContent = 'Settings could not be saved. Wait for the page to finish loading and try again with no active journey.';
        } finally {
            button.disabled = false;
        }
    });
})(typeof window !== 'undefined' ? window : globalThis);
