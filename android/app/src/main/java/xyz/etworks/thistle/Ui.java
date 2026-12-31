package xyz.etworks.thistle;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.graphics.drawable.ColorDrawable;
import android.view.View;
import android.view.WindowInsets;
import android.widget.ImageButton;
import android.widget.TextView;

/** The few pieces every screen shares. */
final class Ui {
    private Ui() {}

    static int dp(Context c, int n) { return Math.round(n * c.getResources().getDisplayMetrics().density); }

    static TextView text(Context c, String s, int size, int colour) { TextView t = new TextView(c); t.setText(s); t.setTextSize(size); t.setTextColor(c.getColor(colour)); return t; }

    static ImageButton icon(Context c, int picture, String label, View.OnClickListener f) {
        ImageButton b = new ImageButton(c, null, android.R.attr.borderlessButtonStyle);
        b.setImageResource(picture); b.setColorFilter(c.getColor(R.color.ink)); b.setContentDescription(label); b.setMinimumWidth(dp(c, 48)); b.setMinimumHeight(dp(c, 48)); b.setOnClickListener(f);
        return b;
    }

    static GradientDrawable box(Context c, int fill, int radius, int edge, int width) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(c.getColor(fill)); g.setCornerRadius(dp(c, radius)); if (edge != 0) g.setStroke(dp(c, width), c.getColor(edge));
        return g;
    }

    static Drawable pressed(Context c) { return new RippleDrawable(ColorStateList.valueOf(c.getColor(R.color.rose) & 0x33ffffff), null, new ColorDrawable(0xffffffff)); }

    /** Dark symbols in the system's bars on a light screen, and the other way round. */
    @SuppressWarnings("deprecation")
    static void bars(android.app.Activity a) {
        boolean dark = Prefs.dark(a);
        a.getWindow().setBackgroundDrawable(new ColorDrawable(a.getColor(R.color.bg)));
        a.getWindow().setStatusBarColor(a.getColor(R.color.bg)); a.getWindow().setNavigationBarColor(a.getColor(R.color.bg));
        a.getWindow().getDecorView().setSystemUiVisibility(dark ? 0 : View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
    }

    /** Keeps a screen clear of the system's bars, the keyboard and the camera. */
    static void insets(View v) {
        v.setOnApplyWindowInsetsListener((w, in) -> {
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets s = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime() | WindowInsets.Type.displayCutout());
                w.setPadding(s.left, s.top, s.right, s.bottom);
                return WindowInsets.CONSUMED;
            }
            w.setPadding(in.getSystemWindowInsetLeft(), in.getSystemWindowInsetTop(), in.getSystemWindowInsetRight(), in.getSystemWindowInsetBottom());
            return in.consumeSystemWindowInsets();
        });
    }

    /** GeckoView tells screen readers that everything on a page is lower than it is, by as much as the page is from the
     *  top of the screen, so their highlight is drawn in the wrong place. This moves it back, and does nothing if the page is already where it should be. */
    static void straighten(View page) {
        if (android.os.Build.VERSION.SDK_INT < 29) return;
        View.AccessibilityDelegate was = page.getAccessibilityDelegate();
        if (was == null || was instanceof Straight) return;
        page.setAccessibilityDelegate(new Straight(was));
    }

    private static final class Straight extends View.AccessibilityDelegate {
        private final View.AccessibilityDelegate was;
        Straight(View.AccessibilityDelegate was) { this.was = was; }
        @Override public android.view.accessibility.AccessibilityNodeProvider getAccessibilityNodeProvider(View v) {
            android.view.accessibility.AccessibilityNodeProvider p = was.getAccessibilityNodeProvider(v);
            return p == null ? null : new android.view.accessibility.AccessibilityNodeProvider() {
                @Override public android.view.accessibility.AccessibilityNodeInfo createAccessibilityNodeInfo(int id) { return right(p.createAccessibilityNodeInfo(id)); }
                private android.view.accessibility.AccessibilityNodeInfo right(android.view.accessibility.AccessibilityNodeInfo n) {
                    android.view.accessibility.AccessibilityNodeInfo page = n == null ? null : p.createAccessibilityNodeInfo(HOST_VIEW_ID);
                    if (page == null) return n;
                    android.graphics.Rect r = new android.graphics.Rect(); int[] at = new int[2];
                    page.getBoundsInScreen(r); v.getLocationOnScreen(at);
                    if (r.left != 2 * at[0] || r.top != 2 * at[1]) return n; // right already, or wrong in a way this doesn't know
                    n.getBoundsInScreen(r); r.offset(-at[0], -at[1]); n.setBoundsInScreen(r);
                    return n;
                }
                @Override public boolean performAction(int id, int action, android.os.Bundle with) { return p.performAction(id, action, with); }
                @Override public android.view.accessibility.AccessibilityNodeInfo findFocus(int focus) { return right(p.findFocus(focus)); }
                @Override public java.util.List<android.view.accessibility.AccessibilityNodeInfo> findAccessibilityNodeInfosByText(String text, int id) { return p.findAccessibilityNodeInfosByText(text, id); }
            };
        }
        @Override public void sendAccessibilityEvent(View v, int type) { was.sendAccessibilityEvent(v, type); }
        @Override public void sendAccessibilityEventUnchecked(View v, android.view.accessibility.AccessibilityEvent e) { was.sendAccessibilityEventUnchecked(v, e); }
        @Override public boolean dispatchPopulateAccessibilityEvent(View v, android.view.accessibility.AccessibilityEvent e) { return was.dispatchPopulateAccessibilityEvent(v, e); }
        @Override public void onPopulateAccessibilityEvent(View v, android.view.accessibility.AccessibilityEvent e) { was.onPopulateAccessibilityEvent(v, e); }
        @Override public void onInitializeAccessibilityEvent(View v, android.view.accessibility.AccessibilityEvent e) { was.onInitializeAccessibilityEvent(v, e); }
        @Override public void onInitializeAccessibilityNodeInfo(View v, android.view.accessibility.AccessibilityNodeInfo n) { was.onInitializeAccessibilityNodeInfo(v, n); }
        @Override public boolean performAccessibilityAction(View v, int action, android.os.Bundle with) { return was.performAccessibilityAction(v, action, with); }
    }
}
