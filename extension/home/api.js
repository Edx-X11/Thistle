/* The one thing moods need from the browser itself: which page a new tab opens. */
'use strict';
{
const module = ['resource:///modules/AboutNewTab.sys.mjs', 'resource:///modules/AboutNewTab.jsm'];
const load = (name, places) => { for (const p of places) { try { return ChromeUtils.importESModule(p)[name]; } catch (e) {} } throw new Error(name); };
const newTab = () => { try { return ChromeUtils.importESModule(module[0]).AboutNewTab; } catch (e) { return ChromeUtils.import(module[1]).AboutNewTab; } };

this.thistleHome = class extends ExtensionAPI {
  onShutdown() { const n = newTab(); if (n.newTabURL === this.extension.baseURI.resolve('home/home.html')) n.resetNewTabURL(); }
  getAPI(context) {
    const ours = context.extension.baseURI.resolve('home/home.html');
    return { thistleHome: { async use(on) { const n = newTab(); if (on) { if (n.newTabURL !== ours) n.newTabURL = ours; } else if (n.newTabURL === ours) n.resetNewTabURL(); },
      // Firefox warns about hidden tabs and offers to disable what hides them. Here that is the browser's own workspaces.
      async calm() { const { ExtensionSettingsStore: S } = ChromeUtils.importESModule('resource://gre/modules/ExtensionSettingsStore.sys.mjs'), id = context.extension.id, type = 'tabHideNotification'; await S.initialize(); if (!(S.getSetting(type, id) || {}).value) await S.addSetting(id, type, id, true, () => false); },
      async bring() { const M = load('MigrationUtils', ['resource:///modules/MigrationUtils.sys.mjs', 'moz-src:///browser/components/migration/MigrationUtils.sys.mjs']); M.showMigrationWizard(context.xulBrowser.ownerGlobal, { entrypoint: M.MIGRATION_ENTRYPOINTS.NEWTAB }); },
      // tabs down the side or across the top. null: this browser has only the top
      async tabs(where) { const k = 'sidebar.verticalTabs'; if (Services.prefs.getPrefType(k) !== Services.prefs.PREF_BOOL || parseInt(Services.appinfo.version) < 136) return null; if (where === 'side') Services.prefs.setBoolPref('sidebar.revamp', true); if (where === 'side' || where === 'top') Services.prefs.setBoolPref(k, where === 'side'); return Services.prefs.getBoolPref(k) ? 'side' : 'top'; },
      async main(ask) { const S = load('ShellService', ['moz-src:///browser/components/shell/ShellService.sys.mjs', 'resource:///modules/ShellService.sys.mjs']); if (ask) { try { await S.setDefaultBrowser(false, false); } catch (e) { Cu.reportError(e); } } try { return !!S.isDefaultBrowser(false, false); } catch (e) { return false; } },
    } };
  }
};
}
