package xyz.etworks.thistle;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.text.Html;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.widget.BaseAdapter;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.PopupMenu;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** The pages you've kept, newest first. They stay on this phone, and can come from or go to any other browser as a file. */
public final class Bookmarks extends Activity {
    static final class Mark { final String url, title; Mark(String url, String title) { this.url = url; this.title = title.isEmpty() ? url : title; } }
    private static final int IN = 1, OUT = 2, BIGGEST = 20_000_000;

    static List<Mark> all(Context c) {
        List<Mark> l = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(Prefs.of(c).getString("bookmarks", "[]"));
            for (int i = 0; i < a.length(); i++) { JSONObject o = a.getJSONObject(i); l.add(new Mark(o.getString("url"), o.optString("title"))); }
        } catch (JSONException e) { return l; }
        return l;
    }
    private static void keep(Context c, List<Mark> l) {
        JSONArray a = new JSONArray();
        try { for (Mark m : l) a.put(new JSONObject().put("url", m.url).put("title", m.title)); } catch (JSONException e) { return; }
        Prefs.of(c).edit().putString("bookmarks", a.toString()).apply();
    }
    static boolean has(Context c, String url) { for (Mark m : all(c)) if (m.url.equals(url)) return true; return false; }
    static void add(Context c, String url, String title) { List<Mark> l = all(c); l.removeIf(m -> m.url.equals(url)); l.add(0, new Mark(url, title)); keep(c, l); }
    static void remove(Context c, String url) { List<Mark> l = all(c); l.removeIf(m -> m.url.equals(url)); keep(c, l); }

    /** The file every browser can save its bookmarks as. */
    static List<Mark> read(String html) {
        List<Mark> l = new ArrayList<>();
        Matcher m = Pattern.compile("<a\\s[^>]*?href\\s*=\\s*\"([^\"]*)\"[^>]*>(.*?)</a>", Pattern.CASE_INSENSITIVE | Pattern.DOTALL).matcher(html);
        while (m.find()) { String u = plain(m.group(1)); if (u.matches("(?i)https?://.+")) l.add(new Mark(u, plain(m.group(2)).trim())); }
        return l;
    }
    private static String plain(String s) { return s.indexOf('&') < 0 && s.indexOf('<') < 0 ? s : Html.fromHtml(s, Html.FROM_HTML_MODE_LEGACY).toString(); }
    static String write(List<Mark> l) {
        StringBuilder b = new StringBuilder("<!DOCTYPE NETSCAPE-Bookmark-file-1>\n<META HTTP-EQUIV=\"Content-Type\" CONTENT=\"text/html; charset=UTF-8\">\n<TITLE>Bookmarks</TITLE>\n<H1>Bookmarks</H1>\n<DL><p>\n");
        for (Mark m : l) b.append("    <DT><A HREF=\"").append(TextUtils.htmlEncode(m.url)).append("\">").append(TextUtils.htmlEncode(m.title)).append("</A>\n");
        return b.append("</DL><p>\n").toString();
    }

    private List<Mark> marks;
    private BaseAdapter rows;
    private TextView none;

    @Override protected void attachBaseContext(Context base) { super.attachBaseContext(base); Prefs.dress(this, base); }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        setTitle("Bookmarks");
        marks = all(this);
        LinearLayout all = new LinearLayout(this), head = new LinearLayout(this);
        all.setOrientation(LinearLayout.VERTICAL); all.setBackgroundColor(getColor(R.color.bg));
        Ui.insets(all); Ui.bars(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.addView(Ui.icon(this, R.drawable.back, "Back", v -> finish()), new LinearLayout.LayoutParams(Ui.dp(this, 56), Ui.dp(this, 56)));
        TextView title = Ui.text(this, "Bookmarks", 22, R.color.ink);
        if (Build.VERSION.SDK_INT >= 28) title.setAccessibilityHeading(true);
        head.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
        head.addView(Ui.icon(this, R.drawable.more, "More", this::more), new LinearLayout.LayoutParams(Ui.dp(this, 56), Ui.dp(this, 56)));
        all.addView(head);
        none = Ui.text(this, "Nothing here yet. Open a page you like, then press Add bookmark in the menu. To bring them from another browser, save its bookmarks as a file and press the three dots above.", 17, R.color.ink);
        none.setPadding(Ui.dp(this, 20), Ui.dp(this, 16), Ui.dp(this, 20), 0);
        all.addView(none);
        ListView list = new ListView(this);
        list.setDivider(null);
        rows = new BaseAdapter() {
            @Override public int getCount() { return marks.size(); }
            @Override public Object getItem(int i) { return marks.get(i); }
            @Override public long getItemId(int i) { return i; }
            @Override public View getView(int i, View old, android.view.ViewGroup in) { return row(marks.get(i)); }
        };
        list.setAdapter(rows);
        all.addView(list, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(all);
        show();
    }

    private void show() { none.setVisibility(marks.isEmpty() ? View.VISIBLE : View.GONE); rows.notifyDataSetChanged(); }

    private View row(Mark m) {
        LinearLayout r = new LinearLayout(this), words = new LinearLayout(this);
        r.setGravity(Gravity.CENTER_VERTICAL); r.setPadding(Ui.dp(this, 20), Ui.dp(this, 6), Ui.dp(this, 4), Ui.dp(this, 6)); r.setMinimumHeight(Ui.dp(this, 60));
        words.setOrientation(LinearLayout.VERTICAL);
        TextView t = Ui.text(this, m.title, 17, R.color.ink); t.setMaxLines(2); t.setEllipsize(TextUtils.TruncateAt.END);
        String host = Uri.parse(m.url).getHost();
        TextView s = Ui.text(this, host == null ? m.url : host.replaceFirst("^www\\.", ""), 14, R.color.ink); s.setAlpha(.75f); s.setSingleLine(true);
        words.addView(t); words.addView(s);
        r.addView(words, new LinearLayout.LayoutParams(0, -2, 1));
        r.addView(Ui.icon(this, R.drawable.close, "Remove " + m.title, v -> { remove(this, m.url); int at = marks.indexOf(m); marks.remove(m); show(); undo(m, at); }), new LinearLayout.LayoutParams(Ui.dp(this, 48), Ui.dp(this, 48)));
        r.setBackground(Ui.pressed(this));
        r.setOnClickListener(v -> { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(m.url), this, MainActivity.class)); finish(); });
        return r;
    }

    private void undo(Mark m, int at) {
        new AlertDialog.Builder(this).setMessage("Removed \"" + m.title + "\".").setPositiveButton("OK", null).setNegativeButton("Undo", (d, w) -> { marks.add(Math.min(at, marks.size()), m); keep(this, marks); show(); }).show();
    }

    private void more(View at) {
        PopupMenu p = new PopupMenu(this, at);
        p.getMenu().add("Bring in from a file").setOnMenuItemClickListener(i -> { pick(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), IN); return true; });
        if (!marks.isEmpty()) p.getMenu().add("Save to a file").setOnMenuItemClickListener(i -> { pick(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("text/html").putExtra(Intent.EXTRA_TITLE, "Thistle bookmarks.html"), OUT); return true; });
        p.show();
    }
    private void pick(Intent i, int code) { try { startActivityForResult(i, code); } catch (android.content.ActivityNotFoundException e) { say("This phone has no app for choosing files."); } }
    private void say(String s) { Toast.makeText(this, s, Toast.LENGTH_LONG).show(); }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (result != RESULT_OK || data == null || data.getData() == null) return;
        try {
            if (code == OUT) { try (OutputStream o = getContentResolver().openOutputStream(data.getData(), "wt")) { o.write(write(marks).getBytes(StandardCharsets.UTF_8)); } say("Saved."); return; }
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            try (InputStream in = getContentResolver().openInputStream(data.getData())) { byte[] k = new byte[65536]; for (int n; (n = in.read(k)) > 0; ) { b.write(k, 0, n); if (b.size() > BIGGEST) throw new IOException("too big"); } }
            java.util.Set<String> have = new java.util.HashSet<>(); for (Mark m : marks) have.add(m.url);
            int n = 0;
            for (Mark m : read(new String(b.toByteArray(), StandardCharsets.UTF_8))) if (have.add(m.url)) { marks.add(m); n++; }
            keep(this, marks); show();
            say(n == 0 ? "There was nothing new in that file." : n == 1 ? "1 bookmark added." : n + " bookmarks added.");
        } catch (IOException | SecurityException | NullPointerException e) { say(code == OUT ? "Couldn't save the file." : "Couldn't read that file."); }
    }
}
