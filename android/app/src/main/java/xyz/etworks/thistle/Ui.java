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
}
