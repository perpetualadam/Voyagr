'use strict';
// Fresh loopback browser; actual registered country bridge on synthetic graph.
const assert = require('node:assert/strict');
const { chromium } = require('@playwright/test');
const target = new URL(process.argv[2]);
if (target.protocol !== 'http:' || target.hostname !== '127.0.0.1' || !target.port || target.pathname !== '/' || target.username || target.password || target.search || target.hash) throw Error('Loopback origin required');
const approvedCase = process.argv[3] || 'country_east';
if (!/^[A-Za-z0-9_-]{1,80}$/.test(approvedCase)) throw Error('Registered case ID required');
async function main() {
  let browser, context;
  try {
    browser = await chromium.launch({headless: true, ...(process.env.CHROMIUM_BINARY ? {executablePath: process.env.CHROMIUM_BINARY} : {}), args: ['--no-sandbox']});
    context = await browser.newContext({httpCredentials: {username: 'prototype', password: 'f'.repeat(64)}, serviceWorkers: 'block'});
    const external = [], errors = [], posts = [];
    await context.route('**/*', route => {
      if (new URL(route.request().url()).origin !== target.origin) { external.push('external'); return route.abort(); }
      return route.continue();
    });
    const page = await context.newPage(); page.setDefaultTimeout(60000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => { if (request.method() === 'POST') posts.push(new URL(request.url()).pathname); });
    const id = name => page.locator('#' + name);
    const ready = () => page.waitForFunction(() => !document.getElementById('calculate').disabled && !document.getElementById('restore').disabled);
    const open = async name => page.locator('details').filter({has: id(name)}).evaluate(element => { element.open = true; });
    await page.goto(target.href); await ready();
    await page.evaluate(() => localStorage.setItem('country-browser-marker', 'synthetic-retained'));
    await id('cases').selectOption(approvedCase);
    await open('useCompleteRequest'); await id('useCompleteRequest').check();
    await id('loadCompleteRequest').click();
    const supplied = JSON.parse(await id('completeRequest').inputValue());
    assert.equal(supplied.avoidance_requirements[0].category, 'speed_cameras');
    assert.equal(supplied.avoidance_requirements[0].mode, 'mandatory');
    const calculated = page.waitForResponse(response => new URL(response.url()).pathname === '/api/prototype/app-route');
    await id('calculate').click(); const response = await calculated;
    assert.equal(response.status(), 200); const result = await response.json(); await ready();
    assert.deepEqual(result.app_request_context.app_request, supplied);
    assert.ok(result.baseline_exercises_exclusion);
    assert.ok(result.candidates.length >= 1 && result.candidates.length <= 3);
    for (const route of result.candidates) {
      assert.equal(route.forbidden_traversals, 0);
      assert.equal(route.source_camera_evidence.status, 'SELECTED_COUNTRY_RELATION_KEYS_EXCLUDED');
      assert.equal(route.source_camera_evidence.coverage, 'UNVERIFIED');
      assert.equal(route.navigation_allowed, false);
    }
    assert.ok((await id('line').getAttribute('points')).length > 0);
    assert.equal(await id('strictStart').isDisabled(), true);
    await open('planReference'); await id('planReference').fill(JSON.stringify(result.plan_reference));
    const restoring = page.waitForResponse(res => new URL(res.url()).pathname === '/api/prototype/app-restore');
    await id('restore').click(); const restored = await restoring;
    assert.equal(restored.status(), 200);
    const restoredBody = await restored.json(); await ready();
    assert.deepEqual(restoredBody.plan_reference, result.plan_reference);
    assert.deepEqual(restoredBody.app_request_context.app_request, supplied);
    const points = await id('line').getAttribute('points');
    const routePosts = posts.filter(path => path === '/api/prototype/app-route').length;
    await id('completeRequest').fill(JSON.stringify({...supplied, avoid_unpaved: true}));
    const refusing = page.waitForResponse(res => new URL(res.url()).pathname === '/api/prototype/app-policy');
    await id('calculate').click(); assert.equal((await refusing).status(), 422); await ready();
    assert.equal(posts.filter(path => path === '/api/prototype/app-route').length, routePosts);
    assert.equal(await id('line').getAttribute('points'), points);
    assert.equal(await id('strictStart').isDisabled(), true);
    assert.equal(await page.evaluate(() => localStorage.getItem('country-browser-marker')), 'synthetic-retained');
    assert.deepEqual(external, []); assert.deepEqual(errors, []);
    console.log(JSON.stringify({status: 'PASS_REGISTERED_COUNTRY_CHROMIUM', external_requests: 0,
      synthetic_storage_retained: true, navigation_allowed: false, phone_acceptance: 'UNVERIFIED'}));
  } finally { if (context) await context.close(); if (browser) await browser.close(); }
}
main().catch(error => { console.error('Country browser acceptance failed: ' + error.message); process.exitCode = 1; });
