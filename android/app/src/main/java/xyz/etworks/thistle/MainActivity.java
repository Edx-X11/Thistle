package xyz.etworks.thistle;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.util.Patterns;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.PopupMenu;
import android.widget.ProgressBar;
import android.widget.Toast;

import org.mozilla.geckoview.ContentBlocking;
import org.mozilla.geckoview.GeckoResult;
import org.mozilla.geckoview.GeckoRuntime;
import org.mozilla.geckoview.GeckoRuntimeSettings;
import org.mozilla.geckoview.AllowOrDeny;
import org.mozilla.geckoview.GeckoSession;
import org.mozilla.geckoview.GeckoSessionSettings;
import org.mozilla.geckoview.WebRequestError;
import org.mozilla.geckoview.GeckoView;
import org.mozilla.geckoview.WebResponse;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Thistle for Android: Mozilla's GeckoView engine with the same page scripts, Patch, feeds, Vault and weather. */
public final class MainActivity extends Activity {

    private static GeckoRuntime runtime;
    /** Where each built-in extension's pages live, once it's ready. */
    private static final Map<String, String> PAGES = new HashMap<>();

    private static final class Tab {
        GeckoSession session;
        String url = "", title = "";
        boolean back, forward, desktop;
        /** Brought back from last time, and not loaded until someone looks at it. */
        boolean asleep;
        Bitmap shot;
        /** The tab it was opened from, to go back to when it closes. */
        Tab from;
    }

    private static final int PERMISSIONS = 1;
    private final List<Tab> tabs = new ArrayList<>();
    private Tab now;
    private GeckoView view;
    private EditText address;
    private Button count;
    private ProgressBar progress;
    private LinearLayout bar, finder;
    private FrameLayout root;
    private TabGrid grid;
    private int theme;
    private boolean dark, top;
    private Prompts prompts;
    private GeckoSession.PermissionDelegate.Callback asking;

    static GeckoRuntime runtime() { return runtime; }

    @Override protected void attachBaseContext(Context base) { super.attachBaseContext(base); Prefs.dress(this, base); }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        theme = Prefs.theme(this);
        prompts = new Prompts(this);
        buildScreen();
        if (runtime == null) {
            GeckoRuntimeSettings settings = new GeckoRuntimeSettings.Builder()
                    .contentBlocking(new ContentBlocking.Settings.Builder().cookieBehavior(ContentBlocking.CookieBehavior.ACCEPT_FIRST_PARTY_AND_ISOLATE_OTHERS).build())
                    .globalPrivacyControlEnabled(true).build();
            Prefs.apply(this, settings);
            runtime = GeckoRuntime.create(getApplicationContext(), settings);
        }
        ready("thistle", "thistle@etworks.xyz");
        ready("weather", "weather@thistle.etworks.xyz");
        if (android.os.Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
        boolean again = state != null && restore(state.getString("tabs")) || state == null && Prefs.keep(this) && restore(Prefs.of(this).getString("tabs", null));
        String link = state == null ? link(getIntent()) : null; // a link that opened the app isn't opened twice
        if (link != null) open(link); else if (!again) open(Prefs.home(this));
    }

    // ---------------------------------------------------------------- tabs that are still there next time

    private String saved() {
        JSONArray l = new JSONArray();
        try {
            for (Tab t : tabs) { String u = kept(t.url); if (!u.isEmpty()) l.put(new JSONObject().put("url", u).put("title", t.title).put("now", t == now)); }
        } catch (JSONException e) { return "[]"; }
        return l.toString();
    }

    /** Thistle's own pages get a new address on every phone, so they're kept by name. */
    private static String kept(String url) {
        for (Map.Entry<String, String> p : PAGES.entrySet()) if (url.startsWith(p.getValue() + "vault/fill.html")) return ""; else if (url.startsWith(p.getValue())) return "own:" + p.getKey() + "/" + url.substring(p.getValue().length()).split("[?#]")[0];
        return url.startsWith("own:") || url.matches("(?i)https?://.*") ? url : "";
    }

