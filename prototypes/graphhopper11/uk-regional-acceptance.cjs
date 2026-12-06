'use strict';
// Actual UK Calculate and device inspection on an observed synthetic regional graph.
const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const origin=process.argv[2];assert.equal(new URL(origin).hostname,'127.0.0.1');
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined),args:['--no-sandbox','--enable-unsafe-swiftshader']});
 const context=await browser.newContext({serviceWorkers:'block',ignoreHTTPSErrors:true});const page=await context.newPage();page.setDefaultTimeout(15000);
 let phase='boot',fault='';
 try{
  await context.route('**/*',async route=>{
   const url=new URL(route.request().url());if(url.origin!==origin)return route.abort();
   if(url.pathname.startsWith('/map/'))return route.fulfill({json:{version:8,sources:{},layers:[]}});
   if(url.pathname==='/api/route'){
    const headers={...route.request().headers(),'X-GH11-UK-Test':'synthetic-only','X-GH11-UK-Fault':fault};
    return route.continue({headers});
   }
   return route.continue();
  });
  async function ready(){
   await page.waitForFunction(()=>window.VoyagrJourneyModes&&window.VoyagrCalculateRouteOrchestration?.endpointIntentReady());
   await page.evaluate(()=>VoyagrLocalData.ready());
   if(await page.locator('#safetyNoticeOverlay').isVisible()){await page.locator('#safetyNoticeAgree').check();await page.locator('#safetyNoticeContinue').click();}
   await page.evaluate(()=>VoyagrProfileStoreOrchestration.switchActiveProfile('guest'));
   await page.waitForFunction(()=>typeof map!=='undefined'&&map&&map.loaded()&&!map.isMoving());
   await page.evaluate(()=>{
    window.__labMounted=()=>{
     const points=VoyagrAvoidanceIntegrity.geometryPoints(lastCalculatedRoute);if(!points)return false;
     const fixed=rows=>rows.map(point=>point.map(value=>Math.round(value*1e6)));
     return VoyagrRouteComparisonOrchestration.getAllRouteLayers().concat(VoyagrCalculateRouteOrchestration.getRouteLayer()||[]).some(handle=>{
      const source=handle.sourceId||handle.id,data=map.getStyle().sources[source]?.data,line=map.getLayer(handle.id);
      return handle._added===true&&line?.source===source&&data?.geometry?.type==='LineString'&&JSON.stringify(fixed(data.geometry.coordinates))===JSON.stringify(fixed(points.map(point=>[point[1],point[0]])));
     });
    };
   });
  }
  async function configure(detour=17){
   await page.evaluate(detour=>{
    VoyagrAutoGpsOrchestration.setAutoGpsEnabled(false);VoyagrAutoGpsOrchestration.stopAutoGpsLocation();
    document.getElementById('optimizeStopOrder').checked=false;saveMultiDropPreferences();
    document.getElementById('maxDetour').value=String(detour);saveRoutePreferences();
    localStorage.setItem('pref_avoidance_mode','mandatory');document.getElementById('avoidanceMode').value='mandatory';localStorage.setItem('pref_avoid_motorways','false');for(const key of ['pref_caz','pref_cameras','pref_trafficLightsAvoid','pref_railwayCrossingsAvoid','pref_tolls','pref_avoid_tollRoads'])localStorage.setItem(key,'false');localStorage.setItem('pref_avoidance_requirements',JSON.stringify([{category:'speed_cameras',enabled:true,mode:'mandatory'}]));
    saveAllSettings();
    for(const [id,point] of [['start',[.003,.01]],['end',[0,.02]]]){const input=document.getElementById(id);input.value=point.join(',');Object.assign(input.dataset,{lat:String(point[0]),lon:String(point[1]),displayName:input.value,journeySource:'coordinates'});}
   },detour);
   await page.evaluate(()=>VoyagrProfileStoreOrchestration.persistActiveProfile());
  }
  const stats=async()=>await (await page.request.get(origin+'/__lab__/evidence')).json();
  const snapshot=async()=>await page.evaluate(()=>JSON.stringify({id:lastCalculatedRoute.id,geometry:lastCalculatedRoute.geometry,binding:lastCalculatedRoute.routing_context?.request_binding,scope:lastCalculatedRoute.routing_context?.scope,allowed:lastCalculatedRoute.navigation_allowed,live:VoyagrNavigationLifecycleOrchestration.getRouteInProgress()}));
  async function retained(before){assert.equal(await snapshot(),before);await page.waitForFunction(()=>__labMounted());}
  async function calculate(status=200){
   await page.waitForFunction(()=>map.loaded()&&!map.isMoving()&&!VoyagrJourneyModes.isJourneyCommitPending());
   const response=page.waitForResponse(value=>new URL(value.url()).pathname==='/api/route');
   await page.evaluate(()=>calculateRoute());const got=await response;assert.equal(got.status(),status,got.request().postData());
   if(status===200){const body=await got.json();await page.waitForFunction(id=>lastCalculatedRoute?.id===id&&!VoyagrJourneyModes.isJourneyCommitPending(),body.routes[0].id);await page.waitForFunction(()=>__labMounted());return body;}
  }
  await page.goto(origin,{waitUntil:'load'});await ready();await configure();const first=await calculate();
  assert.equal(first.region_scope.source_scope,'PINNED_OSM_SNAPSHOT_RECORDS_ONLY');
  assert.equal(first.routes[0].routing_context.scope,'PINNED_OSM_SNAPSHOT_RECORDS_ONLY');
  assert.equal(first.routes[0].navigation_allowed,false);
  phase='explicit device save';await page.evaluate(()=>{document.getElementById('routeName').value='Regional snapshot plan';saveCurrentRoute();});
  await page.waitForFunction(async()=>((await VoyagrLocalData.getRoutes())||[]).some(route=>route.name==='Regional snapshot plan'));
  const saved=await page.evaluate(async()=>(await VoyagrLocalData.getRoutes()).find(route=>route.name==='Regional snapshot plan'));
  assert.equal(saved.routing_context.request_binding,first.routes[0].routing_context.request_binding);
  phase='reload and saved inspection';await page.reload({waitUntil:'load'});await ready();
  assert.equal(await page.evaluate(id=>VoyagrRouteSavingOrchestration.useSavedRoute(id),saved.id),true);
  await page.waitForFunction(()=>__labMounted());
  assert.equal(await page.evaluate(()=>VoyagrJourneyModes.startNavigation()),false);
  assert.equal((await stats()).engine,1);
  phase='fresh Calculate of restored endpoints';const restored=await calculate();
  assert.equal((await stats()).engine,2);
  assert.equal(restored.routes[0].routing_context.policy_version,first.routes[0].routing_context.policy_version);
  assert.deepEqual(restored.routes[0].polyline,first.routes[0].polyline);
  assert.equal((await stats()).accepted[1].app_request.max_detour,17);
  assert.deepEqual((await stats()).accepted[1].app_request.avoidance_requirements,(await stats()).accepted[0].app_request.avoidance_requirements);
  phase='second unregistered endpoint pair';await page.evaluate(()=>{const el=document.getElementById('end');el.value='0,0';Object.assign(el.dataset,{lat:'0',lon:'0',displayName:'0,0',journeySource:'coordinates'});});
  const second=await calculate();assert.notEqual(second.routes[0].routing_context.request_binding,first.routes[0].routing_context.request_binding);
  const before=await snapshot();
  phase='unsupported mandatory rule';await page.evaluate(()=>localStorage.setItem('pref_avoidance_requirements',JSON.stringify([{category:'railway_crossings',enabled:true,mode:'mandatory'}])));
  await calculate(422);await retained(before);
  phase='outside permitted region';await configure();await page.evaluate(()=>{const el=document.getElementById('end');el.value='1,1';Object.assign(el.dataset,{lat:'1',lon:'1',displayName:'1,1',journeySource:'coordinates'});});
  await calculate(422);await retained(before);
  phase='transport failure';await configure();fault='engine_outage';await calculate(504);await retained(before);fault='';
  assert.equal(await page.evaluate(()=>VoyagrJourneyModes.startNavigation()),false);
  const evidence=await stats();assert.equal(evidence.engine,3);assert.ok(evidence.accepted.every(row=>row.forbidden.every(count=>count===0)));
  console.log(JSON.stringify({status:'PASS_REGIONAL_UK_CALCULATE',engine:evidence.engine,
   fresh_restored_request:true,device_save_reload_inspection:true,failed_replacement_retained:true,
   navigation_allowed:false,physical_phone_acceptance:'UNVERIFIED'}));
 }catch(error){console.error(phase+': '+error.stack);process.exitCode=1;}
 finally{await browser.close();}
})();
