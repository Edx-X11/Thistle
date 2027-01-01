package xyz.etworks.thistle;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.role.RoleManager;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageButton;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import org.mozilla.geckoview.StorageController;

import java.util.function.Consumer;
import java.util.function.Supplier;

/** Settings: how Thistle looks, what it opens and what it blocks. */
public final class SettingsActivity extends Activity {
    private LinearLayout list;

    @Override protected void attachBaseContext(Context base) { super.attachBaseContext(base); Prefs.dress(this, base); }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        setTitle("Settings");
        LinearLayout all = new LinearLayout(this);
        all.setOrientation(LinearLayout.VERTICAL);
        all.setBackgroundColor(getColor(R.color.bg));
        Ui.insets(all); Ui.bars(this);
        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        ImageButton back = Ui.icon(this, R.drawable.back, "Back", v -> finish());
        head.addView(back, new LinearLayout.LayoutParams(Ui.dp(this, 56), Ui.dp(this, 56)));
        TextView title = Ui.text(this, "Settings", 22, R.color.ink);
        if (Build.VERSION.SDK_INT >= 28) title.setAccessibilityHeading(true);
        head.addView(title);
        all.addView(head);
        list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        list.setPadding(0, 0, 0, Ui.dp(this, 32));
        ScrollView scroll = new ScrollView(this);
        scroll.addView(list);
        all.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(all);
        rows();
        if (state != null) scroll.post(() -> scroll.scrollTo(0, state.getInt("at")));
        this.scroll = scroll;
    }
    private ScrollView scroll;
    @Override protected void onSaveInstanceState(Bundle out) { super.onSaveInstanceState(out); out.putInt("at", scroll.getScrollY()); }

    private void rows() {
        list.removeAllViews();
        section("Look");
        choice("Theme", new String[]{"Same as the phone", "Light", "Dark"}, Prefs.theme(this), i -> { put("theme", i); recreate(); });
        choice("Address bar", new String[]{"At the bottom", "At the top"}, Prefs.top(this) ? 1 : 0, i -> put("top", i == 1));
        Integer[] sizes = {80, 90, 100, 115, 130, 150, 175, 200}; String[] names = new String[sizes.length]; int at = 2;
        for (int i = 0; i < sizes.length; i++) { names[i] = sizes[i] + "%"; if (sizes[i] == Prefs.text(this)) at = i; }
        choice("Text size on websites", names, at, i -> put("text", (int) sizes[i]));

        section("Browsing");
        String[] engines = new String[Prefs.ENGINES.length];
        for (int i = 0; i < engines.length; i++) engines[i] = Prefs.ENGINES[i][0];
        choice("Search with", engines, Prefs.engine(this), i -> put("engine", i));
        String home = Prefs.homeSetting(this);
        row("New tabs open", home.isEmpty() ? engines[Prefs.engine(this)] : home, null, v -> askHome());
        toggle("Keep my tabs", "They're there again when you come back", () -> Prefs.keep(this), on -> put("keep", on));

        section("Privacy");
        choice("Tracking protection", new String[]{"Strict: blocks the most, and a few sites may break", "Standard: blocks less, and sites work as they expect"}, Prefs.strict(this) ? 0 : 1, i -> put("strict", i == 0));
        toggle("Secure connections only", "Asks before opening a site that isn't encrypted", () -> Prefs.secure(this), on -> put("secure", on));
        row("Clear browsing data", "Cookies, sign-ins and saved files from websites", null, v -> clear());

        section("Thistle");
        row("Make Thistle the main browser", "Links from other apps open here", null, v -> main());
        row("Page scripts, Vault, Feeds and Weather", "Each has its own settings, in the menu next to the address bar", null, null);
        row("Guide", null, null, v -> open("https://github.com/Edx-X11/Thistle/wiki"));
        row("Help", null, null, v -> open("https://edx-x11.github.io/Thistle/help.html"));
        row("Report a problem", null, null, v -> open("https://github.com/Edx-X11/Thistle/issues"));
        row("Look for a new version", "This is Thistle " + version() + ", engine " + org.mozilla.geckoview.BuildConfig.MOZILLA_VERSION, null, v -> open("https://github.com/Edx-X11/Thistle/releases/latest"));
    }

    private String version() { try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; } catch (Exception e) { return ""; } }

    // ---------------------------------------------------------------- the kinds of row

    private void section(String name) {
        TextView t = Ui.text(this, name, 14, R.color.rose);
        t.setPadding(Ui.dp(this, 20), Ui.dp(this, 24), Ui.dp(this, 20), Ui.dp(this, 6));
        t.setTypeface(null, android.graphics.Typeface.BOLD);
        if (Build.VERSION.SDK_INT >= 28) t.setAccessibilityHeading(true);
        list.addView(t);
    }

    private View row(String title, String about, View end, View.OnClickListener f) {
        LinearLayout r = new LinearLayout(this), words = new LinearLayout(this);
        r.setGravity(Gravity.CENTER_VERTICAL); r.setMinimumHeight(Ui.dp(this, 60));
        r.setPadding(Ui.dp(this, 20), Ui.dp(this, 10), Ui.dp(this, 20), Ui.dp(this, 10));
        words.setOrientation(LinearLayout.VERTICAL);
        words.addView(Ui.text(this, title, 17, R.color.ink));
        if (about != null) { TextView s = Ui.text(this, about, 14, R.color.ink); s.setAlpha(.75f); words.addView(s); }
        r.addView(words, new LinearLayout.LayoutParams(0, -2, 1));
        if (end != null) { LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2); p.leftMargin = Ui.dp(this, 16); r.addView(end, p); }
        if (f != null) { r.setBackground(Ui.pressed(this)); r.setOnClickListener(f); }
        list.addView(r, new LinearLayout.LayoutParams(-1, -2));
        return r;
    }

    private void choice(String title, String[] options, int now, Consumer<Integer> set) {
        String short_ = options[now].split(":")[0];
        row(title, short_, null, v -> new AlertDialog.Builder(this).setTitle(title).setSingleChoiceItems(options, now, (d, i) -> { d.dismiss(); if (i != now) { set.accept(i); rows(); } }).setNegativeButton("Cancel", null).show());
    }

    private void toggle(String title, String about, Supplier<Boolean> get, Consumer<Boolean> set) {
        Switch s = new Switch(this);
        s.setChecked(get.get()); s.setClickable(false); s.setFocusable(false); // the whole row is the button
        s.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        View r = row(title, about, s, null);
        r.setBackground(Ui.pressed(this));
        r.setOnClickListener(v -> { boolean on = !get.get(); set.accept(on); s.setChecked(on); });
        r.setAccessibilityDelegate(new View.AccessibilityDelegate() {
            @Override public void onInitializeAccessibilityNodeInfo(View v, android.view.accessibility.AccessibilityNodeInfo n) { super.onInitializeAccessibilityNodeInfo(v, n); n.setClassName(Switch.class.getName()); n.setCheckable(true); n.setChecked(get.get()); }
        });
    }

    // ---------------------------------------------------------------- what they do

    private void put(String k, Object v) {
        android.content.SharedPreferences.Editor e = Prefs.of(this).edit();
        if (v instanceof Boolean) e.putBoolean(k, (Boolean) v); else if (v instanceof Integer) e.putInt(k, (Integer) v); else e.putString(k, (String) v);
        e.apply();
        if (MainActivity.runtime() != null) Prefs.apply(this, MainActivity.runtime().getSettings());
    }

    private void askHome() {
        EditText e = new EditText(this);
        e.setText(Prefs.homeSetting(this)); e.setHint("etworks.xyz"); e.setSingleLine(true); e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        FrameLayout box = new FrameLayout(this);
        box.setPadding(Ui.dp(this, 20), Ui.dp(this, 8), Ui.dp(this, 20), 0); box.addView(e);
        new AlertDialog.Builder(this).setTitle("New tabs open").setMessage("Type a site, or leave it empty for your search page.").setView(box).setNegativeButton("Cancel", null)
                .setPositiveButton("Save", (d, w) -> {
                    String s = e.getText().toString().trim();
                    if (!s.isEmpty() && !s.matches("(?i)https?://.*")) s = "https://" + s;
                    if (!s.isEmpty() && (Uri.parse(s).getHost() == null || s.contains(" "))) { Toast.makeText(this, "That isn't a site's address.", Toast.LENGTH_LONG).show(); return; }
                    put("home", s); rows();
                }).show();
    }

    private void clear() {
        new AlertDialog.Builder(this).setTitle("Clear browsing data?").setMessage("This signs you out of websites. Your bookmarks, Vault, feeds and page scripts stay, and so do your open tabs.").setNegativeButton("Cancel", null)
                .setPositiveButton("Clear", (d, w) -> {
                    if (MainActivity.runtime() == null) return;
                    // websites only: the extensions keep what they've saved
                    MainActivity.runtime().getStorageController().clearData(StorageController.ClearFlags.COOKIES | StorageController.ClearFlags.DOM_STORAGES | StorageController.ClearFlags.ALL_CACHES | StorageController.ClearFlags.AUTH_SESSIONS)
                            .accept(x -> Toast.makeText(this, "Browsing data cleared", Toast.LENGTH_SHORT).show(), x -> Toast.makeText(this, "Couldn't clear all of it. Try again.", Toast.LENGTH_LONG).show());
                }).show();
    }

    private void main() {
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                RoleManager m = getSystemService(RoleManager.class);
                if (m.isRoleHeld(RoleManager.ROLE_BROWSER)) { Toast.makeText(this, "Thistle already is your main browser.", Toast.LENGTH_SHORT).show(); return; }
                if (m.isRoleAvailable(RoleManager.ROLE_BROWSER)) { startActivityForResult(m.createRequestRoleIntent(RoleManager.ROLE_BROWSER), 1); return; }
            }
            startActivity(new Intent(Settings.ACTION_MANAGE_DEFAULT_APPS_SETTINGS));
        } catch (Exception e) { Toast.makeText(this, "Android didn't open that. Look for Default apps in your phone's settings.", Toast.LENGTH_LONG).show(); }
    }

    private void open(String url) { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url), this, MainActivity.class)); finish(); }
}