    private boolean restore(String text) {
        try {
            JSONArray l = new JSONArray(text == null ? "[]" : text);
            Tab front = null;
            for (int i = 0; i < l.length(); i++) {
                JSONObject o = l.getJSONObject(i);
                Tab t = make();
                t.asleep = true; t.url = o.getString("url"); t.title = o.optString("title");
                if (o.optBoolean("now") || front == null) front = t;
            }
            if (front != null) show(front);
            return front != null;
        } catch (JSONException e) { return false; }
    }

    /** Loads a tab that was brought back. One of Thistle's own pages may have to wait for its extension. */
    private void wake(Tab t) {
        if (!t.asleep) return;
        String url = t.url;
        if (url.startsWith("own:")) {
            int cut = url.indexOf('/');
            String base = PAGES.get(url.substring(4, cut));
            if (base == null) return; // ready() comes back to it
            url = base + url.substring(cut + 1);
        }
        t.asleep = false;
        t.session.loadUri(url);
    }

    @Override protected void onSaveInstanceState(Bundle out) { super.onSaveInstanceState(out); out.putString("tabs", saved()); }

    @Override
    protected void onPause() {
        super.onPause();
        Prefs.of(this).edit().putString("tabs", Prefs.keep(this) ? saved() : null).apply();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (Prefs.theme(this) != theme) recreate(); // only a new screen can take a theme that isn't the phone's
        else if (Prefs.top(this) != top) rebuild();
    }

