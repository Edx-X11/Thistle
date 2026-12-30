/* The part of the Chrome importer that needs the browser itself. Firefox only runs add-ons Mozilla has signed; Thistle
   makes one exception, for a file converted here, known by its exact SHA-256 (see tools/thistle.py). */
'use strict';
{
const { AddonManager } = ChromeUtils.importESModule('resource://gre/modules/AddonManager.sys.mjs');
const OURS = /^[a-p]{32}@chrome\.thistle\.etworks\.xyz$/, PREF = 'thistle.chrome.approved';
const approved = () => { try { return JSON.parse(Services.prefs.getStringPref(PREF, '{}')); } catch { return {}; } };
const approve = (id, list) => { const a = approved(); if (list.length) a[id] = list; else delete a[id]; Services.prefs.setStringPref(PREF, JSON.stringify(a)); Services.prefs.savePrefFile(null); };
const wants = a => { const p = (a && a.userPermissions) || {}; return new Set([...(p.permissions || []), ...(p.origins || [])]); };

this.thistleChrome = class extends ExtensionAPI {
  getAPI(context) {
    const { ExtensionError } = ExtensionUtils;
    return { thistleChrome: {
      async list() { return (await AddonManager.getAddonsByTypes(['extension'])).filter(a => OURS.test(a.id)).map(a => ({ id: a.id, name: a.name, version: a.version, on: a.isActive })); },
      async install(id, data, update) {
        if (!OURS.test(id)) throw new ExtensionError('Not a converted extension.');
        const path = PathUtils.join(PathUtils.tempDir, `${id}-${Date.now()}.xpi`), before = approved()[id] || []; let result = 'failed', sum;
        try {
          await IOUtils.write(path, new Uint8Array(data)); sum = await IOUtils.computeHexDigest(path, 'sha256'); approve(id, [...before, sum]);
          const had = await AddonManager.getAddonByID(id), install = await AddonManager.getInstallForFile(await IOUtils.getFile(path), 'application/x-xpinstall', { source: 'thistle-chrome' });
          if (!install || install.error || !install.addon || install.addon.id !== id) throw new ExtensionError(`Thistle can't run this one${install && install.error ? ` (${install.error})` : ''}.`);
          const old = wants(had), more = !had || [...wants(install.addon)].some(p => !old.has(p));
          if (update && more) { install.cancel(); return result = 'asks'; }
          result = await new Promise((yes, no) => {
            install.addListener({ onInstallEnded: () => yes('installed'), onInstallCancelled: () => yes('cancelled'), onDownloadCancelled: () => yes('cancelled'), onInstallFailed: () => no(new ExtensionError(`Installing it failed (${install.error}).`)) });
            if (update) install.install(); else AddonManager.installAddonFromAOM(context.xulBrowser, context.uri, install);
          });
          return result;
        } finally { approve(id, result === 'installed' ? [sum] : before); IOUtils.remove(path, { ignoreAbsent: true }).catch(() => {}); }
      },
    } };
  }
};
}
