
// ---------------------------------------------------------------- Thistle's own defaults. Anyone can change them in about:config.
// The look: E_DX Rose, tabs down the side, split view
pref("extensions.activeThemeID", "rose@thistle.etworks.xyz");
pref("sidebar.revamp", true);
pref("sidebar.verticalTabs", true);
pref("browser.tabs.splitView.enabled", true);
pref("sidebar.verticalTabs.dragToPinPromo.dismissed", true); // a card with other companies' logos on it

// Nothing about you is reported to anyone
pref("datareporting.policy.dataSubmissionEnabled", false);
pref("datareporting.healthreport.uploadEnabled", false);
pref("datareporting.usage.uploadEnabled", false);
pref("toolkit.telemetry.unified", false);
pref("toolkit.telemetry.server", "data:,");
pref("app.normandy.enabled", false);
pref("app.shield.optoutstudies.enabled", false);
pref("browser.discovery.enabled", false);
pref("extensions.getAddons.showPane", false);
pref("extensions.htmlaboutaddons.recommendations.enabled", false);
pref("dom.private-attribution.submission.enabled", false);

// No sponsored tiles, stories, suggestions or adverts for other products
pref("browser.newtabpage.activity-stream.showSponsored", false);
pref("browser.newtabpage.activity-stream.showSponsoredTopSites", false);
pref("browser.newtabpage.activity-stream.feeds.section.topstories", false);
pref("browser.topsites.contile.enabled", false);
pref("browser.vpn_promo.enabled", false);
pref("browser.promo.focus.enabled", false);
pref("browser.promo.pin.enabled", false);
pref("browser.aboutwelcome.enabled", false);
pref("browser.preonboarding.enabled", false);
pref("browser.ml.chat.enabled", false);

// Thistle isn't Mozilla's, so none of Mozilla's sign-ins or services either: Sync, Relay, Pocket, Monitor and the rest
pref("identity.fxaccounts.enabled", false);
pref("signon.firefoxRelay.feature", "disabled");
pref("extensions.pocket.enabled", false);
pref("browser.preferences.moreFromMozilla", false);
pref("browser.contentblocking.report.lockwise.enabled", false);
pref("browser.contentblocking.report.monitor.enabled", false);
pref("browser.contentblocking.report.show_mobile_app", false);
pref("browser.contentblocking.report.hide_vpn_banner", true);
pref("browser.newtabpage.activity-stream.asrouter.userprefs.cfr.addons", false);
pref("browser.newtabpage.activity-stream.asrouter.userprefs.cfr.features", false);
pref("messaging-system.askForFeedback", false);
pref("ui.new-webcompat-reporter.enabled", false); // sends broken sites to Mozilla
pref("browser.preferences.experimental.hidden", true);
pref("browser.settings-redesign.promo.dismissed", true);
pref("browser.newtabpage.activity-stream.feeds.snippets", false);
pref("browser.contentblocking.report.vpn.enabled", false);
pref("browser.contentblocking.report.proxy.enabled", false);
pref("extensions.htmlaboutaddons.discover.enabled", false);
pref("lightweightThemes.recommendedThemes", "[]");
pref("browser.topsites.useRemoteSetting", false);

// Help, feedback and updates are Thistle's own
pref("app.support.baseURL", "https://edx-x11.github.io/Thistle/help.html?topic=");
pref("app.feedback.baseURL", "https://github.com/Edx-X11/Thistle/issues");
pref("app.releaseNotesURL", "https://github.com/Edx-X11/Thistle/releases");
pref("app.releaseNotesURL.aboutDialog", "https://github.com/Edx-X11/Thistle/releases");
pref("app.update.url.manual", "https://github.com/Edx-X11/Thistle/releases/latest");
pref("app.update.url.details", "https://github.com/Edx-X11/Thistle/releases/latest");
pref("browser.contentblocking.report.social.url", "https://edx-x11.github.io/Thistle/help.html?topic=tracking");
pref("browser.contentblocking.report.cookie.url", "https://edx-x11.github.io/Thistle/help.html?topic=tracking");
pref("browser.contentblocking.report.tracker.url", "https://edx-x11.github.io/Thistle/help.html?topic=tracking");
pref("browser.contentblocking.report.fingerprinter.url", "https://edx-x11.github.io/Thistle/help.html?topic=tracking");
pref("browser.contentblocking.report.cryptominer.url", "https://edx-x11.github.io/Thistle/help.html?topic=tracking");

// Safer by default
pref("dom.security.https_only_mode", true);
pref("browser.contentblocking.category", "strict");
pref("privacy.globalprivacycontrol.enabled", true);
pref("privacy.query_stripping.enabled", true);
pref("signon.rememberSignons", false); // the Vault keeps logins

// Location comes from the device; beaconDB (community run, no key) helps where the device can't say
pref("geo.provider.use_geoclue", true);
pref("geo.provider.network.url", "https://api.beacondb.net/v1/geolocate");
