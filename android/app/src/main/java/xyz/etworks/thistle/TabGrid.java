package xyz.etworks.thistle;

import android.graphics.Bitmap;
import android.graphics.Matrix;
import android.graphics.Outline;
import android.graphics.Typeface;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewOutlineProvider;
import android.widget.BaseAdapter;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.GridView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Every open tab as a card with a picture of its page. */
final class TabGrid extends LinearLayout {
    interface Tabs { int count(); String title(int i); String site(int i); Bitmap shot(int i); int now(); void pick(int i); void close(int i); void closeAll(); void add(); void done(); }

    private final Tabs tabs;
    private final TextView title;
    private final GridView grid;
    private final BaseAdapter cards;

    TabGrid(MainActivity a, Tabs tabs) {
        super(a);
        this.tabs = tabs;
        setOrientation(VERTICAL); setBackgroundColor(a.getColor(R.color.bg)); setClickable(true); // nothing behind it can be pressed
        LinearLayout head = new LinearLayout(a);
        head.setGravity(Gravity.CENTER_VERTICAL); head.setPadding(dp(20), dp(8), dp(8), dp(8));
        title = Ui.text(a, "", 22, R.color.ink);
        head.addView(title, new LayoutParams(0, -2, 1));
        head.addView(button("Close all", v -> tabs.closeAll()));
        addView(head);
        grid = new GridView(a);
        grid.setNumColumns(GridView.AUTO_FIT); grid.setColumnWidth(dp(156)); grid.setStretchMode(GridView.STRETCH_COLUMN_WIDTH);
        grid.setHorizontalSpacing(dp(12)); grid.setVerticalSpacing(dp(12)); grid.setPadding(dp(16), dp(4), dp(16), dp(16)); grid.setClipToPadding(false); grid.setSelector(android.R.color.transparent);
        cards = new BaseAdapter() {
            @Override public int getCount() { return tabs.count(); }
            @Override public Object getItem(int i) { return i; }
            @Override public long getItemId(int i) { return i; }
            @Override public View getView(int i, View old, ViewGroup in) { return card(i); }
        };
        grid.setAdapter(cards);
        addView(grid, new LayoutParams(-1, 0, 1));
        LinearLayout foot = new LinearLayout(a);
        foot.setPadding(dp(16), dp(8), dp(16), dp(8)); foot.setGravity(Gravity.CENTER_VERTICAL);
        Button add = button("New tab", v -> tabs.add());
        add.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x33000000), Ui.box(a, R.color.rose, 14, 0, 0), null));
        add.setTextColor(a.getColor(R.color.bg)); add.setTypeface(null, Typeface.BOLD);
        foot.addView(add, new LayoutParams(0, dp(52), 1));
        foot.addView(button("Done", v -> tabs.done()), new LayoutParams(-2, dp(52)));
        addView(foot);
        update();
        grid.setSelection(Math.max(0, tabs.now()));
    }

    private int dp(int n) { return Ui.dp(getContext(), n); }
    private Button button(String s, OnClickListener f) { Button b = new Button(getContext(), null, android.R.attr.borderlessButtonStyle); b.setText(s); b.setAllCaps(false); b.setTextSize(16); b.setTextColor(getContext().getColor(R.color.rose)); b.setOnClickListener(f); return b; }

    void update() { int n = tabs.count(); title.setText(n == 1 ? "1 tab" : n + " tabs"); cards.notifyDataSetChanged(); }

    private View card(int i) {
        android.content.Context c = getContext(); boolean on = i == tabs.now(); int edge = dp(on ? 3 : 1);
        LinearLayout v = new LinearLayout(c);
        v.setOrientation(VERTICAL); v.setBackground(Ui.box(c, R.color.panel, 16, on ? R.color.rose : R.color.edge, on ? 3 : 1)); v.setPadding(edge, edge, edge, edge);
        LinearLayout head = new LinearLayout(c);
        head.setGravity(Gravity.CENTER_VERTICAL); head.setPadding(dp(12), 0, 0, 0);
        TextView t = Ui.text(c, tabs.title(i), 14, R.color.ink);
        t.setSingleLine(true); t.setEllipsize(android.text.TextUtils.TruncateAt.END); if (on) t.setTypeface(null, Typeface.BOLD);
        t.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        head.addView(t, new LayoutParams(0, -2, 1));
        head.addView(Ui.icon(c, R.drawable.close, "Close " + tabs.title(i), x -> tabs.close(i)), new LayoutParams(dp(48), dp(48)));
        v.addView(head);
        FrameLayout page = new FrameLayout(c);
        page.setBackgroundColor(c.getColor(R.color.bg));
        Bitmap shot = tabs.shot(i);
        if (shot != null) {
            ImageView p = new ImageView(c);
            p.setImageBitmap(shot); p.setScaleType(ImageView.ScaleType.MATRIX);
            p.addOnLayoutChangeListener((w, l, tp, r, b, a1, a2, a3, a4) -> { float k = (r - l) / (float) shot.getWidth(); Matrix m = new Matrix(); m.setScale(k, k); p.setImageMatrix(m); });
            page.addView(p, new FrameLayout.LayoutParams(-1, -1));
        } else {
            String s = tabs.site(i); TextView first = Ui.text(c, s.isEmpty() ? "?" : s.substring(0, 1).toUpperCase(java.util.Locale.ROOT), 48, R.color.rose);
            first.setGravity(Gravity.CENTER); first.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO); page.addView(first, new FrameLayout.LayoutParams(-1, -1));
        }
        int round = dp(13);
        page.setOutlineProvider(new ViewOutlineProvider() { @Override public void getOutline(View w, Outline o) { o.setRoundRect(0, -round, w.getWidth(), w.getHeight(), round); } });
        page.setClipToOutline(true);
        v.addView(page, new LayoutParams(-1, dp(176)));
        v.setContentDescription(tabs.title(i) + (on ? ", the tab you're on" : "")); v.setOnClickListener(x -> tabs.pick(i));
        v.setLayoutParams(new GridView.LayoutParams(-1, -2));
        return v;
    }
}
