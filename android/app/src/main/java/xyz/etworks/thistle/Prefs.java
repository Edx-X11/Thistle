package xyz.etworks.thistle;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.net.Uri;

import org.mozilla.geckoview.ContentBlocking;
import org.mozilla.geckoview.GeckoRuntimeSettings;

/** What people choose in Settings, and how the browser and its engine follow it. */
final class Prefs {
    /** Name, where a search goes, and the page a new tab opens. */
    static final String[][] ENGINES = {
            {"DuckDuckGo", "https://duckduckgo.com/?q=", "https://duckduckgo.com/"},
            {"Ecosia", "https://www.ecosia.org/search?q=", "https://www.ecosia.org/"},
            {"Startpage", "https://www.startpage.com/sp/search?query=", "https://www.startpage.com/"},
            {"Brave Search", "https://search.brave.com/search?q=", "https://search.brave.com/"},
            {"Google", "https://www.google.com/search?q=", "https://www.google.com/"},
            {"Bing", "https://www.bing.com/search?q=", "https://www.bing.com/"}};
    static final int SYSTEM = 0, LIGHT = 1, DARK = 2;

    private Prefs() {}

    static SharedPreferences of(Context c) { return c.getSharedPreferences("settings", Context.MODE_PRIVATE); }
    static int engine(Context c) { return Math.max(0, Math.min(ENGINES.length - 1, of(c).getInt("engine", 0))); }
    static int theme(Context c) { return of(c).getInt("theme", SYSTEM); }
    static boolean top(Context c) { return of(c).getBoolean("top", false); }
    static boolean keep(Context c) { return of(c).getBoolean("keep", true); }
    static boolean strict(Context c) { return of(c).getBoolean("strict", true); }
    static boolean secure(Context c) { return of(c).getBoolean("secure", true); }
    static int text(Context c) { return of(c).getInt("text", 100); }
    static String homeSetting(Context c) { return of(c).getString("home", ""); }
    static String home(Context c) { String h = homeSetting(c); return h.isEmpty() ? ENGINES[engine(c)][2] : h; }
    static String search(Context c, String words) { return ENGINES[engine(c)][1] + Uri.encode(words); }

    /** Tells the engine. Text size and dark pages show on a page once it's loaded again. */
    static void apply(Context c, GeckoRuntimeSettings s) {
        ContentBlocking.Settings b = s.getContentBlocking();
        b.setEnhancedTrackingProtectionLevel(strict(c) ? ContentBlocking.EtpLevel.STRICT : ContentBlocking.EtpLevel.DEFAULT);
        s.setAllowInsecureConnections(secure(c) ? GeckoRuntimeSettings.HTTPS_ONLY : GeckoRuntimeSettings.ALLOW_ALL);
        s.setPreferredColorScheme(theme(c) == DARK ? GeckoRuntimeSettings.COLOR_SCHEME_DARK : theme(c) == LIGHT ? GeckoRuntimeSettings.COLOR_SCHEME_LIGHT : GeckoRuntimeSettings.COLOR_SCHEME_SYSTEM);
        s.setAutomaticFontSizeAdjustment(false);
        s.setFontSizeFactor(text(c) / 100f);
    }

    /** Light or dark for a whole screen. Call it before the screen reads any colour. */
    static void dress(Activity a, Context base) {
        int t = theme(base);
        if (t == SYSTEM) return;
        Configuration c = new Configuration();
        c.fontScale = 0; // "not set": everything but light or dark stays the system's
        c.uiMode = t == DARK ? Configuration.UI_MODE_NIGHT_YES : Configuration.UI_MODE_NIGHT_NO;
        a.applyOverrideConfiguration(c);
    }
    static boolean dark(Context c) { return (c.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES; }
}
