/* Looks for newer versions of converted Chrome extensions once a day. Desktop only. */
if (browser.thistleChrome) browser.thistleChrome.ready();
if (browser.thistleChrome && browser.alarms) {
  browser.alarms.create('chrome-extensions', { delayInMinutes: 10, periodInMinutes: 1440 });
  browser.alarms.onAlarm.addListener(a => { if (a.name === 'chrome-extensions') ChromeConvert.update(); });
}