    @Override
    public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        if (Prefs.dark(this) != dark) rebuild(); // the phone went light or dark
    }

    private void ready(String folder, String id) {
        runtime.getWebExtensionController().ensureBuiltIn("resource://android/assets/" + folder + "/", id).accept(
                ext -> { if (ext != null) { PAGES.put(folder, ext.metaData.baseUrl); if (now != null) wake(now); } },
                e -> say("Couldn't start " + folder + ": " + (e == null ? "" : e.getMessage())));
    }

    private static String link(Intent i) {
        Uri u = i == null ? null : i.getData();
        return u != null && ("http".equals(u.getScheme()) || "https".equals(u.getScheme())) ? u.toString() : null;
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        String u = link(i);
        if (u != null) { hideGrid(); open(u); }
    }

    // ---------------------------------------------------------------- the screen

    private int dp(int n) { return Ui.dp(this, n); }

    private Button button(String text, String label, View.OnClickListener f) {
        Button b = new Button(this, null, android.R.attr.borderlessButtonStyle);
        b.setText(text); b.setContentDescription(label); b.setTextSize(18); b.setMinWidth(dp(48)); b.setMinimumWidth(dp(48));
        b.setTextColor(getColor(R.color.ink)); b.setAllCaps(false); b.setOnClickListener(f);
        return b;
    }

    /** New colours or a moved bar, around the same open pages. */
    private void rebuild() {
        hideGrid(); hideFind();
        view.releaseSession();
        buildScreen();
        if (now != null) { view.setSession(now.session); Ui.straighten(view); refresh(); }
    }

    private void buildScreen() {
        dark = Prefs.dark(this); top = Prefs.top(this);
        LinearLayout all = new LinearLayout(this);
        all.setOrientation(LinearLayout.VERTICAL);
        all.setBackgroundColor(getColor(R.color.bg));
        view = new GeckoView(this);
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);

        bar = new LinearLayout(this); // at the bottom unless Settings says otherwise, where a thumb reaches
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dp(8), dp(6), 0, dp(6));
        address = new EditText(this);
        address.setId(R.id.address);
        address.setSingleLine(true); address.setTextSize(16); address.setSelectAllOnFocus(true); address.setHint("Search or type an address");
        address.setTextColor(getColor(R.color.ink)); address.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI); address.setImeOptions(EditorInfo.IME_ACTION_GO);
        android.graphics.drawable.GradientDrawable field = new android.graphics.drawable.GradientDrawable();
        field.setColor(getColor(R.color.panel)); field.setCornerRadius(dp(12));
        address.setBackground(field); address.setPadding(dp(14), dp(11), dp(14), dp(11));
        address.setOnEditorActionListener((v, a, e) -> { if (e == null || e.getAction() == android.view.KeyEvent.ACTION_DOWN) go(address.getText().toString()); return true; }); // a real Enter key also reports being let go
        address.setOnFocusChangeListener((v, on) -> { if (now != null) address.setText(on ? now.url : shown(now)); if (!on) return;
            String was = address.getText().toString(); address.selectAll(); address.post(() -> { if (address.hasFocus() && was.equals(address.getText().toString())) address.selectAll(); }); }); // not once typing has begun
        bar.addView(address, new LinearLayout.LayoutParams(0, -2, 1));
        count = button("1", "Tabs", v -> showTabs());
        count.setTextSize(14); count.setPadding(0, 0, 0, 0); count.setTypeface(null, android.graphics.Typeface.BOLD);
        count.setBackground(new android.graphics.drawable.InsetDrawable(Ui.box(this, R.color.bg, 7, R.color.ink, 2), dp(11)));
        bar.addView(count, new LinearLayout.LayoutParams(dp(48), dp(48)));
        bar.addView(Ui.icon(this, R.drawable.more, "Menu", this::showMenu), new LinearLayout.LayoutParams(dp(48), dp(48)));
        LinearLayout.LayoutParams page = new LinearLayout.LayoutParams(-1, 0, 1), line = new LinearLayout.LayoutParams(-1, dp(3)), row = new LinearLayout.LayoutParams(-1, -2);
        if (Prefs.top(this)) { all.addView(bar, row); all.addView(progress, line); all.addView(view, page); }
        else { all.addView(view, page); all.addView(progress, line); all.addView(bar, row); }
        root = new FrameLayout(this);
        root.setBackgroundColor(getColor(R.color.bg));
        root.addView(all);
        Ui.insets(root); Ui.bars(this);
        setContentView(root);
    }

    /** The site's name, not the whole address: that's the part that says who you're talking to. */
    private static String shown(Tab t) {
        Uri u = Uri.parse(t.url);
        if ("moz-extension".equals(u.getScheme())) return t.title.isEmpty() ? "Thistle" : t.title;
        if ("own".equals(u.getScheme())) return t.title.isEmpty() ? "Thistle" : t.title;
        String h = u.getHost();
        return h == null ? t.url : ("http".equals(u.getScheme()) ? "Not secure: " : "") + h;
    }

    private void refresh() {
        count.setText(String.valueOf(tabs.size()));
        count.setContentDescription("Tabs");
        if (now != null && !address.hasFocus()) address.setText(shown(now));
    }

    private void go(String typed) {
        String s = typed.trim();
        if (s.isEmpty() || now == null) return;
        String url = s.matches("(?i)https?://.*") ? s
                : !s.contains(" ") && (Patterns.WEB_URL.matcher(s).matches() || s.startsWith("localhost")) ? "https://" + s
                : Prefs.search(this, s);
        view.requestFocus();
        ((InputMethodManager) getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(address.getWindowToken(), 0);
        now.session.loadUri(url);
    }

    private void showMenu(View at) {
        picture(null); // the menu can lead to another tab, and this is the last look at this one
        PopupMenu m = new PopupMenu(this, at);
        boolean site = now != null && now.url.matches("(?i)https?://.*");
        item(m, "New tab", () -> open(Prefs.home(this)));
        if (now != null && now.forward) item(m, "Forward", () -> now.session.goForward());
        item(m, "Reload", () -> { if (now != null) now.session.reload(); });
        if (site) {
            Tab t = now;
            boolean kept = Bookmarks.has(this, t.url);
            item(m, kept ? "Remove bookmark" : "Add bookmark", () -> { if (kept) Bookmarks.remove(this, t.url); else Bookmarks.add(this, t.url, t.title); say(kept ? "Bookmark removed" : "Bookmark added"); });
        }
        if (site) { Tab t = now; item(m, "Fill password", () -> fill(t)); }
        item(m, "Bookmarks", () -> startActivity(new Intent(this, Bookmarks.class)));
        if (now != null) item(m, "Find in page", this::showFind);
        if (site) {
            Tab t = now;
            item(m, t.desktop ? "Phone version" : "Desktop version", () -> desktop(t));
            item(m, "Save as PDF", () -> pdf(t));
        }
        item(m, "Share", () -> { if (now != null) share(now.url); });
        item(m, "Patch chat", () -> page("thistle", "patch/patch.html"));
        item(m, "Feeds", () -> page("thistle", "feeds/feeds.html"));
        item(m, "Weather", () -> page("weather", "panel.html"));
        item(m, "Vault", () -> page("thistle", "vault/vault.html"));
        item(m, "Page scripts", () -> page("thistle", "scripts/scripts.html"));
        item(m, "Settings", () -> startActivity(new Intent(this, SettingsActivity.class)));
        m.show();
    }

    /** The Vault's page for signing in. It fills the page it came from, and then asks to be closed. */
    private void fill(Tab t) {
        String base = PAGES.get("thistle");
        if (base == null) { say("Still starting. Try again in a moment."); return; }
        ((InputMethodManager) getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(view.getWindowToken(), 0); // or Back would only close the keyboard
        open(base + "vault/fill.html?for=" + Uri.encode(t.url));
        now.from = t;
    }

    private void desktop(Tab t) {
        t.desktop = !t.desktop;
        GeckoSessionSettings s = t.session.getSettings();
        s.setUserAgentMode(t.desktop ? GeckoSessionSettings.USER_AGENT_MODE_DESKTOP : GeckoSessionSettings.USER_AGENT_MODE_MOBILE);
        s.setViewportMode(t.desktop ? GeckoSessionSettings.VIEWPORT_MODE_DESKTOP : GeckoSessionSettings.VIEWPORT_MODE_MOBILE);
        t.session.reload();
    }

    private void pdf(Tab t) {
        String name = (t.title.isEmpty() ? shown(t) : t.title).replaceAll("[\\\\/:*?\"<>|\\p{Cntrl}]", " ").trim();
        String file = (name.length() > 80 ? name.substring(0, 80).trim() : name.isEmpty() ? "Page" : name) + ".pdf";
        t.session.saveAsPdf().accept(in -> { if (in == null) say("Couldn't make a PDF of this page."); else Downloads.keep(this, file, "application/pdf", in); }, e -> say("Couldn't make a PDF of this page."));
    }

    // ---------------------------------------------------------------- find in page

    private void showFind() {
        if (finder != null || now == null) return;
        Tab t = now;
        finder = new LinearLayout(this);
        finder.setGravity(Gravity.CENTER_VERTICAL); finder.setBackgroundColor(getColor(R.color.bg)); finder.setPadding(dp(8), dp(6), 0, dp(6)); finder.setClickable(true);
        EditText words = new EditText(this);
        words.setSingleLine(true); words.setTextSize(16); words.setHint("Find in page"); words.setTextColor(getColor(R.color.ink)); words.setImeOptions(EditorInfo.IME_ACTION_SEARCH);
        words.setBackground(Ui.box(this, R.color.panel, 12, 0, 0)); words.setPadding(dp(14), dp(11), dp(14), dp(11));
        android.widget.TextView said = Ui.text(this, "", 14, R.color.ink);
        said.setPadding(dp(10), 0, dp(2), 0); said.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        t.session.getFinder().setDisplayFlags(GeckoSession.FINDER_DISPLAY_HIGHLIGHT_ALL);
        java.util.function.BiConsumer<String, Integer> look = (s, flags) -> t.session.getFinder().find(s, flags).accept(r -> {
            if (r == null || s != null && !words.getText().toString().equals(s)) return; // an answer to something typed earlier
            said.setText(!r.found ? "None" : r.total > 0 ? r.current + " of " + r.total : ""); }, e -> { });
        words.addTextChangedListener(new android.text.TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) { }
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) { }
            @Override public void afterTextChanged(android.text.Editable s) { if (s.length() == 0) { t.session.getFinder().clear(); said.setText(""); } else look.accept(s.toString(), 0); }
        });
        words.setOnEditorActionListener((v, a, e) -> { if ((e == null || e.getAction() == android.view.KeyEvent.ACTION_DOWN) && words.length() > 0) look.accept(null, 0); return true; });
        finder.addView(words, new LinearLayout.LayoutParams(0, -2, 1));
        finder.addView(said);
        finder.addView(Ui.icon(this, R.drawable.up, "Previous", v -> { if (words.length() > 0) look.accept(null, GeckoSession.FINDER_FIND_BACKWARDS); }), new LinearLayout.LayoutParams(dp(44), dp(48)));
        finder.addView(Ui.icon(this, R.drawable.down, "Next", v -> { if (words.length() > 0) look.accept(null, 0); }), new LinearLayout.LayoutParams(dp(44), dp(48)));
        finder.addView(Ui.icon(this, R.drawable.close, "Close find", v -> hideFind()), new LinearLayout.LayoutParams(dp(48), dp(48)));
        LinearLayout all = (LinearLayout) root.getChildAt(0);
        all.addView(finder, all.indexOfChild(bar), new LinearLayout.LayoutParams(-1, -2));
        bar.setVisibility(View.GONE);
        words.requestFocus();
        words.postDelayed(() -> ((InputMethodManager) getSystemService(INPUT_METHOD_SERVICE)).showSoftInput(words, 0), 150);
    }

    private boolean hideFind() {
        if (finder == null) return false;
        ((InputMethodManager) getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(finder.getWindowToken(), 0);
        ((LinearLayout) root.getChildAt(0)).removeView(finder);
        finder = null; bar.setVisibility(View.VISIBLE);
        for (Tab t : tabs) if (t.session.isOpen()) t.session.getFinder().clear();
        view.requestFocus();
        return true;
    }

    // ---------------------------------------------------------------- pressing and holding something

    private void held(GeckoSession.ContentDelegate.ContextElement e) {
        String link = e.linkUri, pic = e.type == GeckoSession.ContentDelegate.ContextElement.TYPE_IMAGE ? e.srcUri : null;
        List<String> names = new ArrayList<>(); List<Runnable> does = new ArrayList<>();
        java.util.function.BiConsumer<String, Runnable> can = (n, f) -> { names.add(n); does.add(f); };
        if (link != null && link.matches("(?i)https?://.*")) {
            can.accept("Open in new tab", () -> open(link));
            can.accept("Open in the background", () -> { behind(link); say("Opened behind this page"); });
        }
        if (link != null && !link.toLowerCase(java.util.Locale.ROOT).startsWith("javascript:")) {
            can.accept("Copy link", () -> copy(link.replaceFirst("(?i)^(mailto|tel):", "")));
            can.accept("Share link", () -> share(link));
        }
        if (pic != null && pic.matches("(?i)https?://.*")) {
            can.accept("Open picture", () -> open(pic));
            can.accept("Copy picture's address", () -> copy(pic));
        }
        if (names.isEmpty()) return;
        String title = link != null ? link : e.altText != null && !e.altText.isEmpty() ? e.altText : pic;
        new AlertDialog.Builder(this).setTitle(title.length() > 120 ? title.substring(0, 120) + "\u2026" : title).setItems(names.toArray(new String[0]), (d, i) -> does.get(i).run()).show();
    }

    private void copy(String s) { ((android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(android.content.ClipData.newPlainText("link", s)); if (android.os.Build.VERSION.SDK_INT < 33) say("Copied"); }
    private void share(String s) { startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, s), null)); }

    private void behind(String url) { Tab t = make(); t.url = url; t.session.open(runtime); t.session.loadUri(url); refresh(); }

    private static void item(PopupMenu m, String title, Runnable f) {
        m.getMenu().add(title).setOnMenuItemClickListener(i -> { f.run(); return true; });
    }

    private void page(String ext, String path) {
        String base = PAGES.get(ext);
        if (base == null) { say("Still starting. Try again in a moment."); return; }
        for (Tab t : tabs) if (t.url.startsWith(base + path) || t.url.equals("own:" + ext + "/" + path)) { show(t); return; }
        open(base + path);
    }

    /** A picture of the page in front, for its card. */
    private void picture(Runnable then) {
        Tab t = now;
        boolean[] done = {false};
        Runnable once = () -> { if (!done[0]) { done[0] = true; if (then != null) then.run(); } };
        if (t == null || t.asleep) { once.run(); return; }
        try {
            view.capturePixels().accept(b -> {
                if (b != null && b.getWidth() > 0) { int w = Math.min(b.getWidth(), dp(220)); t.shot = Bitmap.createScaledBitmap(b, w, Math.max(1, Math.round(b.getHeight() * (w / (float) b.getWidth()))), true); if (grid != null) grid.update(); }
                once.run();
            }, e -> once.run());
        } catch (RuntimeException e) { once.run(); return; }
        view.postDelayed(once, 350); // a page that won't be drawn doesn't hold the tabs up
    }

    private void showTabs() {
        view.requestFocus();
        ((InputMethodManager) getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(address.getWindowToken(), 0);
        picture(() -> {
            if (grid != null || isFinishing()) return;
            grid = new TabGrid(this, new TabGrid.Tabs() {
                @Override public int count() { return tabs.size(); }
                @Override public String title(int i) { Tab t = tabs.get(i); return t.title.isEmpty() ? shown(t) : t.title; }
                @Override public String site(int i) { String s = shown(tabs.get(i)).replaceFirst("^Not secure: ", ""); return s.replaceFirst("^www\\.", ""); }
                @Override public Bitmap shot(int i) { return tabs.get(i).shot; }
                @Override public int now() { return tabs.indexOf(now); }
                @Override public void pick(int i) { hideGrid(); show(tabs.get(i)); }
                @Override public void close(int i) { boolean last = tabs.size() == 1; MainActivity.this.close(tabs.get(i)); if (last) hideGrid(); else grid.update(); }
                @Override public void closeAll() {
                    new AlertDialog.Builder(MainActivity.this).setMessage(tabs.size() == 1 ? "Close this tab?" : "Close all " + tabs.size() + " tabs?").setNegativeButton("Cancel", null)
                            .setPositiveButton("Close", (d, w) -> { hideGrid(); List<Tab> old = new ArrayList<>(tabs); open(Prefs.home(MainActivity.this)); for (Tab t : old) MainActivity.this.close(t); }).show();
                }
                @Override public void add() { hideGrid(); open(Prefs.home(MainActivity.this)); }
                @Override public void done() { hideGrid(); }
            });
            root.addView(grid, new FrameLayout.LayoutParams(-1, -1));
            root.getChildAt(0).setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
        });
    }

    private boolean hideGrid() {
        if (grid == null) return false;
        root.removeView(grid); grid = null;
        root.getChildAt(0).setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_AUTO);
        return true;
    }

    private void say(String s) { Toast.makeText(this, s, Toast.LENGTH_LONG).show(); }

    // ---------------------------------------------------------------- tabs

    private void open(String url) {
        Tab t = make();
        t.session.open(runtime);
        show(t);
        t.session.loadUri(url);
    }

    private void show(Tab t) {
        if (t != now) hideFind();
        if (now != null && now != t) runtime.getWebExtensionController().setTabActive(now.session, false);
        now = t;
        if (t.asleep && !t.session.isOpen()) t.session.open(runtime);
        view.releaseSession();
        view.setSession(t.session); Ui.straighten(view);
        runtime.getWebExtensionController().setTabActive(t.session, true);
        wake(t);
        refresh();
    }

    private void close(Tab t) {
        if (t == null) return;
        int i = tabs.indexOf(t);
        tabs.remove(t);
        if (now == t) { view.releaseSession(); now = null; }
        t.session.close();
        if (tabs.isEmpty()) open(Prefs.home(this)); else if (now == null) show(t.from != null && tabs.contains(t.from) ? t.from : tabs.get(Math.max(0, i - 1)));
        refresh();
    }

    private Tab make() {
        Tab t = new Tab();
        GeckoSession s = t.session = new GeckoSession();
        tabs.add(t);
        s.setPromptDelegate(prompts);
        s.setNavigationDelegate(new GeckoSession.NavigationDelegate() {
            @Override public void onCanGoBack(GeckoSession x, boolean can) { t.back = can; }
            @Override public void onCanGoForward(GeckoSession x, boolean can) { t.forward = can; }
            @Override public void onLocationChange(GeckoSession x, String url, List<GeckoSession.PermissionDelegate.ContentPermission> p, Boolean gesture) { if (t.asleep) return; t.url = url == null ? "" : url; if (t == now) refresh(); }
            @Override public GeckoResult<AllowOrDeny> onLoadRequest(GeckoSession x, LoadRequest r) {
                if (!Links.elsewhere(r.uri)) return GeckoResult.allow();
                if (r.uri.equalsIgnoreCase("thistle:done")) { // only Thistle's own pages can say this
                    String base = PAGES.get("thistle");
                    if (base != null && t.url.startsWith(base)) view.post(() -> close(t));
                    return GeckoResult.deny();
                }
                if (t == now) Links.open(MainActivity.this, prompts, r.uri, r.hasUserGesture, u -> t.session.loadUri(u));
                return GeckoResult.deny();
            }
            @Override public GeckoResult<String> onLoadError(GeckoSession x, String uri, WebRequestError e) { return GeckoResult.fromValue(Oops.page(uri, e)); }
            @Override public GeckoResult<GeckoSession> onNewSession(GeckoSession x, String uri) {
                Tab n = make(); n.from = t; // Gecko opens it and loads the page itself
                view.post(() -> { if (tabs.contains(n)) show(n); });
                return GeckoResult.fromValue(n.session);
            }
        });
        s.setProgressDelegate(new GeckoSession.ProgressDelegate() {
            @Override public void onProgressChange(GeckoSession x, int p) { if (t == now) progress.setProgress(p >= 100 ? 0 : p); }
        });
        s.setContentDelegate(new GeckoSession.ContentDelegate() {
            @Override public void onTitleChange(GeckoSession x, String title) { if (t.asleep) return; t.title = title == null ? "" : title; if (t == now) refresh(); }
            @Override public void onContextMenu(GeckoSession x, int left, int down, ContextElement e) { if (t == now) held(e); }
            @Override public void onCloseRequest(GeckoSession x) { close(t); }
            @Override public void onCrash(GeckoSession x) { recover(t); }
            @Override public void onKill(GeckoSession x) { recover(t); }
            @Override public void onFullScreen(GeckoSession x, boolean on) {
                hideFind(); bar.setVisibility(on ? View.GONE : View.VISIBLE); progress.setVisibility(on ? View.GONE : View.VISIBLE);
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN); else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
            }
            @Override public void onExternalResponse(GeckoSession x, WebResponse r) { Downloads.save(MainActivity.this, r); }
        });
        s.setPermissionDelegate(new GeckoSession.PermissionDelegate() {
            @Override public void onAndroidPermissionsRequest(GeckoSession x, String[] wanted, Callback cb) {
                if (wanted == null || asking != null) { cb.reject(); return; }
                asking = cb; requestPermissions(wanted, PERMISSIONS);
            }
            @Override public GeckoResult<Integer> onContentPermissionRequest(GeckoSession x, ContentPermission p) {
                String what = p.permission == PERMISSION_GEOLOCATION ? "know where you are" : p.permission == PERMISSION_DESKTOP_NOTIFICATION ? "send you notifications" : p.permission == PERMISSION_PERSISTENT_STORAGE ? "keep data on this device" : null;
                if (p.permission == PERMISSION_AUTOPLAY_INAUDIBLE) return GeckoResult.fromValue(ContentPermission.VALUE_ALLOW);
                if (what == null) return GeckoResult.fromValue(ContentPermission.VALUE_DENY);
                Uri u = Uri.parse(p.uri);
                String who = "moz-extension".equals(u.getScheme()) ? "Thistle" : u.getHost();
                return prompts.ask(who + " wants to " + what + ".", "Allow", "Don't allow").map(yes -> yes ? ContentPermission.VALUE_ALLOW : ContentPermission.VALUE_DENY);
            }
        });
        return t;
    }

    private void recover(Tab t) {
        if (!tabs.contains(t)) return;
        String url = t.url;
        t.session.open(runtime);
        if (!url.isEmpty()) t.session.loadUri(url);
        if (t == now) say("That page stopped, so Thistle opened it again.");
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] names, int[] got) {
        if (code != PERMISSIONS || asking == null) return;
        boolean any = false; // roughly where you are is enough: Android lets people allow only that
        boolean all = got.length > 0;
        for (int i = 0; i < got.length; i++) { boolean ok = got[i] == android.content.pm.PackageManager.PERMISSION_GRANTED; all &= ok; any |= ok && (names[i].equals(Manifest.permission.ACCESS_COARSE_LOCATION)); }
        if (all || any) asking.grant(); else asking.reject();
        asking = null;
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        prompts.picked(code, result == RESULT_OK ? data : null);
    }

    /** Android 12 and older. Newer ones call back() themselves. */
    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() { back(); }

    private void back() {
        if (hideGrid() || hideFind()) return;
        if (address.hasFocus()) view.requestFocus();
        else if (now != null && now.back) now.session.goBack();
        else if (tabs.size() > 1) close(now);
        else moveTaskToBack(true);
    }

    @Override
    protected void onDestroy() {
        for (Tab t : tabs) t.session.close();
        super.onDestroy();
    }
}
