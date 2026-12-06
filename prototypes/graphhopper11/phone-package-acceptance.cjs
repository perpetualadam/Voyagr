'use strict';
// Real packaged UK page through an authenticated private-socket relay; synthetic only.
const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const config=JSON.parse(fs.readFileSync(0,'utf8'));const origin=config.origin;assert.equal(new URL(origin).hostname,'127.0.0.1');
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined),args:['--no-sandbox','--enable-unsafe-swiftshader']});
 const context=await browser.newContext({serviceWorkers:'block',httpCredentials:{username:'prototype',password:config.password}});const page=await context.newPage();page.setDefaultTimeout(15000);
 let phase='boot';
 try{
  const external=[];
  await context.route('**/*',route=>{const url=new URL(route.request().url());if(url.origin!==origin){external.push(url.hostname);return route.abort();}return route.continue();});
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
  const contextInfo=await (await page.request.get(origin+'/api/prototype/regional/context')).json();
  assert.equal(contextInfo.region_scope.source_scope,'PINNED_OSM_SNAPSHOT_RECORDS_ONLY');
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
  assert.equal(await page.locator('#regionalPreviewNotice').isVisible(),true);
  phase='fresh Calculate of restored endpoints';const restored=await calculate();
  assert.equal(restored.routes[0].routing_context.policy_version,contextInfo.versions.policy_version);
  assert.equal(restored.routes[0].routing_context.policy_version,first.routes[0].routing_context.policy_version);
  assert.deepEqual(restored.routes[0].polyline,first.routes[0].polyline);

  phase='second unregistered endpoint pair';await page.evaluate(()=>{const el=document.getElementById('end');el.value='0,0';Object.assign(el.dataset,{lat:'0',lon:'0',displayName:'0,0',journeySource:'coordinates'});});
  const second=await calculate();assert.notEqual(second.routes[0].routing_context.request_binding,first.routes[0].routing_context.request_binding);
  const before=await snapshot();
  phase='unsupported mandatory rule';await page.evaluate(()=>localStorage.setItem('pref_avoidance_requirements',JSON.stringify([{category:'railway_crossings',enabled:true,mode:'mandatory'}])));
  await calculate(422);await retained(before);
  phase='outside permitted region';await configure();await page.evaluate(()=>{const el=document.getElementById('end');el.value='1,1';Object.assign(el.dataset,{lat:'1',lon:'1',displayName:'1,1',journeySource:'coordinates'});});
  await calculate(422);await retained(before);
  assert.equal(await page.evaluate(()=>VoyagrJourneyModes.startNavigation()),false);
  assert.equal(external.length,0);
  console.log(JSON.stringify({status:'PASS_LOCAL_REGIONAL_PHONE_CHROMIUM',
   socket_package:true,authenticated_assets:true,device_save_reload:true,fresh_calculate:true,
   refused_replacement_retained:true,external_requests_sent:0,navigation_allowed:false,phone_acceptance:'UNVERIFIED'}));
 }catch(error){console.error(phase+': '+error.stack);process.exitCode=1;}
 finally{await browser.close();}
})();
