package xyz.etworks.thistle;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.util.Patterns;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.PopupMenu;
import android.widget.ProgressBar;
import android.widget.Toast;

import org.mozilla.geckoview.ContentBlocking;
import org.mozilla.geckoview.GeckoResult;
import org.mozilla.geckoview.GeckoRuntime;
import org.mozilla.geckoview.GeckoRuntimeSettings;
import org.mozilla.geckoview.GeckoSession;
import org.mozilla.geckoview.GeckoView;
import org.mozilla.geckoview.WebResponse;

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
        boolean back, forward;
    }

    private static final int PERMISSIONS = 1;
    private final List<Tab> tabs = new ArrayList<>();
    private Tab now;
    private GeckoView view;
    private EditText address;
    private Button count;
    private ProgressBar progress;
    private LinearLayout bar;
    private Prompts prompts;
    private GeckoSession.PermissionDelegate.Callback asking;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        prompts = new Prompts(this);
        buildScreen();
        if (runtime == null) {
            ContentBlocking.Settings blocking = new ContentBlocking.Settings.Builder()
                    .enhancedTrackingProtectionLevel(ContentBlocking.EtpLevel.STRICT)
                    .cookieBehavior(ContentBlocking.CookieBehavior.ACCEPT_FIRST_PARTY_AND_ISOLATE_OTHERS).build();
            runtime = GeckoRuntime.create(getApplicationContext(), new GeckoRuntimeSettings.Builder()
                    .contentBlocking(blocking)
                    .allowInsecureConnections(GeckoRuntimeSettings.HTTPS_ONLY)
                    .globalPrivacyControlEnabled(true)
                    .preferredColorScheme(GeckoRuntimeSettings.COLOR_SCHEME_SYSTEM).build());
        }
        ready("thistle", "thistle@etworks.xyz");
        ready("weather", "weather@thistle.etworks.xyz");
        open(link(getIntent()));
    }

    private void ready(String folder, String id) {
        runtime.getWebExtensionController().ensureBuiltIn("resource://android/assets/" + folder + "/", id).accept(
                ext -> { if (ext != null) PAGES.put(folder, ext.metaData.baseUrl); },
                e -> say("Couldn't start " + folder + ": " + (e == null ? "" : e.getMessage())));
    }

    private static String link(Intent i) {
        Uri u = i == null ? null : i.getData();
        return u != null && ("http".equals(u.getScheme()) || "https".equals(u.getScheme())) ? u.toString() : "https://duckduckgo.com/";
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        if (i.getData() != null) open(link(i));
    }

    // ---------------------------------------------------------------- the screen

    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    private Button button(String text, String label, View.OnClickListener f) {
        Button b = new Button(this, null, android.R.attr.borderlessButtonStyle);
        b.setText(text); b.setContentDescription(label); b.setTextSize(18); b.setMinWidth(dp(48)); b.setMinimumWidth(dp(48));
        b.setTextColor(getColor(R.color.ink)); b.setAllCaps(false); b.setOnClickListener(f);
        return b;
    }

    private void buildScreen() {
        LinearLayout all = new LinearLayout(this);
        all.setOrientation(LinearLayout.VERTICAL);
        all.setBackgroundColor(getColor(R.color.bg));
        all.setOnApplyWindowInsetsListener((v, in) -> {
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets s = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime() | WindowInsets.Type.displayCutout());
                v.setPadding(s.left, s.top, s.right, s.bottom);
                return WindowInsets.CONSUMED;
            }
            return v.onApplyWindowInsets(in);
        });
        view = new GeckoView(this);
        all.addView(view, new LinearLayout.LayoutParams(-1, 0, 1));
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        all.addView(progress, new LinearLayout.LayoutParams(-1, dp(3)));

        bar = new LinearLayout(this); // at the bottom, where a thumb reaches
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dp(8), dp(6), 0, dp(6));
        address = new EditText(this);
        address.setSingleLine(true); address.setTextSize(16); address.setSelectAllOnFocus(true); address.setHint("Search or type an address");
        address.setTextColor(getColor(R.color.ink)); address.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI); address.setImeOptions(EditorInfo.IME_ACTION_GO);
        android.graphics.drawable.GradientDrawable field = new android.graphics.drawable.GradientDrawable();
        field.setColor(getColor(R.color.panel)); field.setCornerRadius(dp(12));
        address.setBackground(field); address.setPadding(dp(14), dp(11), dp(14), dp(11));
        address.setOnEditorActionListener((v, a, e) -> { go(address.getText().toString()); return true; });
        address.setOnFocusChangeListener((v, on) -> { if (now != null) address.setText(on ? now.url : shown(now)); if (on) address.post(address::selectAll); });
        bar.addView(address, new LinearLayout.LayoutParams(0, -2, 1));
        count = button("1", "Tabs", v -> showTabs());
        bar.addView(count);
        bar.addView(button("\u22ee", "Menu", this::showMenu));
        all.addView(bar, new LinearLayout.LayoutParams(-1, -2));
        setContentView(all);
    }

    /** The site's name, not the whole address: that's the part that says who you're talking to. */
    private static String shown(Tab t) {
        Uri u = Uri.parse(t.url);
        if ("moz-extension".equals(u.getScheme())) return t.title.isEmpty() ? "Thistle" : t.title;
        String h = u.getHost();
        return h == null ? t.url : ("http".equals(u.getScheme()) ? "Not secure: " : "") + h;
    }

    private void refresh() {
        count.setText(String.valueOf(tabs.size()));
        if (now != null && !address.hasFocus()) address.setText(shown(now));
    }

    private void go(String typed) {
        String s = typed.trim();
        if (s.isEmpty() || now == null) return;
        String url = s.matches("(?i)https?://.*") ? s
                : !s.contains(" ") && (Patterns.WEB_URL.matcher(s).matches() || s.startsWith("localhost")) ? "https://" + s
                : "https://duckduckgo.com/?q=" + Uri.encode(s);
        address.clearFocus();
        ((InputMethodManager) getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(address.getWindowToken(), 0);
        now.session.loadUri(url);
    }

    private void showMenu(View at) {
        PopupMenu m = new PopupMenu(this, at);
        item(m, "New tab", () -> open("https://duckduckgo.com/"));
        if (now != null && now.forward) item(m, "Forward", () -> now.session.goForward());
        item(m, "Reload", () -> { if (now != null) now.session.reload(); });
        item(m, "Share", () -> { if (now != null) startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, now.url), null)); });
        item(m, "Patch chat", () -> page("thistle", "patch/patch.html"));
        item(m, "Feeds", () -> page("thistle", "feeds/feeds.html"));
        item(m, "Weather", () -> page("weather", "panel.html"));
        item(m, "Vault", () -> page("thistle", "vault/vault.html"));
        item(m, "Page scripts", () -> page("thistle", "scripts/scripts.html"));
        m.show();
    }

    private static void item(PopupMenu m, String title, Runnable f) {
        m.getMenu().add(title).setOnMenuItemClickListener(i -> { f.run(); return true; });
    }

    private void page(String ext, String path) {
        String base = PAGES.get(ext);
        if (base == null) { say("Still starting. Try again in a moment."); return; }
        for (Tab t : tabs) if (t.url.startsWith(base + path)) { show(t); return; }
        open(base + path);
    }

    private void showTabs() {
        String[] names = new String[tabs.size()];
        for (int i = 0; i < names.length; i++) names[i] = (tabs.get(i) == now ? "\u2022 " : "") + (tabs.get(i).title.isEmpty() ? shown(tabs.get(i)) : tabs.get(i).title);
        new AlertDialog.Builder(this).setTitle("Tabs").setItems(names, (d, i) -> show(tabs.get(i)))
                .setPositiveButton("New tab", (d, i) -> open("https://duckduckgo.com/"))
                .setNegativeButton("Close this tab", (d, i) -> close(now)).show();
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
        if (now != null && now != t) runtime.getWebExtensionController().setTabActive(now.session, false);
        now = t;
        view.releaseSession();
        view.setSession(t.session);
        runtime.getWebExtensionController().setTabActive(t.session, true);
        refresh();
    }

    private void close(Tab t) {
        if (t == null) return;
        int i = tabs.indexOf(t);
        tabs.remove(t);
        if (now == t) { view.releaseSession(); now = null; }
        t.session.close();
        if (tabs.isEmpty()) open("https://duckduckgo.com/"); else if (now == null) show(tabs.get(Math.max(0, i - 1)));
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
            @Override public void onLocationChange(GeckoSession x, String url, List<GeckoSession.PermissionDelegate.ContentPermission> p, Boolean gesture) { t.url = url == null ? "" : url; if (t == now) refresh(); }
            @Override public GeckoResult<GeckoSession> onNewSession(GeckoSession x, String uri) {
                Tab n = make(); // Gecko opens it and loads the page itself
                view.post(() -> { if (tabs.contains(n)) show(n); });
                return GeckoResult.fromValue(n.session);
            }
        });
        s.setProgressDelegate(new GeckoSession.ProgressDelegate() {
            @Override public void onProgressChange(GeckoSession x, int p) { if (t == now) progress.setProgress(p >= 100 ? 0 : p); }
        });
        s.setContentDelegate(new GeckoSession.ContentDelegate() {
            @Override public void onTitleChange(GeckoSession x, String title) { t.title = title == null ? "" : title; if (t == now) refresh(); }
            @Override public void onCloseRequest(GeckoSession x) { close(t); }
            @Override public void onCrash(GeckoSession x) { recover(t); }
            @Override public void onKill(GeckoSession x) { recover(t); }
            @Override public void onFullScreen(GeckoSession x, boolean on) {
                bar.setVisibility(on ? View.GONE : View.VISIBLE); progress.setVisibility(on ? View.GONE : View.VISIBLE);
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

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (address.hasFocus()) address.clearFocus();
        else if (now != null && now.back) now.session.goBack();
        else if (tabs.size() > 1) close(now);
        else super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        for (Tab t : tabs) t.session.close();
        super.onDestroy();
    }
}
